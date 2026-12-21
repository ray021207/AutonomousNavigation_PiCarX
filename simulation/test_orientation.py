
"""Simulated tests for the IRIS orientation estimator."""

import math
import unittest

from src.hardware.mpu6050 import IMUSample

from src.localization.orientation import (
    OrientationEstimator
)


def sample(
    timestamp,
    acceleration=(0.0, 0.0, 1.0),
    gyroscope=(0.0, 0.0, 0.0)
):

    return IMUSample(
        timestamp,
        *acceleration,
        *gyroscope
    )


class OrientationTests(unittest.TestCase):

    def test_level_initialization(self):

        estimator = OrientationEstimator()

        result = estimator.update(
            sample(0.0)
        )

        self.assertAlmostEqual(result.roll, 0.0)
        self.assertAlmostEqual(result.pitch, 0.0)
        self.assertAlmostEqual(result.yaw, 0.0)

    def test_positive_roll_initialization(self):

        estimator = OrientationEstimator()

        angle = math.radians(30)

        result = estimator.update(
            sample(
                0.0,
                acceleration=(
                    0.0,
                    math.sin(angle),
                    math.cos(angle)
                )
            )
        )

        self.assertAlmostEqual(result.roll, 30.0)
        self.assertAlmostEqual(result.pitch, 0.0)

    def test_nose_up_pitch_initialization(self):

        estimator = OrientationEstimator()

        angle = math.radians(30)

        result = estimator.update(
            sample(
                0.0,
                acceleration=(
                    math.sin(angle),
                    0.0,
                    math.cos(angle)
                )
            )
        )

        # Positive X forward, positive Y left:
        # nose-up is negative pitch.

        self.assertAlmostEqual(result.pitch, -30.0)

    def test_positive_yaw_integration(self):

        estimator = OrientationEstimator()

        estimator.update(
            sample(
                0.0,
                gyroscope=(0.0, 0.0, 90.0)
            )
        )

        for i in range(1, 51):

            result = estimator.update(
                sample(
                    i * 0.02,
                    gyroscope=(0.0, 0.0, 90.0)
                )
            )

        self.assertAlmostEqual(
            result.yaw, 90.0,
            places=5
        )

    def test_negative_yaw_integration(self):

        estimator = OrientationEstimator()

        estimator.update(
            sample(
                0.0,
                gyroscope=(0.0, 0.0, -90.0)
            )
        )

        for i in range(1, 51):

            result = estimator.update(
                sample(
                    i * 0.02,
                    gyroscope=(0.0, 0.0, -90.0)
                )
            )

        self.assertAlmostEqual(
            result.yaw, -90.0,
            places=5
        )

    def test_stationary_orientation(self):

        estimator = OrientationEstimator()

        estimator.update(sample(0.0))

        for i in range(1, 501):

            result = estimator.update(
                sample(i * 0.02)
            )

        self.assertAlmostEqual(result.roll, 0.0)
        self.assertAlmostEqual(result.pitch, 0.0)
        self.assertAlmostEqual(result.yaw, 0.0)

    def test_dynamic_acceleration_rejected(self):

        estimator = OrientationEstimator()

        estimator.update(sample(0.0))

        result = estimator.update(
            sample(
                0.02,
                acceleration=(0.8, 0.0, 1.0)
            )
        )

        self.assertFalse(
            result.acceleration_used
        )

    def test_missing_samples_invalidate(self):

        estimator = OrientationEstimator()

        estimator.update(sample(0.0))

        with self.assertRaises(ValueError):

            estimator.update(sample(0.5))

        self.assertFalse(estimator.valid)

    def test_backward_timestamp_invalidate(self):

        estimator = OrientationEstimator()

        estimator.update(sample(1.0))

        with self.assertRaises(ValueError):

            estimator.update(sample(0.9))

        self.assertFalse(estimator.valid)

    def test_invalid_initial_gravity(self):

        estimator = OrientationEstimator()

        with self.assertRaises(ValueError):

            estimator.update(
                sample(
                    0.0,
                    acceleration=(0.0, 0.0, 0.0)
                )
            )

        self.assertFalse(
            estimator.initialized
        )

    def test_excessive_tilt_rejected(self):

        estimator = OrientationEstimator()

        with self.assertRaises(ValueError):

            estimator.update(
                sample(
                    0.0,
                    acceleration=(1.0, 0.0, 0.0)
                )
            )

        self.assertFalse(estimator.valid)

    def test_reset(self):

        estimator = OrientationEstimator()

        estimator.update(sample(0.0))

        estimator.reset()

        self.assertFalse(estimator.initialized)
        self.assertTrue(estimator.valid)
        self.assertEqual(estimator.yaw, 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
