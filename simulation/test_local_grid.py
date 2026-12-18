import unittest

from src.navigation.local_grid import OccupancyGrid


class OccupancyGridTests(unittest.TestCase):

    def setUp(self):
        self.grid = OccupancyGrid([
            ".......",
            ".......",
            "...#...",
            ".......",
            ".....?.",
            ".......",
            "......."
        ])

    def test_free_cell(self):
        self.assertTrue(self.grid.can_traverse(2, 1))

    def test_obstacle(self):
        self.assertFalse(self.grid.can_traverse(2, 3))

    def test_unknown_space(self):
        self.assertFalse(self.grid.can_traverse(4, 5))

    def test_outside_map(self):
        self.assertFalse(self.grid.can_traverse(7, 3))

    def test_clearance_near_obstacle(self):
        self.assertFalse(
            self.grid.can_traverse(2, 2, clearance_cells=1)
        )

    def test_sufficient_clearance(self):
        self.assertTrue(
            self.grid.can_traverse(5, 1, clearance_cells=1)
        )

    def test_clearance_near_boundary(self):
        self.assertFalse(
            self.grid.can_traverse(0, 0, clearance_cells=1)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)