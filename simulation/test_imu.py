
"""Unit tests for the calibrated six-axis IRIS IMU driver.

All tests use simulated I2C hardware.
No physical sensors or motors are required.
"""

import json
import struct
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from src.hardware.mpu6050 import (
    SixAxisIMU,
    DEFAULT_CONFIG
)

from src.localization.yaw import YawEstimator


class FakeClock:
    """Simulated monotonic clock without real waiting."""

    def __init__(self):
        self.now = 0.0

    def monotonic(self):
        self.now += 0.0001
        return self.now

    def sleep(self, seconds):
        self.now += max(0.0, seconds)


class FakeBus:
    """SMBus-compatible mock IMU."""

    def __init__(self, identity=0x70):

        self.registers = {
            0x75: identity,
            0x6B: 0x01,
            0x6C: 0x00,
            0x1B: 0x00,
            0x1C: 0x00
        }

        self.accel = (0, 0, 17207)
        self.gyro = (31, -182, 134)

        self.incomplete = False
        self.unstable = False
        self.counter = 0

    def read_byte_data(self, address, register):

        return self.registers.get(register, 0)

    def write_byte_data(
        self, address, register, value
    ):

        self.registers[register] = value

    def read_i2c_block_data(
        self, address, register, length
    ):

        if self.incomplete:
            return [0] * 5

        if register == 0x3B and length == 14:

            self.counter += 1

            gyro = self.gyro

            if self.unstable:

                gx = (
                    1310
                    if self.counter % 2 == 0
                    else -1310
                )

                gyro = (
                    gx,
                    self.gyro[1],
                    self.gyro[2]
                )

            return list(
                struct.pack(
                    ">7h",
                    *self.accel,
                    0,
                    *gyro
                )
            )

        raise ValueError(
            "Unexpected simulated I2C request"
        )


