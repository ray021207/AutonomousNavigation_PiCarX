import unittest
from src.localization.record_sequence import frame_metadata, intervals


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
