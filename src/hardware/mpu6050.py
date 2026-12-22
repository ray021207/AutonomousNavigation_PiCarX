
"""Six-axis MPU6050/MPU6500 IMU interface for IRIS.

Preserves the original raw single-axis MPU6050 interface.
Adds calibrated six-axis measurements for the installed IMU.

This module does not issue motor or steering commands.
"""

import argparse
import json
import math
import statistics
import struct
import time

from dataclasses import dataclass
from pathlib import Path

from src.localization.yaw import GyroSample


AXES = ("x", "y", "z")

WHO_AM_I = 0x75
PWR_MGMT_1 = 0x6B
PWR_MGMT_2 = 0x6C
GYRO_CONFIG = 0x1B
ACCEL_CONFIG = 0x1C
ACCEL_XOUT_H = 0x3B
GYRO_XOUT_H = 0x43

DEFAULT_CONFIG = (
    Path(__file__).resolve().parents[2]
    / "config"
    / "imu_calibration.json"
)


def signed16(high, low):
    """Convert two unsigned bytes into a signed 16-bit integer."""

    value = (high << 8) | low

    return value - 65536 if value & 0x8000 else value


def vector_from_config(values):
    """Read a configured XYZ vector."""

    result = tuple(float(values[axis]) for axis in AXES)

    if not all(math.isfinite(value) for value in result):
        raise ValueError("Invalid configuration vector")

    return result


@dataclass(frozen=True)
class IMUSample:
    """Calibrated measurements in vehicle coordinates."""

    timestamp: float

    accel_x: float
    accel_y: float
    accel_z: float

    gyro_x: float
    gyro_y: float
    gyro_z: float

    @property
    def acceleration(self):
        """Acceleration in units of g."""

        return (
            self.accel_x,
            self.accel_y,
            self.accel_z
        )

    @property
    def gyroscope(self):
        """Angular velocity in degrees per second."""

        return (
            self.gyro_x,
            self.gyro_y,
            self.gyro_z
        )

    @property
    def acceleration_magnitude(self):

        return math.sqrt(
            sum(value ** 2 for value in self.acceleration)
        )

    def yaw_sample(self):
        """Return a bias-corrected vehicle Z-axis sample."""

        return GyroSample(
            self.timestamp,
            self.gyro_z
        )


class MPU6050:
    """Legacy raw single-axis interface.

    Retained for existing simulation tests and compatibility.
    This interface does not apply vehicle coordinate mapping
    or automatic startup bias correction.
    """

    def __init__(
        self,
        bus,
        address=0x68,
        vertical_axis="z"
    ):

        if (
            address not in (0x68, 0x69)
            or vertical_axis not in AXES
        ):
            raise ValueError(
                "Check sensor address and mounting axis"
            )

        self.bus = bus
        self.address = address

        self.axis_index = {
            "x": 0,
            "y": 2,
            "z": 4
        }[vertical_axis]

    def configure(self):

        identity = self.bus.read_byte_data(
            self.address, WHO_AM_I
        )

        if identity not in (0x68, 0x70):
            raise RuntimeError(
                f"Unexpected sensor identity: 0x{identity:02X}"
            )

        self.bus.write_byte_data(
            self.address, PWR_MGMT_1, 0x01
        )

        time.sleep(0.1)

        self.bus.write_byte_data(
            self.address, GYRO_CONFIG, 0x00
        )

        if self.bus.read_byte_data(
            self.address, GYRO_CONFIG
        ) & 0x18:

            raise RuntimeError("Unexpected gyro range")

    def read(self):

        timestamp = time.monotonic()

        values = self.bus.read_i2c_block_data(
            self.address, GYRO_XOUT_H, 6
        )

        if len(values) != 6:
            raise IOError("Incomplete gyro sample")

        i = self.axis_index

        return GyroSample(
            timestamp,
            signed16(values[i], values[i + 1]) / 131.0
        )


