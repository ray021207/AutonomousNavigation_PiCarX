import unittest
from src.localization.record_sequence import frame_metadata, intervals, motion_phase, exposure_gain


class RecorderTests(unittest.TestCase):
    def test_intervals(self):
        self.assertEqual(intervals([0, .02, .04])["rate_hz"], 50)
        self.assertEqual(intervals([0, .02, .04])["max_gap_ms"], 20)

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            intervals([1, 1])

    def test_invalid_rejected(self):
        with self.assertRaises(ValueError):
            intervals([1, float("nan")])

    def test_insufficient(self):
        self.assertIsNone(intervals([1])["rate_hz"])

    def test_metadata(self):
        data = frame_metadata({"SensorTimestamp": 12, "ScalerCrop": (0, 0, 2592, 1944)})
        self.assertEqual(data["sensor_timestamp_ns"], 12)
        self.assertEqual(data["scaler_crop"], [0, 0, 2592, 1944])

    def test_missing_timestamp(self):
        with self.assertRaises(ValueError):
            frame_metadata({})

    def test_calibration_phase_boundaries(self):
        self.assertEqual(motion_phase(0)[1], "HOLD")
        self.assertEqual(motion_phase(5)[1], "TRANSLATE")
        self.assertEqual(motion_phase(12)[1], "HOLD_AFTER_TRANSLATION")
        self.assertEqual(motion_phase(17)[1], "TURN")
        self.assertEqual(motion_phase(24)[1], "HOLD_FINAL")

    def test_exposure_compensation(self):
        self.assertAlmostEqual(exposure_gain(33000, 2, 10000, 1, 8), 6.6)
        self.assertEqual(exposure_gain(33000, 4, 10000, 1, 8), 8)

    def test_invalid_exposure(self):
        with self.assertRaises(ValueError):
            exposure_gain(0, 2, 10000, 1, 8)
