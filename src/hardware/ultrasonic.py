"""Ultrasonic sensor interface for IRIS.

Single-attempt measurements minimize retry latency.
Invalid readings are passed to the safety controller.
"""

import time


class UltrasonicSensor:

    def __init__(self, robot):
        self.robot = robot

    def read(self):
        measured_at = time.monotonic()

        try:
            distance = self.robot.ultrasonic.read(times=1)

        except Exception:
            distance = None

        return distance, measured_at