class SixAxisIMU:
    """Calibrated six-axis IMU driver for IRIS."""

    def __init__(
        self,
        bus,
        address=0x68,
        config_path=None
    ):

        if address not in (0x68, 0x69):
            raise ValueError("Invalid IMU I2C address")

        self.bus = bus
        self.address = address

        self.config_path = Path(
            config_path or DEFAULT_CONFIG
        )

        with self.config_path.open(
            "r", encoding="utf-8-sig"
        ) as file:

            self.config = json.load(file)

        if self.config.get("schema_version") != 1:
            raise ValueError("Unsupported calibration schema")

        sensor = self.config["sensor"]
        accel = self.config["accelerometer"]
        gyro = self.config["gyroscope"]

        if sensor["i2c_address"] != address:
            raise ValueError(
                "Sensor address does not match calibration"
            )

        self.expected_identity = sensor["who_am_i"]

        self.accel_bias = vector_from_config(
            accel["bias_g"]
        )

        self.accel_scale = vector_from_config(
            accel["scale_correction"]
        )

        self.axis_sign = vector_from_config(
            self.config["coordinate_mapping"][
                "sensor_to_vehicle"
            ]
        )

        if any(value <= 0 for value in self.accel_scale):
            raise ValueError("Invalid accelerometer scale")

        if any(value not in (-1, 1) for value in self.axis_sign):
            raise ValueError("Invalid coordinate mapping")

        self.accel_sensitivity = float(
            accel["sensitivity_lsb_per_g"]
        )

        self.gyro_sensitivity = float(
            gyro["sensitivity_lsb_per_dps"]
        )

        if (
            self.accel_sensitivity != 16384
            or self.gyro_sensitivity != 131
        ):
            raise ValueError(
                "Calibration sensitivity does not match "
                "configured sensor ranges"
            )

        self.rate = int(
            self.config["sampling"]["target_rate_hz"]
        )

        self.max_gap = float(
            self.config["sampling"][
                "maximum_sample_gap_seconds"
            ]
        )

        self.calibration_settings = gyro

        if self.rate <= 0 or self.max_gap <= 0:
            raise ValueError("Invalid sampling settings")

        self.identity = None
        self.configured = False
        self.gyro_bias = None

    @property
    def ready(self):
        """True when configured and startup bias is available."""

        return (
            self.configured
            and self.gyro_bias is not None
        )

    def configure(self):
        """Initialize and verify the installed sensor."""

        self.configured = False
        self.gyro_bias = None

        self.identity = self.bus.read_byte_data(
            self.address, WHO_AM_I
        )

        if self.identity != self.expected_identity:

            raise RuntimeError(
                f"Unexpected IMU identity: "
                f"0x{self.identity:02X}; expected "
                f"0x{self.expected_identity:02X}"
            )

        # Wake sensor and select its normal clock source.
        self.bus.write_byte_data(
            self.address, PWR_MGMT_1, 0x01
        )

        time.sleep(0.1)

        # Enable all accelerometer and gyro axes.
        self.bus.write_byte_data(
            self.address, PWR_MGMT_2, 0x00
        )

        # Gyroscope range: +/-250 degrees per second.
        self.bus.write_byte_data(
            self.address, GYRO_CONFIG, 0x00
        )

        # Accelerometer range: +/-2g.
        self.bus.write_byte_data(
            self.address, ACCEL_CONFIG, 0x00
        )

        power = self.bus.read_byte_data(
            self.address, PWR_MGMT_1
        )

        axes = self.bus.read_byte_data(
            self.address, PWR_MGMT_2
        )

        if power & 0x70 or axes & 0x3F:
            raise RuntimeError(
                "IMU power or axis configuration failed"
            )

        if self.bus.read_byte_data(
            self.address, GYRO_CONFIG
        ) & 0x18:
            raise RuntimeError("Unexpected gyroscope range")

        if self.bus.read_byte_data(
            self.address, ACCEL_CONFIG
        ) & 0x18:
            raise RuntimeError("Unexpected accelerometer range")

        self.configured = True

    def read_raw(self):
        """Read all six axes in one I2C transaction.

        Returns nominal physical units in sensor coordinates.
        No bias correction is applied here.
        """

        if not self.configured:
            raise RuntimeError("Configure the IMU first")

        try:
            start = time.monotonic()

            data = self.bus.read_i2c_block_data(
                self.address, ACCEL_XOUT_H, 14
            )

            end = time.monotonic()

            if len(data) != 14:
                raise IOError("Incomplete IMU sample")

            ax, ay, az, temperature, gx, gy, gz = (
                struct.unpack(">7h", bytes(data))
            )

        except Exception:
            self.configured = False
            self.gyro_bias = None
            raise

        timestamp = (start + end) / 2

        acceleration = (
            ax / self.accel_sensitivity,
            ay / self.accel_sensitivity,
            az / self.accel_sensitivity
        )

        gyroscope = (
            gx / self.gyro_sensitivity,
            gy / self.gyro_sensitivity,
            gz / self.gyro_sensitivity
        )

        return timestamp, acceleration, gyroscope

    def correct_acceleration(self, acceleration):
        """Apply accelerometer calibration and axis mapping."""

        return tuple(
            (acceleration[i] - self.accel_bias[i])
            * self.accel_scale[i]
            * self.axis_sign[i]
            for i in range(3)
        )

    def calibrate_gyro(self):
        """Measure startup bias while IRIS is stationary.

        Motion screening is approximate. The caller must
        ensure that the vehicle is physically stationary
        and its motors are disabled.
        """

        if not self.configured:
            raise RuntimeError("Configure the IMU first")

        self.gyro_bias = None

        settings = self.calibration_settings

        warmup = settings["warmup_seconds"]
        count = int(settings["calibration_samples"])
        rate = int(settings["sample_rate_hz"])

        if count < 2 or rate <= 0:
            raise ValueError("Invalid calibration sampling")

        gyro_data = [[], [], []]
        accel_data = [[], [], []]

        print(
            f"Keep IRIS stationary. "
            f"Sensor stabilization: {warmup} seconds."
        )

        time.sleep(warmup)

        print(f"Collecting {count} calibration samples...")

        start = time.monotonic()
        previous_timestamp = None

        for i in range(count):

            timestamp, acceleration, gyro = self.read_raw()

            if previous_timestamp is not None:

                gap = timestamp - previous_timestamp

                if not 0 < gap <= self.max_gap:
                    raise RuntimeError(
                        "Calibration rejected: sampling gap"
                    )

            previous_timestamp = timestamp

            acceleration = self.correct_acceleration(
                acceleration
            )

            for j in range(3):

                gyro_data[j].append(gyro[j])
                accel_data[j].append(acceleration[j])

            deadline = start + (i + 1) / rate

            time.sleep(
                max(0, deadline - time.monotonic())
            )

        bias = tuple(
            statistics.mean(values)
            for values in gyro_data
        )

        gyro_noise = tuple(
            statistics.stdev(values)
            for values in gyro_data
        )

        accel_noise = tuple(
            statistics.stdev(values)
            for values in accel_data
        )

        accel_mean = tuple(
            statistics.mean(values)
            for values in accel_data
        )

        gravity = math.sqrt(
            sum(value ** 2 for value in accel_mean)
        )

        if max(gyro_noise) > settings[
            "max_calibration_noise_dps"
        ]:
            raise RuntimeError(
                "Calibration rejected: gyro variation; "
                + ", ".join(f"{axis}={value:.4f} dps" for axis, value in zip(AXES, gyro_noise))
                + f"; limit={settings['max_calibration_noise_dps']:.4f} dps"
            )

        if max(abs(value) for value in bias) > settings[
            "max_stationary_bias_dps"
        ]:
            raise RuntimeError(
                "Calibration rejected: excessive gyro bias"
            )

        if max(accel_noise) > settings[
            "max_accel_noise_g"
        ]:
            raise RuntimeError(
                "Calibration rejected: acceleration variation"
            )

        if abs(gravity - 1.0) > settings[
            "max_gravity_error_g"
        ]:
            raise RuntimeError(
                "Calibration rejected: gravity measurement"
            )

        self.gyro_bias = bias

        return {
            "samples": count,
            "bias_dps": dict(zip(AXES, bias)),
            "gyro_noise_dps": dict(zip(AXES, gyro_noise)),
            "accel_noise_g": dict(zip(AXES, accel_noise)),
            "gravity_g": gravity
        }

    def read(self):
        """Return calibrated measurements in vehicle coordinates."""

        if not self.ready:
            raise RuntimeError(
                "IMU is not ready. Configure and calibrate first."
            )

        timestamp, acceleration, gyro = self.read_raw()

        corrected_acceleration = (
            self.correct_acceleration(acceleration)
        )

        corrected_gyro = tuple(
            (gyro[i] - self.gyro_bias[i])
            * self.axis_sign[i]
            for i in range(3)
        )

        return IMUSample(
            timestamp,
            *corrected_acceleration,
            *corrected_gyro
        )


