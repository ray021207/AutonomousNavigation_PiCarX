import unittest
from src.navigation.local_grid import OccupancyGrid
from src.navigation.exploration import select_frontier, ExplorationRehearsal
from simulation.demo_exploration import WORLD, run


class ExplorationTests(unittest.TestCase):
    def test_unknown_not_traversed(self):
        g = OccupancyGrid(["#####", "#..?#", "#####"])
        p = select_frontier(g, (1, 1))
        self.assertEqual(p.status, "PATH_PREVIEW")
        self.assertEqual(p.path, ((1, 1), (1, 2)))
        self.assertTrue(all(g.can_traverse(*v) for v in p.path))

    def test_clearance_standoff(self):
        g = OccupancyGrid([".......??"] * 9)
        p = select_frontier(g, (4, 2), clearance_cells=1)
        self.assertEqual(p.path[-1], (4, 5))
        self.assertTrue(all(g.can_traverse(*v, 1) for v in p.path))

    def test_unreachable(self):
        g = OccupancyGrid(["#####", "#.#?#", "#####"])
        self.assertEqual(select_frontier(g, (1, 1)).status, "NO_REACHABLE_FRONTIER")

    def test_known(self):
        self.assertEqual(select_frontier(OccupancyGrid(["..."]), (0, 0)).status, "MAP_KNOWN")

    def test_invalid_start(self):
        self.assertEqual(select_frontier(OccupancyGrid(["?"]), (0, 0)).status, "INVALID_START")

    def test_observe_then_exclude(self):
        g = OccupancyGrid([".?", "##"])
        s = ExplorationRehearsal()
        self.assertEqual(s.update(g, (0, 0), revision=0, pose_verified=True).status, "OBSERVE")
        self.assertEqual(s.update(g, (0, 0), revision=1, pose_verified=True).status, "NO_REACHABLE_FRONTIER")

    def test_pose_latch(self):
        g = OccupancyGrid([".?"])
        s = ExplorationRehearsal()
        self.assertEqual(s.update(g, (0, 0), revision=0).status, "LOCALIZATION_LOST")
        self.assertEqual(s.update(g, (0, 0), revision=1, pose_verified=True).status, "LOCALIZATION_LOST")

    def test_stale_latch(self):
        g = OccupancyGrid([".?"])
        s = ExplorationRehearsal()
        s.update(g, (0, 0), revision=0, pose_verified=True)
        self.assertEqual(s.update(g, (0, 0), revision=0, pose_verified=True).status, "STALE_OBSERVATION")

    def test_cancel(self):
        s = ExplorationRehearsal()
        s.cancel()
        self.assertEqual(s.update(OccupancyGrid([".?"]), (0, 0), revision=0, pose_verified=True).status, "CANCELLED")

    def test_budget(self):
        s = ExplorationRehearsal(max_decisions=1)
        g = OccupancyGrid([".?"])
        s.update(g, (0, 0), revision=0, pose_verified=True)
        self.assertEqual(s.update(g, (0, 0), revision=1, pose_verified=True).status, "BUDGET_EXHAUSTED")

    def test_oracle_explores_connected_free_cells(self):
        known, status = run()
        self.assertIn(status, ("NO_REACHABLE_FRONTIER", "MAP_KNOWN"))
        for r, row in enumerate(WORLD):
            for c, cell in enumerate(row):
                if cell == ".":
                    self.assertEqual(known[r][c], ".")


class ExplorationVoiceTests(unittest.TestCase):
    def test_dormant(self):
        from src.voice.wake import WakeGate
        self.assertEqual(WakeGate().accept("explore the apartment").kind, "IGNORE")

    def test_wake_explore(self):
        from src.voice.wake import WakeGate
        gate = WakeGate()
        self.assertEqual(gate.accept("Hello Iris").kind, "WAKE")
        self.assertEqual(gate.accept("Explore and map the apartment.").kind, "EXPLORE")
        self.assertEqual(gate.accept("Explore the apartment").kind, "IGNORE")

    def test_assistant_preview_not_dispatch(self):
        from src.runtime.assistant import Assistant
        from src.mapping.semantic_map import SemanticMap
        assistant = Assistant(SemanticMap())
        answer = assistant.handle("Hello Iris, explore the apartment.")
        self.assertIn("Motors are disabled", answer)
        self.assertIsNone(assistant.pending)
