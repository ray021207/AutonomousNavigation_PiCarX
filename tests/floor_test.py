"""Open-loop floor test. Clear level floor, supervision, physical cutoff."""
from picarx import Picarx
import time

px = Picarx()

try:
    px.stop()
    px.set_dir_servo_angle(0)
    print("Starting in 3 seconds...")
    time.sleep(3)
    print("Driving straight")
    px.forward(20)
    time.sleep(1)
    px.stop()
    print("Stopped")
except KeyboardInterrupt:
    print("Emergency stop requested")
finally:
    px.stop()
    px.set_dir_servo_angle(0)
