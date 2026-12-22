import unittest
from src.localization.tracking_audit import phase_summary, track_pair

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None


class TrackingSummaryTests(unittest.TestCase):
    def test_by_phase(self):
        data = [{"phase": "HOLD", "tracked": 70, "median_displacement_px": .1},
                {"phase": "TURN", "tracked": 5, "median_displacement_px": None},
                {"phase": "TURN", "tracked": 45, "median_displacement_px": 12}]
        s = phase_summary(data)
        self.assertEqual(s["HOLD"]["low_track_pairs"], 0)
        self.assertEqual(s["TURN"]["low_track_pairs"], 1)
        self.assertEqual(s["TURN"]["median_displacement_px"], 12)

    @unittest.skipIf(cv2 is None, "OpenCV unavailable")
    def test_synthetic_translation(self):
        img = np.zeros((240, 320), dtype=np.uint8)
        for y in range(24, 220, 24):
            for x in range(24, 300, 24):
                cv2.rectangle(img, (x, y), (x+7, y+7), 255, -1)
        moved = cv2.warpAffine(img, np.float32([[1, 0, 3], [0, 1, 4]]), (320, 240))
        r = track_pair(img, moved)
        self.assertGreater(r["tracked"], 30)
        self.assertAlmostEqual(r["median_displacement_px"], 5, delta=.5)

    @unittest.skipIf(cv2 is None, "OpenCV unavailable")
    def test_blank(self):
        img = np.zeros((80, 80), dtype=np.uint8)
        self.assertEqual(track_pair(img, img)["tracked"], 0)
