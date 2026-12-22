"""Real-sonar / synthetic-route movement preview; NEVER commands a motor.

The route and pose used here are deliberately fictional. Live sonar validates
only the decision pipeline, not physical clearance, braking or localization.
"""
import argparse
from collections import Counter
import json
import time
from types import SimpleNamespace

from src.movement.preview_guard import MotionPreviewGuard, MotionRequest


def preview(guard, *, now, distance, measured_at):
    # Fictional forward request; no steering or motor call is possible here.
    return guard.evaluate(MotionRequest(15, 0, now), now=now,
                          distance_cm=distance, measured_at=measured_at,
                          pose_verified=True, path_verified=True)


def demo():
    guard = MotionPreviewGuard()
    guard.arm(operator_confirmed=True)
    for i, distance in enumerate((60, 30, 15, 60)):
        result = preview(guard, now=float(i + 1), distance=distance,
                         measured_at=float(i + 1))
        print(f"Distance {distance:3} cm | {result.reason:35} | simulated speed {result.speed:g}")
    print("SIMULATION ONLY. No hardware initialized.")


def live(duration):
    # Use the same sonar-only initialization as the verified stationary monitor.
    # Do not instantiate Picarx, its steering or motor controllers.
    from picarx import Picarx
    from src.hardware.ultrasonic import UltrasonicSensor

    Pin = Picarx.__init__.__globals__["Pin"]
    Ultrasonic = Picarx.__init__.__globals__["Ultrasonic"]
    hardware = Ultrasonic(Pin("D2"), Pin("D3", mode=Pin.IN, pull=Pin.PULL_DOWN), timeout=.02)
    counts = Counter()
    guard = MotionPreviewGuard()
    previous = None
    samples = 0
    try:
        sensor = UltrasonicSensor(SimpleNamespace(ultrasonic=hardware))
        print("LIVE SONAR / SYNTHETIC ROUTE ONLY. No motor initialization or output.", flush=True)
        print("Start with a cardboard target about 60 cm ahead. After start, move it to 30 cm, then 15 cm, then 60 cm.", flush=True)
        if input("Chassis stationary, wheels clear, hands clear? Type PREVIEW: ").strip() != "PREVIEW":
            return
        guard.arm(operator_confirmed=True)
        end = time.monotonic() + duration
        next_sample = time.monotonic()
        while time.monotonic() < end:
            time.sleep(max(0, next_sample - time.monotonic()))
            if time.monotonic() >= end:
                break
            distance, measured_at = sensor.read()
            now = time.monotonic()
            result = preview(guard, now=now, distance=distance, measured_at=measured_at)
            samples += 1
            counts[result.reason] += 1
            status = (result.state, result.reason, result.speed)
            if status != previous or samples % 10 == 0:
                print(f"{samples:03d} | distance={distance} cm | {result.reason} | simulated speed={result.speed:g}", flush=True)
                previous = status
            next_sample += .1
            if next_sample < now:
                next_sample = now + .1
    except KeyboardInterrupt:
        print("Preview cancelled.", flush=True)
    finally:
        guard.cancel()
        hardware.close()
        print(json.dumps({"samples": samples, "decision_counts": dict(counts),
                          "final_state": guard.state, "motor_commands_dispatched": 0,
                          "pose": "SYNTHETIC", "physical_avoidance_verified": False}, indent=2), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--live", action="store_true", help="Read real sonar only; no motor control")
    p.add_argument("--duration", type=int, default=25, choices=range(5, 61), metavar="5..60")
    a = p.parse_args()
    if a.live:
        live(a.duration)
    else:
        demo()


if __name__ == "__main__":
    main()
