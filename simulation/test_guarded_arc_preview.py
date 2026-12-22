import unittest
from src.movement.preview_guard import MotionPreviewGuard
from src.navigation.guarded_arc_preview import preview_arc
from src.navigation.local_grid import OccupancyGrid


class GuardedArcTests(unittest.TestCase):
    def setUp(self):
        self.guard = MotionPreviewGuard()
        self.guard.arm(operator_confirmed=True)
        self.grid = OccupancyGrid(["........."] * 9)

    def step(self, **overrides):
        kwargs = dict(grid=self.grid, row=4, col=3, heading_rad=0,
                      goal_row=4, goal_col=7, resolution_m=.1, wheelbase_m=.15,
                      length_m=.2, clearance_cells=0, now=1.0, distance_cm=60,
                      measured_at=1.0, pose_verified=True, map_verified=True)
        kwargs.update(overrides)
        return preview_arc(self.guard, **kwargs)

    def test_straight(self):
        p = self.step()
        self.assertEqual(p.decision.speed, 15)
        self.assertEqual(p.decision.steering_deg, 0)

    def test_left(self):
        self.assertEqual(self.step(goal_row=1).decision.steering_deg, 15)

    def test_right(self):
        self.assertEqual(self.step(goal_row=7).decision.steering_deg, -15)

    def test_blocked_wall(self):
        grid = OccupancyGrid(["....#...."] * 9)
        p = self.step(grid=grid)
        self.assertIsNone(p.candidate)
        self.assertEqual(p.decision.speed, 0)
        self.assertEqual(p.decision.reason, "path_unverified")

    def test_unknown_wall(self):
        p = self.step(grid=OccupancyGrid(["....?...."] * 9))
        self.assertIsNone(p.candidate)
        self.assertEqual(p.decision.speed, 0)

    def test_unverified_map(self):
        self.assertIsNone(self.step(map_verified=False).candidate)

    def test_unverified_pose(self):
        self.assertEqual(self.step(pose_verified=False).decision.reason, "localization_unverified")

    def test_sonar_overrides_arc(self):
        p = self.step(distance_cm=15)
        self.assertIsNotNone(p.candidate)
        self.assertEqual(p.decision.speed, 0)
        self.assertEqual(self.step(now=2, measured_at=2).decision.speed, 0)

    def test_invalid_geometry(self):
        self.assertEqual(self.step(resolution_m=0).decision.speed, 0)

    def test_no_progress(self):
        self.assertEqual(self.step(goal_col=1).decision.speed, 0)


if __name__ == "__main__":
    unittest.main()
