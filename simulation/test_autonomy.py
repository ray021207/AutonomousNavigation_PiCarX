"""Standard-library tests of offline modules; fake I/O is explicitly indicated."""
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from src.voice.intent_parser import NavigationGoal, parse_command
from src.voice.speech import WhisperCLI, validate_wav
from src.mapping.semantic_map import SemanticMap
from src.mapping.visual_search import rank_views
from src.perception.vision import Match, _queries
from src.localization.yaw import GyroSample, stationary_bias, YawEstimator
from src.hardware.mpu6050 import MPU6050, signed16
from src.navigation.planner import plan_goal, shortest_path
from src.navigation.session import NavigationSession


def fixture():
    graph = SemanticMap()
    graph.add_viewpoint("a", ["first area"])
    graph.add_viewpoint("b", ["yellow umbrella", "shared room"])
    graph.add_viewpoint("c", ["unique destination", "shared room"])
    graph.add_viewpoint("d", ["unreachable"])
    graph.connect("a", "b", 1, confirmed=True)
    graph.connect("b", "c", 1, confirmed=True)
    graph.connect("a", "c", 5, confirmed=True)
    return graph


def sample_wav(path, rate=16000):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(b"\x00\x00" * 160)


class IntentTests(unittest.TestCase):
    def test_dynamic_description(self):
        self.assertEqual(parse_command("Find the teal violin case and beep"),
                         NavigationGoal("find", "teal violin case", True))

    def test_normalization(self):
        self.assertEqual(parse_command(" GO   NEAR  an easel! "),
                         NavigationGoal("go near", "easel"))

    def test_unrecognized(self):
        for text in (None, "", "drive forward", "go to", "go to the"):
            with self.subTest(text=text):
                self.assertIsNone(parse_command(text))


