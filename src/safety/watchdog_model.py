"""Pure reference model of an independent, normally-off propulsion permit.

Not a hardware watchdog, GPIO driver, transport or motor controller. A separate
powered controller and verified physical cutoff must implement this policy.
Time values represent the independent controller's local monotonic clock.
"""
import math


class WatchdogModel:
    def __init__(self, lease_seconds=0.25):
        if (not isinstance(lease_seconds, (int, float)) or isinstance(lease_seconds, bool)
                or not math.isfinite(lease_seconds) or lease_seconds <= 0):
            raise ValueError("Positive finite lease required")
        self.lease = lease_seconds
        self.state = "DISARMED"
        self.deadline = None
        self.last_time = None
        self.last_sequence = None

    def _latch(self):
        self.state = "LATCHED"
        self.deadline = None
        return False

    def _clock(self, now):
        if (not isinstance(now, (float, int)) or isinstance(now, bool)
                or not math.isfinite(now) or now < 0
                or (self.last_time is not None and now < self.last_time)):
            return self._latch()
        self.last_time = now
        return True

    def arm(self, now, *, physical_reset=False, interlocks_ok=False):
        """Local operator action; arm does not energize the simulated permit."""
        if not self._clock(now):
            return False
        if physical_reset is not True or interlocks_ok is not True:
            return self._latch()
        if self.state in ("ARMED", "PERMITTED"):
            return self._latch()
        self.state = "ARMED"
        self.deadline = now + self.lease
        self.last_sequence = None
        return True

    def tick(self, now, *, interlocks_ok=False):
        if not self._clock(now) or interlocks_ok is not True:
            return self._latch()
        if self.state in ("ARMED", "PERMITTED") and now >= self.deadline:
            return self._latch()
        return self.state == "PERMITTED"

    def heartbeat(self, now, sequence, *, interlocks_ok=False, motion_requested=False):
        self.tick(now, interlocks_ok=interlocks_ok)
        if self.state not in ("ARMED", "PERMITTED"):
            return False
        if (type(sequence) is not int or sequence < 0
                or (self.last_sequence is not None and sequence <= self.last_sequence)):
            return self._latch()
        if motion_requested is not True:
            return self._latch()
        self.last_sequence = sequence
        self.deadline = now + self.lease
        self.state = "PERMITTED"
        return True

    def stop(self):
        return self._latch()
