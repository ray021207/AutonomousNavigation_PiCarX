import unittest
from src.safety.watchdog_model import WatchdogModel


class WatchdogTests(unittest.TestCase):
    def armed(self):
        w = WatchdogModel()
        self.assertTrue(w.arm(1, physical_reset=True, interlocks_ok=True))
        return w

    def test_default_off(self):
        w = WatchdogModel()
        self.assertFalse(w.tick(0, interlocks_ok=True))
        self.assertFalse(w.heartbeat(.1, 1, interlocks_ok=True, motion_requested=True))

    def test_local_arming_not_permission(self):
        w = self.armed()
        self.assertFalse(w.tick(1.01, interlocks_ok=True))
        self.assertTrue(w.heartbeat(1.02, 0, interlocks_ok=True, motion_requested=True))

    def test_timeout_latches(self):
        w = self.armed()
        w.heartbeat(1.05, 0, interlocks_ok=True, motion_requested=True)
        self.assertFalse(w.tick(1.30, interlocks_ok=True))
        self.assertFalse(w.heartbeat(1.31, 1, interlocks_ok=True, motion_requested=True))
        self.assertEqual(w.state, "LATCHED")

    def test_interlock_loss(self):
        w = self.armed()
        w.heartbeat(1.05, 0, interlocks_ok=True, motion_requested=True)
        self.assertFalse(w.tick(1.06))
        self.assertEqual(w.state, "LATCHED")

    def test_replay(self):
        w = self.armed()
        w.heartbeat(1.05, 0, interlocks_ok=True, motion_requested=True)
        self.assertFalse(w.heartbeat(1.06, 0, interlocks_ok=True, motion_requested=True))

    def test_backwards_clock(self):
        w = self.armed()
        self.assertFalse(w.tick(.99, interlocks_ok=True))
        self.assertEqual(w.state, "LATCHED")

    def test_stop_requires_local_reset(self):
        w = self.armed()
        w.stop()
        self.assertFalse(w.arm(1.1, interlocks_ok=True))
        self.assertTrue(w.arm(1.2, physical_reset=True, interlocks_ok=True))
        self.assertFalse(w.tick(1.21, interlocks_ok=True))

    def test_heartbeat_request_stop(self):
        w = self.armed()
        self.assertFalse(w.heartbeat(1.02, 0, interlocks_ok=True))
        self.assertEqual(w.state, "LATCHED")
