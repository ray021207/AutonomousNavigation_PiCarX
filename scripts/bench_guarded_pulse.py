"""Supervised elevated-only obstacle gate + single forward pulse.

No floor testing. No voice path. A host/I2C failure may prevent normal stop.
No sensor calls, logging or planning while motor power is commanded, and no
automatic retry. This only validates pre-motion gating, not dynamic braking.
"""
import argparse
import math
import subprocess
import time

from src.safety.controller import evaluate_reading, safe_forward_speed
from src.hardware.ultrasonic import UltrasonicSensor


SPEED = 10
PULSE_SECONDS = .2


def pulse_if_clear(robot, sensor, *, clock=time.monotonic, sleep=time.sleep):
    """A stationary obstacle gate for a bench-only pulse, injectable for tests."""
    try:
        # Require three consecutive CLEAR samples (not merely SLOW).
        for i in range(3):
            distance, measured_at = sensor.read()
            now = clock()
            # Reject bool, missing/nonfinite and stale data without propulsion.
            if (type(distance) not in (int, float) or
                    type(measured_at) not in (int, float) or
                    not math.isfinite(measured_at)):
                return "BLOCKED_INVALID_READING"
            age = now - measured_at
            if evaluate_reading(distance, age) != "CLEAR":
                return "BLOCKED_OR_INVALID"
            if i < 2:
                sleep(.1)
        # Recompute freshness immediately before dispatch; no I/O or print here.
        age = clock() - measured_at
        if (evaluate_reading(distance, age) != "CLEAR" or
                safe_forward_speed(SPEED, distance, age) != SPEED):
            return "BLOCKED_STALE"
        robot.forward(SPEED)
        sleep(PULSE_SECONDS)
        return "PULSE_STOP_REQUESTED"
    finally:
        robot.stop()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--execute", action="store_true", help="Elevated, attended bench only")
    a = p.parse_args()
    print("Stock Robot HAT, 3 fresh clear samples, one 0.2 s forward pulse at vendor setting 10.", flush=True)
    if not a.execute:
        print("PREVIEW ONLY. No hardware initialized.")
        return
    if input("Secure stand, wheels clear, battery only, physical power switch checked and reachable? Type BENCH: ").strip() != "BENCH":
        return
    subprocess.run(["sudo", "-n", "true"], check=True, timeout=3)
    from picarx import Picarx
    robot = None
    try:
        robot = Picarx()
        robot.stop()
        robot.set_dir_servo_angle(0)
        print("Ready. Use a stationary cardboard target. Do not move target during the pulse.", flush=True)
        if input("Both wheels stationary, hands clear, power switch reachable? Type CHECK: ").strip() != "CHECK":
            return
        status = pulse_if_clear(robot, UltrasonicSensor(robot))
        print("RESULT:", status, flush=True)
        print("Observe physical wheel behavior separately. No automatic rearm.", flush=True)
    finally:
        if robot is not None:
            robot.stop()


if __name__ == "__main__":
    main()
