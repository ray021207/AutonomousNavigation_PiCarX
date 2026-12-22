"""Pure forward/steering command guard. No actuator or hardware import.

All commands are previews. A lease is checked only when evaluate() runs;
this is not an independent motor cutoff or a validated braking controller.
"""
from dataclasses import dataclass
import math

from src.safety.controller import evaluate_reading, safe_forward_speed

LEASE_SECONDS = 0.25
# This is a preview bound, not a measured swept footprint or safe steer angle.
STEERING_LIMIT_DEG = 15.0


def finite_number(value):
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


@dataclass(frozen=True)
class MotionRequest:
    speed: float
    steering_deg: float
    issued_at: float


@dataclass(frozen=True)
class MotionDecision:
    state: str
    speed: float = 0.0
    steering_deg: float = 0.0
    reason: str = ""


class MotionPreviewGuard:
    """One explicit arm per session; any fault/cancel latches until new session.

    Treat pose and path verification as independent input gates. This module
    cannot certify them. Sonar alone must never authorize a real turn.
    """

    def __init__(self):
        self.state = "DISARMED"
        self.reason = "not_armed"
        self._last_now = None
        self._last_sensor_time = None
        self._last_request = None

    def arm(self, *, operator_confirmed=False):
        if self.state != "DISARMED" or operator_confirmed is not True:
            return False
        self.state = "ARMED"
        self.reason = "awaiting_inputs"
        return True

    def cancel(self):
        return self._latch("cancelled")

    def _latch(self, reason):
        if self.state != "LATCHED":
            self.state = "LATCHED"
            self.reason = reason
        return MotionDecision(self.state, reason=self.reason)

    def evaluate(self, request, *, now, distance_cm, measured_at,
                 pose_verified=False, path_verified=False):
        if self.state != "ARMED":
            return MotionDecision(self.state, reason=self.reason)
        if (not finite_number(now) or now < 0 or
                (self._last_now is not None and now < self._last_now)):
            return self._latch("invalid_clock")
        self._last_now = now
        if not isinstance(request, MotionRequest):
            return self._latch("missing_command")
        if not all(finite_number(v) for v in
                   (request.speed, request.steering_deg, request.issued_at)):
            return self._latch("invalid_command")
        if not (0 < request.speed <= 100 and
                abs(request.steering_deg) <= STEERING_LIMIT_DEG):
            return self._latch("unsupported_command")
        if request.issued_at < 0 or not 0 <= now - request.issued_at < LEASE_SECONDS:
            return self._latch("expired_or_future_command")
        if self._last_request is not None:
            previous = self._last_request
            if (request.issued_at < previous.issued_at or
                    (request.issued_at == previous.issued_at and request != previous)):
                return self._latch("command_replay_or_conflict")
        self._last_request = request
        if pose_verified is not True:
            return self._latch("localization_unverified")
        if path_verified is not True:
            return self._latch("path_unverified")
        if (not finite_number(measured_at) or measured_at < 0 or
                (self._last_sensor_time is not None and measured_at < self._last_sensor_time)):
            return self._latch("invalid_sensor_timestamp")
        self._last_sensor_time = measured_at
        if not finite_number(distance_cm):
            return self._latch("invalid_distance")
        age = now - measured_at
        if not math.isfinite(age):
            return self._latch("invalid_sensor_timestamp")
        decision = evaluate_reading(distance_cm, age)
        if decision == "STOP":
            return self._latch("obstacle_or_invalid_stale_reading")
        speed = safe_forward_speed(request.speed, distance_cm, age)
        if speed <= 0:
            return self._latch("speed_rejected")
        return MotionDecision(self.state, speed, request.steering_deg, decision)
