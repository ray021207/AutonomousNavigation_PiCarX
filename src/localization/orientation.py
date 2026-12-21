
"""Initial six-axis orientation estimator for IRIS.

Uses calibrated vehicle-frame IMU measurements.

Roll and pitch use complementary filtering.
Yaw remains relative and is not corrected by gravity.

Designed for normal indoor ground-vehicle orientations.
No steering or motor commands are issued.
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class OrientationEstimate:

    timestamp: float
    roll: float
    pitch: float
    yaw: float
    acceleration_used: bool


def wrap_angle(angle):

    return (angle + 180.0) % 360.0 - 180.0


class OrientationEstimator:

    def __init__(
        self,
        time_constant=0.5,
        max_gap=0.25,
        gravity_tolerance=0.10,
        max_tilt=70.0
    ):

        parameters = (
            time_constant,
            max_gap,
            gravity_tolerance,
            max_tilt
        )

        if not all(
            math.isfinite(value) for value in parameters
        ):
            raise ValueError("Invalid filter parameters")

        if (
            time_constant <= 0
            or max_gap <= 0
            or not 0 < gravity_tolerance < 1
            or not 0 < max_tilt < 90
        ):

            raise ValueError("Invalid filter settings")

        self.time_constant = time_constant
        self.max_gap = max_gap
        self.gravity_tolerance = gravity_tolerance
        self.max_tilt = max_tilt

        self.reset()

    def reset(self):

        self.roll = 0.0
        self.pitch = 0.0
        self.yaw = 0.0

        self.previous = None

        self.valid = True
        self.initialized = False

    def _gravity_available(self, sample):

        magnitude = math.sqrt(
            sample.accel_x ** 2
            + sample.accel_y ** 2
            + sample.accel_z ** 2
        )

        return (
            abs(magnitude - 1.0)
            <= self.gravity_tolerance
        )

    def _accelerometer_angles(self, sample):

        ax = sample.accel_x
        ay = sample.accel_y
        az = sample.accel_z

        roll = math.degrees(
            math.atan2(ay, az)
        )

        pitch = math.degrees(
            math.atan2(
                -ax,
                math.sqrt(ay ** 2 + az ** 2)
            )
        )

        return roll, pitch

    def _check_tilt(self, roll, pitch):

        if (
            abs(roll) > self.max_tilt
            or abs(pitch) > self.max_tilt
        ):

            self.valid = False

            raise ValueError(
                "Orientation outside supported tilt range"
            )

    def _estimate(self, sample, acceleration_used):

        return OrientationEstimate(
            timestamp=sample.timestamp,
            roll=self.roll,
            pitch=self.pitch,
            yaw=self.yaw,
            acceleration_used=acceleration_used
        )

    def update(self, sample):

        if not self.valid:

            raise RuntimeError(
                "Orientation invalid; reset and reinitialize"
            )

        values = (
            sample.timestamp,
            sample.accel_x,
            sample.accel_y,
            sample.accel_z,
            sample.gyro_x,
            sample.gyro_y,
            sample.gyro_z
        )

        if not all(
            math.isfinite(value) for value in values
        ):

            self.valid = False

            raise ValueError("Invalid IMU sample")

        gravity_available = self._gravity_available(
            sample
        )

        # Initialize roll and pitch from gravity.
        # Relative yaw starts at zero.

        if not self.initialized:

            if not gravity_available:

                raise ValueError(
                    "Initial gravity reference unavailable"
                )

            self.roll, self.pitch = (
                self._accelerometer_angles(sample)
            )

            self._check_tilt(
                self.roll, self.pitch
            )

            self.yaw = 0.0
            self.previous = sample
            self.initialized = True

            return self._estimate(sample, True)

        # Use measured timestamps instead of assuming
        # that every sampling interval is identical.

        dt = (
            sample.timestamp
            - self.previous.timestamp
        )

        if not 0 < dt <= self.max_gap:

            self.valid = False

            raise ValueError(
                "Nonmonotonic timestamp or missing IMU samples"
            )

        # Average consecutive, already calibrated body rates.

        p, q, r = [
            math.radians(
                (current + previous) / 2.0
            )
            for current, previous in zip(
                sample.gyroscope,
                self.previous.gyroscope
            )
        ]

        # Convert body-axis angular rates into
        # Euler-angle rates.

        phi = math.radians(self.roll)
        theta = math.radians(self.pitch)

        roll_rate = (
            p
            + math.sin(phi) * math.tan(theta) * q
            + math.cos(phi) * math.tan(theta) * r
        )

        pitch_rate = (
            math.cos(phi) * q
            - math.sin(phi) * r
        )

        yaw_rate = (
            math.sin(phi) / math.cos(theta) * q
            + math.cos(phi) / math.cos(theta) * r
        )

        # Gyroscope prediction.

        predicted_roll = wrap_angle(
            self.roll
            + math.degrees(roll_rate * dt)
        )

        predicted_pitch = (
            self.pitch
            + math.degrees(pitch_rate * dt)
        )

        self._check_tilt(
            predicted_roll,
            predicted_pitch
        )

        self.yaw += math.degrees(
            yaw_rate * dt
        )

        # Gravity-based correction of roll and pitch.

        if gravity_available:

            accel_roll, accel_pitch = (
                self._accelerometer_angles(sample)
            )

            alpha = math.exp(
                -dt / self.time_constant
            )

            roll_error = wrap_angle(
                accel_roll - predicted_roll
            )

            self.roll = wrap_angle(
                predicted_roll
                + (1.0 - alpha) * roll_error
            )

            self.pitch = (
                alpha * predicted_pitch
                + (1.0 - alpha) * accel_pitch
            )

        else:

            # Ignore gravity correction when acceleration
            # magnitude indicates possible dynamic motion.

            self.roll = predicted_roll
            self.pitch = predicted_pitch

        self._check_tilt(
            self.roll, self.pitch
        )

        self.previous = sample

        return self._estimate(
            sample,
            gravity_available
        )


def main():

    import argparse
    import time

    from smbus2 import SMBus
    from src.hardware.mpu6050 import SixAxisIMU

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--bus",
        type=int,
        default=1
    )

    parser.add_argument(
        "--duration",
        type=float,
        default=60.0
    )

    args = parser.parse_args()

    if (
        not math.isfinite(args.duration)
        or args.duration <= 0
    ):

        parser.error(
            "Duration must be positive and finite"
        )

    with SMBus(args.bus) as bus:

        imu = SixAxisIMU(bus)

        try:

            imu.configure()
            imu.calibrate_gyro()

            estimator = OrientationEstimator(
                max_gap=imu.max_gap
            )

            count = int(
                args.duration * imu.rate
            )

            start = time.monotonic()

            print("\n========== IRIS ORIENTATION MONITOR ==========")

            for i in range(count):

                sample = imu.read()

                orientation = estimator.update(
                    sample
                )

                if (i + 1) % imu.rate == 0:

                    print(
                        f"Roll: {orientation.roll:8.3f} | "
                        f"Pitch: {orientation.pitch:8.3f} | "
                        f"Yaw: {orientation.yaw:8.3f} | "
                        f"Gravity correction: "
                        f"{orientation.acceleration_used}"
                    )

                deadline = (
                    start + (i + 1) / imu.rate
                )

                time.sleep(
                    max(0, deadline - time.monotonic())
                )

            print("\nOrientation monitoring completed.")
            print("No movement dispatched.")

        except KeyboardInterrupt:

            print("\nOrientation monitor stopped.")


if __name__ == "__main__":
    main()
