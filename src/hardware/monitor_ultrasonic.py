import time

from src.hardware.ultrasonic import UltrasonicSensor
from src.safety.controller import evaluate_reading


def main():
    from picarx import Picarx

    robot = Picarx()
    sensor = UltrasonicSensor(robot)

    try:
        robot.stop()

        while True:
            distance, measured_at = sensor.read()

            age = time.monotonic() - measured_at

            decision = evaluate_reading(distance, age)

            print(
                f"Distance: {distance} cm | "
                f"Age: {age:.4f}s | "
                f"Decision: {decision}"
            )

            time.sleep(0.2)

    except KeyboardInterrupt:
        print("\nSensor monitoring stopped.")

    finally:
        robot.stop()


if __name__ == "__main__":
    main()