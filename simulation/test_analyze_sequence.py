import unittest
from src.localization.analyze_sequence import bracket, clock_candidate


class TimingAuditTests(unittest.TestCase):
    def test_offset_and_age(self):
        f = {"sensor_timestamp_ns": 10_000_000_000,
             "host_boottime_ns": 10_030_000_000,
             "host_monotonic_ns": 9_030_000_000,
             "request_before_monotonic_ns": 9_020_000_000,
             "request_after_monotonic_ns": 9_029_000_000}
        self.assertEqual(clock_candidate(f), (9.0, 1000.0, 29.0))

    def test_missing(self):
        with self.assertRaises(ValueError):
            clock_candidate({})

    def test_bracket(self):
        width, nearest = bracket([1.0, 1.02], 1.006)
        self.assertAlmostEqual(width, 20)
        self.assertAlmostEqual(nearest, 6)

    def test_outside_no_extrapolation(self):
        self.assertIsNone(bracket([1, 2], .9))
        self.assertIsNone(bracket([1, 2], 2.1))

    def test_exact(self):
        self.assertEqual(bracket([1, 2], 2), (0, 0))
