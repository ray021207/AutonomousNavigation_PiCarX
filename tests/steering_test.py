"""Bench test: securely elevate all four wheels before running."""
from picarx import Picarx
import time

px = Picarx()

try:
    px.stop()
    print("Center: 0 degrees")
    px.set_dir_servo_angle(0)
    time.sleep(3)
    print("Negative angle: -25 degrees")
    px.set_dir_servo_angle(-25)
    time.sleep(3)
    print("Positive angle: +25 degrees")
    px.set_dir_servo_angle(25)
    time.sleep(3)
    print("Returning to center")
    px.set_dir_servo_angle(0)
    time.sleep(1)
finally:
    px.stop()
    px.set_dir_servo_angle(0)
