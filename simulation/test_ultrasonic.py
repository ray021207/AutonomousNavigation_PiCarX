"""Unit tests for IRIS ultrasonic sensing and safety decisions."""

import unittest
from unittest.mock import Mock, patch

from src.hardware.ultrasonic import UltrasonicSensor
from src.safety.controller import (
    evaluate_reading,
    safe_forward_speed,
)


class UltrasonicTests(unittest.TestCase):

    def setUp(self):
        self.robot = Mock()
        self.sensor = UltrasonicSensor(self.robot)

    def test_single_attempt(self):
        self.robot.ultrasonic.read.return_value = 60.0

        distance, timestamp = self.sensor.read()

        self.robot.ultrasonic.read.assert_called_once_with(times=1)
        self.assertEqual(distance, 60.0)

    def test_valid_distance_preserved(self):
        self.robot.ultrasonic.read.return_value = 30.5

        distance, _ = self.sensor.read()

        self.assertEqual(distance, 30.5)

    def test_timeout_returns_stop(self):
        self.robot.ultrasonic.read.return_value = -1

        distance, _ = self.sensor.read()

        self.assertEqual(distance, -1)
        self.assertEqual(evaluate_reading(distance, 0.02), "STOP")

    def test_invalid_echo_returns_stop(self):
        self.robot.ultrasonic.read.return_value = -2

        distance, _ = self.sensor.read()

        self.assertEqual(distance, -2)
        self.assertEqual(evaluate_reading(distance, 0.02), "STOP")

    def test_sensor_exception_returns_stop(self):
        self.robot.ultrasonic.read.side_effect = IOError(
            "Simulated sensor failure"
        )

        distance, _ = self.sensor.read()

        self.assertIsNone(distance)
        self.assertEqual(evaluate_reading(distance, 0.02), "STOP")

    def test_measurement_timestamp(self):
        self.robot.ultrasonic.read.return_value = 60.0

        with patch(
            "src.hardware.ultrasonic.time.monotonic",
            return_value=100.0,
        ) as clock:

            def read_sensor(times):
                clock.assert_called_once()
                return 60.0

            self.robot.ultrasonic.read.side_effect = read_sensor
            distance, timestamp = self.sensor.read()

        self.assertEqual(timestamp, 100.0)

    def test_distance_thresholds(self):
        cases = [
            (15, "STOP"),
            (20, "STOP"),
            (21, "SLOW"),
            (30, "SLOW"),
            (40, "SLOW"),
            (41, "CLEAR"),
            (60, "CLEAR"),
        ]

        for distance, expected in cases:
            with self.subTest(distance=distance):
                self.robot.ultrasonic.read.return_value = distance

                measured_distance, _ = self.sensor.read()

                self.assertEqual(
                    evaluate_reading(measured_distance, 0.005),
                    expected,
                )

    def test_invalid_distances(self):
        invalid_values = [
            None,
            -1,
            -2,
            0,
            1,
            351,
            float("nan"),
            float("inf"),
            "invalid",
        ]

        for distance in invalid_values:
            with self.subTest(distance=distance):
                self.robot.ultrasonic.read.return_value = distance

                measured_distance, _ = self.sensor.read()

                self.assertEqual(
                    evaluate_reading(measured_distance, 0.005),
                    "STOP",
                )

    def test_stale_measurement(self):
        self.assertEqual(evaluate_reading(60, 0.5), "STOP")
        self.assertEqual(evaluate_reading(60, 1.0), "STOP")

    def test_invalid_measurement_age(self):
        invalid_ages = [
            None,
            -0.1,
            float("nan"),
            float("inf"),
        ]

        for age in invalid_ages:
            with self.subTest(age=age):
                self.assertEqual(
                    evaluate_reading(60, age),
                    "STOP",
                )

    def test_speed_limiting(self):
        self.assertEqual(safe_forward_speed(30, 15, 0.01), 0)
        self.assertEqual(safe_forward_speed(30, 30, 0.01), 10)
        self.assertEqual(safe_forward_speed(30, 60, 0.01), 20)

    def test_no_forward_motion_after_sensor_failure(self):
        self.robot.ultrasonic.read.side_effect = IOError(
            "Simulated communication failure"
        )

        distance, _ = self.sensor.read()

        self.assertEqual(
            safe_forward_speed(20, distance, 0.01),
            0,
        )


if __name__ == "__main__":
    unittest.main()