class SixAxisIMUTests(unittest.TestCase):

    def setUp(self):

        self.directory = tempfile.TemporaryDirectory()

        self.config_path = (
            Path(self.directory.name)
            / "imu_calibration.json"
        )

        with DEFAULT_CONFIG.open(
            "r", encoding="utf-8-sig"
        ) as file:

            config = json.load(file)

        # Shortened settings for simulated tests only.
        config["gyroscope"]["warmup_seconds"] = 0
        config["gyroscope"]["calibration_samples"] = 20

        self.config_path.write_text(
            json.dumps(config),
            encoding="utf-8"
        )

        self.clock = FakeClock()

        self.monotonic_patch = patch(
            "src.hardware.mpu6050.time.monotonic",
            side_effect=self.clock.monotonic
        )

        self.sleep_patch = patch(
            "src.hardware.mpu6050.time.sleep",
            side_effect=self.clock.sleep
        )

        self.monotonic_patch.start()
        self.sleep_patch.start()

        self.addCleanup(self.directory.cleanup)
        self.addCleanup(self.monotonic_patch.stop)
        self.addCleanup(self.sleep_patch.stop)

        self.bus = FakeBus()

        self.imu = SixAxisIMU(
            self.bus,
            config_path=self.config_path
        )

    def prepare_imu(self):

        self.imu.configure()
        self.imu.calibrate_gyro()

    def test_sensor_identity(self):

        self.imu.configure()

        self.assertEqual(
            self.imu.identity, 0x70
        )

        self.assertTrue(self.imu.configured)

    def test_unexpected_sensor_rejected(self):

        self.bus.registers[0x75] = 0x68

        with self.assertRaises(RuntimeError):

            self.imu.configure()

        self.assertFalse(self.imu.ready)

    def test_configured_ranges(self):

        self.imu.configure()

        self.assertEqual(
            self.bus.registers[0x1B], 0
        )

        self.assertEqual(
            self.bus.registers[0x1C], 0
        )

    def test_read_requires_calibration(self):

        self.imu.configure()

        with self.assertRaises(RuntimeError):

            self.imu.read()

    def test_raw_six_axis_read(self):

        self.imu.configure()

        timestamp, accel, gyro = (
            self.imu.read_raw()
        )

        self.assertGreater(timestamp, 0)

        self.assertEqual(len(accel), 3)
        self.assertEqual(len(gyro), 3)

        self.assertAlmostEqual(
            accel[2],
            17207 / 16384
        )

        self.assertAlmostEqual(
            gyro[2],
            134 / 131
        )

    def test_startup_bias_calibration(self):

        self.imu.configure()

        result = self.imu.calibrate_gyro()

        self.assertTrue(self.imu.ready)

        self.assertEqual(
            result["samples"], 20
        )

        self.assertAlmostEqual(
            self.imu.gyro_bias[0],
            31 / 131
        )

        self.assertAlmostEqual(
            self.imu.gyro_bias[1],
            -182 / 131
        )

        self.assertAlmostEqual(
            self.imu.gyro_bias[2],
            134 / 131
        )

    def test_stationary_bias_removed(self):

        self.prepare_imu()

        sample = self.imu.read()

        for value in sample.gyroscope:

            self.assertAlmostEqual(
                value, 0.0,
                places=6
            )

    def test_accelerometer_correction(self):

        self.prepare_imu()

        sample = self.imu.read()

        expected = (
            (17207 / 16384 - 0.044329)
            * 0.990846559
        )

        self.assertAlmostEqual(
            sample.accel_z, expected
        )

        self.assertLess(
            abs(sample.acceleration_magnitude - 1.0),
            0.02
        )

    def test_accel_coordinate_mapping(self):

        self.imu.configure()

        corrected = (
            self.imu.correct_acceleration(
                (-1.0, -1.0, 1.0)
            )
        )

        self.assertGreater(corrected[0], 0)
        self.assertGreater(corrected[1], 0)
        self.assertGreater(corrected[2], 0)

    def test_gyro_coordinate_mapping(self):

        self.prepare_imu()

        self.bus.gyro = (
            31 + 131,
            -182 + 262,
            134 + 393
        )

        sample = self.imu.read()

        self.assertAlmostEqual(
            sample.gyro_x, -1.0
        )

        self.assertAlmostEqual(
            sample.gyro_y, -2.0
        )

        self.assertAlmostEqual(
            sample.gyro_z, 3.0
        )

    def test_unstable_calibration_rejected(self):

        self.imu.configure()

        self.bus.unstable = True

        with self.assertRaises(RuntimeError):

            self.imu.calibrate_gyro()

        self.assertFalse(self.imu.ready)

    def test_invalid_gravity_rejected(self):

        self.imu.configure()

        self.bus.accel = (0, 0, 0)

        with self.assertRaises(RuntimeError):

            self.imu.calibrate_gyro()

        self.assertFalse(self.imu.ready)

    def test_incomplete_sample_invalidates_driver(self):

        self.prepare_imu()

        self.bus.incomplete = True

        with self.assertRaises(IOError):

            self.imu.read()

        self.assertFalse(self.imu.ready)
        self.assertFalse(self.imu.configured)

    def test_reconfiguration_clears_bias(self):

        self.prepare_imu()

        self.imu.configure()

        self.assertFalse(self.imu.ready)
        self.assertIsNone(self.imu.gyro_bias)

    def test_yaw_without_double_bias_correction(self):

        self.prepare_imu()

        self.bus.gyro = (
            31,
            -182,
            134 + 1310
        )

        estimator = YawEstimator(
            bias=0.0,
            axis_sign=1
        )

        first = self.imu.read()

        estimator.update(first.yaw_sample())

        self.clock.sleep(0.1)

        second = self.imu.read()

        angle = estimator.update(
            second.yaw_sample()
        )

        expected = 10.0 * (
            second.timestamp - first.timestamp
        )

        self.assertAlmostEqual(
            angle, expected,
            places=6
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
