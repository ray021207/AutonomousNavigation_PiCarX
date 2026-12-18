from src.safety.controller import safe_forward_speed


class MovementController:

    def __init__(self, motor):
        self.motor = motor

    def move_forward(self, requested_speed, distance, age_seconds):

        allowed_speed = safe_forward_speed(
            requested_speed,
            distance,
            age_seconds
        )

        if allowed_speed == 0:
            self.motor.stop()

        else:
            self.motor.forward(allowed_speed)

        return allowed_speed

    def stop(self):
        self.motor.stop()