class SpeechTests(unittest.TestCase):
    def test_valid_pcm(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "s.wav"
            sample_wav(path)
            validate_wav(path)

    def test_invalid_rate(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "s.wav"
            sample_wav(path, 8000)
            with self.assertRaises(ValueError):
                validate_wav(path)

    def test_transcribe_adapter_mock(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "s.wav"
            model = Path(directory) / "local-model.bin"
            sample_wav(path)
            model.touch()

            def fake_run(args, **kwargs):
                self.assertEqual(args[0], "mock-whisper")
                self.assertTrue(kwargs["check"])
                Path(args[args.index("-of") + 1] + ".txt").write_text("Find an easel")
            with patch("src.voice.speech.subprocess.run", side_effect=fake_run):
                self.assertEqual(WhisperCLI("mock-whisper", model).transcribe(path),
                                 "Find an easel")


class GraphTests(unittest.TestCase):
    def test_overlapping_labels(self):
        self.assertEqual(fixture().match("shared room"), ("b", "c"))

    def test_unknown_label(self):
        self.assertEqual(fixture().match("unobserved object"), ())

    def test_confirmed_edges_only(self):
        with self.assertRaises(ValueError):
            fixture().connect("c", "d")

    def test_invalid_cost(self):
        for cost in (0, -1, float("nan"), float("inf"), True):
            with self.subTest(cost=cost), self.assertRaises(ValueError):
                fixture().connect("c", "d", cost, confirmed=True)

    def test_invalid_image_path(self):
        with self.assertRaises(ValueError):
            fixture().add_viewpoint("e", images=["../private.jpg"])

    def test_portable_paths(self):
        graph = SemanticMap()
        graph.add_viewpoint("a", images=[r"views\entry.jpg"])
        self.assertEqual(graph.nodes["a"].images, ("views/entry.jpg",))
        for path in (r"C:\private.jpg", r"..\private.jpg", "/private.jpg"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                graph.add_viewpoint("b", images=[path])

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "m.json"
            graph = fixture()
            graph.save(path)
            self.assertEqual(SemanticMap.load(path).to_dict(), graph.to_dict())

    def test_duplicate_viewpoint(self):
        with self.assertRaises(ValueError):
            fixture().add_viewpoint("A")


class VisualSearchTests(unittest.TestCase):
    def test_query_validation(self):
        self.assertEqual(_queries([" suitcase ", "suitcase", "hat"]), ("suitcase", "hat"))
        with self.assertRaises(ValueError):
            _queries([""])

    def test_view_rank_fake_matcher(self):
        class FakeMatcher:
            def match(self, path, queries):
                return [Match(queries[0], 0.5 if path.name == "one.jpg" else 0.2)]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for file in ("one.jpg", "two.jpg"):
                (root / file).touch()
            graph = SemanticMap()
            graph.add_viewpoint("a", images=["two.jpg"])
            graph.add_viewpoint("b", images=["one.jpg"])
            candidates = rank_views(graph, root, "arbitrary query", FakeMatcher())
            self.assertEqual([c.viewpoint for c in candidates], ["b", "a"])

    def test_missing_image_rejected(self):
        graph = SemanticMap()
        graph.add_viewpoint("a", images=["absent.jpg"])
        with tempfile.TemporaryDirectory() as directory, self.assertRaises(FileNotFoundError):
            rank_views(graph, directory, "query", None)


class YawTests(unittest.TestCase):
    def test_stationary_calibration(self):
        bias = stationary_bias(GyroSample(i * .02, 2.5) for i in range(30))
        self.assertEqual(bias, 2.5)

    def test_calibration_instability(self):
        with self.assertRaises(ValueError):
            stationary_bias(GyroSample(i * .02, 10 * (-1)**i) for i in range(30))

    def test_constant_rate(self):
        estimator = YawEstimator(bias=2)
        for i in range(11):
            angle = estimator.update(GyroSample(i * .1, 92))
        self.assertAlmostEqual(angle, 90)

    def test_gap_invalidates(self):
        estimator = YawEstimator()
        estimator.update(GyroSample(1, 0))
        with self.assertRaises(ValueError):
            estimator.update(GyroSample(2, 0))
        with self.assertRaises(RuntimeError):
            estimator.update(GyroSample(2.1, 0))

    def test_timestamp_backwards(self):
        estimator = YawEstimator()
        estimator.update(GyroSample(1, 0))
        with self.assertRaises(ValueError):
            estimator.update(GyroSample(.9, 0))

    def test_signed_register(self):
        self.assertEqual(signed16(0xff, 0x7d), -131)
        self.assertEqual(signed16(0, 131), 131)

    def test_mock_bus_read(self):
        class Bus:
            def read_i2c_block_data(self, address, register, count):
                self.request = address, register, count
                return [0, 0, 0, 0, 0xff, 0x7d]
        bus = Bus()
        self.assertEqual(MPU6050(bus).read().degrees_per_second, -1.0)
        self.assertEqual(bus.request, (0x68, 0x43, 6))


class PlanTests(unittest.TestCase):
    def test_shortest_path(self):
        self.assertEqual(shortest_path(fixture(), "a", "c"), (("a", "b", "c"), 2.0))

    def test_blocked_edge_replan(self):
        self.assertEqual(shortest_path(fixture(), "a", "c", {("b", "c")}),
                         (("a", "c"), 5.0))

    def test_directed_graph(self):
        self.assertEqual(shortest_path(fixture(), "c", "a"), ((), None))

    def test_unknown_goal(self):
        self.assertEqual(plan_goal(fixture(), "a", parse_command("Find a kite")).status,
                         "UNKNOWN_DESTINATION")

    def test_unknown_start(self):
        self.assertEqual(plan_goal(fixture(), None,
                         parse_command("Find a yellow umbrella")).status, "UNKNOWN_START")

    def test_ambiguity(self):
        goal = parse_command("Go to the shared room")
        self.assertEqual(plan_goal(fixture(), "a", goal).status, "AMBIGUOUS")
        self.assertEqual(plan_goal(fixture(), "a", goal, selected_viewpoint="b").route,
                         ("a", "b"))

    def test_unreachable(self):
        self.assertEqual(plan_goal(fixture(), "a", parse_command("Find unreachable")).status,
                         "UNREACHABLE")

    def test_invalid_goal(self):
        self.assertEqual(plan_goal(fixture(), "a", None).status, "INVALID_GOAL")


class SessionTests(unittest.TestCase):
    def session(self):
        goal = parse_command("Find the unique destination and beep")
        return NavigationSession(plan_goal(fixture(), "a", goal), goal)

    def test_no_motion_before_start(self):
        session = self.session()
        self.assertEqual(session.safety_decision(20, 100, .1), 0)

    def test_stop_latches_until_resume(self):
        session = self.session()
        session.start()
        self.assertEqual(session.safety_decision(20, 100, .1), 20)
        self.assertEqual(session.safety_decision(20, 30, .1), 10)
        self.assertEqual(session.safety_decision(20, -2, .1), 0)
        self.assertEqual(session.safety_decision(20, 100, .1), 0)
        self.assertEqual(session.state, "BLOCKED")
        session.resume()
        self.assertEqual(session.safety_decision(20, 100, .1), 20)

    def test_stale_reading_stops(self):
        session = self.session()
        session.start()
        self.assertEqual(session.safety_decision(20, 100, .5), 0)

    def test_arrival_requires_verification(self):
        session = self.session()
        session.start()
        self.assertFalse(session.confirm_viewpoint("b"))
        self.assertTrue(session.confirm_viewpoint("b", independently_verified=True))
        self.assertTrue(session.confirm_viewpoint("c", independently_verified=True))
        self.assertFalse(session.beep_requested)
        self.assertFalse(session.confirm_arrival())
        self.assertTrue(session.confirm_arrival(independently_verified=True))
        self.assertTrue(session.beep_requested)
        self.assertEqual(session.safety_decision(20, 100, .1), 0)

    def test_localization_lost(self):
        session = self.session()
        session.start()
        self.assertFalse(session.confirm_viewpoint("wrong", independently_verified=True))
        self.assertEqual(session.state, "LOCALIZATION_LOST")
        self.assertEqual(session.safety_decision(20, 100, .1), 0)

    def test_cancel(self):
        session = self.session()
        session.start()
        session.cancel()
        self.assertEqual(session.safety_decision(20, 100, .1), 0)
        self.assertFalse(session.beep_requested)


if __name__ == "__main__":
    unittest.main(verbosity=2)
