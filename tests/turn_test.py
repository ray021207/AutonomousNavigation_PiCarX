"""Provisional right-turn experiment, not precise heading control.
Open-loop test on a clear, level floor with supervision and power cutoff.
"""
from picarx import Picarx
import time

px = Picarx()

try:
    px.stop()
    px.set_dir_servo_angle(0)
    print("Starting in 3 seconds...")
    time.sleep(3)
    print("Turning right")
    px.set_dir_servo_angle(25)
    time.sleep(0.5)
    px.forward(20)
    time.sleep(2.2)
    px.stop()
    px.set_dir_servo_angle(0)
    print("Turn complete")
finally:
    px.stop()
    px.set_dir_servo_angle(0)
