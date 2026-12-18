import math

STOP_DISTANCE = 20
SLOW_DISTANCE = 40

MIN_VALID_DISTANCE = 2
MAX_VALID_DISTANCE = 350


def evaluate_distance(distance):
    # Reject missing or invalid measurements
    if not isinstance(distance, (int, float)):
        return "STOP"

    if not math.isfinite(distance):
        return "STOP"

    if distance < MIN_VALID_DISTANCE or distance > MAX_VALID_DISTANCE:
        return "STOP"

    # Evaluate obstacle distance
    if distance <= STOP_DISTANCE:
        return "STOP"

    if distance <= SLOW_DISTANCE:
        return "SLOW"

    return "CLEAR"

MAX_READING_AGE = 0.5


def evaluate_reading(distance, age_seconds):

    if not isinstance(age_seconds, (int, float)):
        return "STOP"

    if not math.isfinite(age_seconds):
        return "STOP"

    if age_seconds < 0 or age_seconds >= MAX_READING_AGE:
        return "STOP"

    return evaluate_distance(distance)


MAX_SPEED = 20
SLOW_SPEED = 10


def safe_forward_speed(requested_speed, distance, age_seconds):

    if not isinstance(requested_speed, (int, float)):
        return 0

    if not math.isfinite(requested_speed):
        return 0

    if requested_speed <= 0:
        return 0

    decision = evaluate_reading(distance, age_seconds)

    if decision == "STOP":
        return 0

    if decision == "SLOW":
        return min(requested_speed, SLOW_SPEED)

    return min(requested_speed, MAX_SPEED)