def main():
    """Stationary hardware demonstration."""

    from smbus2 import SMBus
    from src.localization.yaw import YawEstimator

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--bus", type=int, required=True
    )

    parser.add_argument(
        "--address",
        type=lambda value: int(value, 0),
        default=0x68
    )

    parser.add_argument(
        "--axis",
        choices=AXES,
        default="z"
    )

    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG)
    )

    parser.add_argument(
        "--duration",
        type=float,
        default=60
    )

    args = parser.parse_args()

    if not math.isfinite(args.duration) or args.duration <= 0:
        parser.error("Duration must be a positive finite number")

    with SMBus(args.bus) as bus:

        imu = SixAxisIMU(
            bus,
            address=args.address,
            config_path=args.config
        )

        try:
            imu.configure()

            print(
                f"IMU identity: 0x{imu.identity:02X}"
            )

            calibration = imu.calibrate_gyro()

            print("\nStartup calibration passed.")
            print(json.dumps(calibration, indent=4))

            # Bias and coordinate corrections are already
            # applied by the modern IMU driver.
            estimator = YawEstimator(
                bias=0.0,
                max_gap=imu.max_gap,
                axis_sign=1
            )

            axis_index = AXES.index(args.axis)

            count = int(args.duration * imu.rate)
            start = time.monotonic()

            final_angle = 0.0

            print("\nStarting stationary IMU monitor...")

            for i in range(count):

                sample = imu.read()

                final_angle = estimator.update(
                    GyroSample(
                        sample.timestamp,
                        sample.gyroscope[axis_index]
                    )
                )

                if (i + 1) % imu.rate == 0:

                    print(
                        f"Elapsed: "
                        f"{(i + 1) / imu.rate:.0f}s | "
                        f"Gravity: "
                        f"{sample.acceleration_magnitude:.4f}g | "
                        f"Relative {args.axis.upper()} angle: "
                        f"{final_angle:.4f} deg"
                    )

                deadline = start + (i + 1) / imu.rate

                time.sleep(
                    max(0, deadline - time.monotonic())
                )

            print(
                f"\nFinal relative angle: "
                f"{final_angle:.6f} deg"
            )

            print("IMU monitor completed.")
            print("No movement dispatched.")

        except KeyboardInterrupt:
            print("\nIMU monitor stopped.")


if __name__ == "__main__":
    main()
