"""Stationary ultrasonic monitoring and latency benchmarking for IRIS.

Runs without initializing the full PiCar-X vehicle or its motors.
Uses the permanent single-attempt ultrasonic sensor adapter.
"""

import argparse
import math
import statistics
import time

from collections import Counter
from types import SimpleNamespace

from src.hardware.ultrasonic import UltrasonicSensor
from src.safety.controller import evaluate_reading


SAMPLE_RATE_HZ = 10
SAMPLE_INTERVAL = 1.0 / SAMPLE_RATE_HZ


def percentile(values, percentage):
    ordered = sorted(values)

    index = math.ceil(
        len(ordered) * percentage / 100
    ) - 1

    return ordered[max(0, index)]


def main():

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--samples",
        type=int,
        default=100
    )

    args = parser.parse_args()

    if args.samples <= 0:
        parser.error("--samples must be positive")

    from picarx import Picarx

    Pin = Picarx.__init__.__globals__["Pin"]
    Ultrasonic = Picarx.__init__.__globals__["Ultrasonic"]

    hardware = Ultrasonic(
        Pin("D2"),
        Pin(
            "D3",
            mode=Pin.IN,
            pull=Pin.PULL_DOWN
        ),
        timeout=0.02
    )

    robot = SimpleNamespace(ultrasonic=hardware)
    sensor = UltrasonicSensor(robot)

    decisions = Counter()
    latencies = []
    timestamps = []

    overruns = 0

    print("\n========== IRIS ULTRASONIC MONITOR ==========")
    print(f"Target sampling rate: {SAMPLE_RATE_HZ} Hz")
    print(f"Target sample count: {args.samples}")
    print("Measurement attempts: 1")
    print("No motor initialization.\n")

    try:

        input("Press Enter when ready...")

        start = time.monotonic()
        next_sample = start

        for index in range(args.samples):

            time.sleep(
                max(0, next_sample - time.monotonic())
            )

            distance, measured_at = sensor.read()

            age = time.monotonic() - measured_at

            decision = evaluate_reading(distance, age)

            completed_at = time.monotonic()

            latency_ms = (
                completed_at - measured_at
            ) * 1000

            timestamps.append(measured_at)
            latencies.append(latency_ms)
            decisions[decision] += 1

            print(
                f"Sample {index + 1:03d}/{args.samples} | "
                f"Distance: {distance} cm | "
                f"Latency: {latency_ms:.3f} ms | "
                f"Decision: {decision}"
            )

            next_sample += SAMPLE_INTERVAL

            now = time.monotonic()

            if now > next_sample:

                overruns += 1

                # Avoid immediate catch-up measurement bursts.
                next_sample = now + SAMPLE_INTERVAL

    except KeyboardInterrupt:

        print("\nMonitoring interrupted.")

    finally:

        hardware.close()

    print("\n========== MONITOR SUMMARY ==========")

    print(f"Samples collected: {len(latencies)}")
    print(f"Target rate: {SAMPLE_RATE_HZ} Hz")
    print(f"Scheduling overruns: {overruns}")
    print(f"Decision counts: {dict(decisions)}")

    if len(timestamps) > 1:

        duration = timestamps[-1] - timestamps[0]

        actual_rate = (
            len(timestamps) - 1
        ) / duration

        intervals = [
            (b - a) * 1000
            for a, b in zip(
                timestamps,
                timestamps[1:]
            )
        ]

        print(f"Actual sampling rate: {actual_rate:.3f} Hz")

        print(
            f"Median polling interval: "
            f"{statistics.median(intervals):.3f} ms"
        )

        print(
            f"Maximum polling interval: "
            f"{max(intervals):.3f} ms"
        )

    if latencies:

        print(
            f"Median processing latency: "
            f"{statistics.median(latencies):.3f} ms"
        )

        print(
            f"P95 processing latency: "
            f"{percentile(latencies, 95):.3f} ms"
        )

        print(
            f"Maximum processing latency: "
            f"{max(latencies):.3f} ms"
        )

    print("\nMonitoring completed.")
    print("No movement dispatched.")


if __name__ == "__main__":
    main()