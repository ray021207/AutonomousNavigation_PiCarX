import unittest

from src.movement.preview_guard import MotionPreviewGuard, MotionRequest, LEASE_SECONDS
from src.movement.shadow_obstacle import preview


class PreviewGuardTests(unittest.TestCase):
    def setUp(self):
        self.guard = MotionPreviewGuard()
        self.assertTrue(self.guard.arm(operator_confirmed=True))

    def evaluate(self, **overrides):
        values = dict(request=MotionRequest(20, 0, 1.0), now=1.0,
                      distance_cm=60, measured_at=1.0,
                      pose_verified=True, path_verified=True)
        values.update(overrides)
        return self.guard.evaluate(**values)

    def assertStopped(self, result, reason):
        self.assertEqual((result.state, result.speed, result.steering_deg), ("LATCHED", 0, 0))
        self.assertEqual(result.reason, reason)

    def test_disarmed(self):
        guard = MotionPreviewGuard()
        self.assertFalse(guard.arm())
        self.assertEqual(guard.evaluate(None, now=0, distance_cm=60, measured_at=0).speed, 0)

    def test_clear_and_speed_cap(self):
        self.assertEqual(self.evaluate(request=MotionRequest(100, 0, 1)).speed, 20)

    def test_slow(self):
        self.assertEqual(self.evaluate(distance_cm=30).speed, 10)

    def test_stop_latches(self):
        self.assertStopped(self.evaluate(distance_cm=20), "obstacle_or_invalid_stale_reading")
        self.assertFalse(self.guard.arm(operator_confirmed=True))
        self.assertEqual(self.evaluate().speed, 0)

    def test_steering_candidate(self):
        self.assertEqual(self.evaluate(request=MotionRequest(10, -15, 1)).steering_deg, -15)
        self.assertEqual(self.evaluate(now=2, measured_at=2, request=MotionRequest(10, 15, 2)).steering_deg, 15)

    def test_unsafe_steering(self):
        self.assertStopped(self.evaluate(request=MotionRequest(10, 16, 1)), "unsupported_command")

    def test_reverse_rejected(self):
        self.assertStopped(self.evaluate(request=MotionRequest(-5, 0, 1)), "unsupported_command")

    def test_expired_command(self):
        self.assertStopped(self.evaluate(now=1+LEASE_SECONDS), "expired_or_future_command")

    def test_future_command(self):
        self.assertStopped(self.evaluate(request=MotionRequest(10, 0, 2)), "expired_or_future_command")

    def test_command_replay(self):
        self.evaluate()
        self.assertStopped(self.evaluate(request=MotionRequest(10, 0, .9)), "command_replay_or_conflict")

    def test_command_conflict(self):
        self.evaluate()
        self.assertStopped(self.evaluate(request=MotionRequest(10, 0, 1)), "command_replay_or_conflict")

    def test_stale_distance(self):
        self.assertStopped(self.evaluate(measured_at=.5), "obstacle_or_invalid_stale_reading")

    def test_future_distance(self):
        self.assertStopped(self.evaluate(measured_at=1.1), "obstacle_or_invalid_stale_reading")

    def test_missing_distance(self):
        self.assertStopped(self.evaluate(distance_cm=None), "invalid_distance")

    def test_boolean_distance(self):
        self.assertStopped(self.evaluate(distance_cm=True), "invalid_distance")

    def test_nonfinite(self):
        self.assertStopped(self.evaluate(distance_cm=float("nan")), "invalid_distance")

    def test_invalid_measurement_time(self):
        self.assertStopped(self.evaluate(measured_at=float("inf")), "invalid_sensor_timestamp")

    def test_sensor_replay(self):
        self.evaluate()
        self.assertStopped(self.evaluate(measured_at=.95), "invalid_sensor_timestamp")

    def test_invalid_clock(self):
        self.evaluate()
        self.assertStopped(self.evaluate(now=.9), "invalid_clock")

    def test_pose_loss(self):
        self.assertStopped(self.evaluate(pose_verified=False), "localization_unverified")

    def test_unknown_path(self):
        self.assertStopped(self.evaluate(path_verified=False), "path_unverified")

    def test_cancel(self):
        self.assertStopped(self.guard.cancel(), "cancelled")
        self.assertEqual(self.evaluate().speed, 0)

    def test_live_preview_synthetic_scenario(self):
        speeds = [preview(self.guard, now=float(i+1), distance=d,
                          measured_at=float(i+1)).speed
                  for i, d in enumerate((60, 30, 15, 60))]
        self.assertEqual(speeds, [15, 10, 0, 0])


if __name__ == "__main__":
    unittest.main()
