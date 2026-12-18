import time


class UltrasonicSensor:

    def __init__(self, robot):
        self.robot = robot

    def read(self):
        measured_at = time.monotonic()

        try:
            distance = self.robot.ultrasonic.read()

        except Exception as error:
            print(f"Sensor error: {error}")
            distance = None

        return distance, measured_at