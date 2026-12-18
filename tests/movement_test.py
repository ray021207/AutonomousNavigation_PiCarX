"""Bench test: securely elevate all four wheels before running."""
from picarx import Picarx
import time

px = Picarx()

try:
    px.set_dir_servo_angle(0)
    time.sleep(0.5)
    print("Moving forward")
    px.forward(20)
    time.sleep(1)
    px.stop()
    time.sleep(1)
    print("Moving backward")
    px.backward(20)
    time.sleep(1)
    px.stop()
    print("Movement test complete")
except KeyboardInterrupt:
    print("Test interrupted")
finally:
    px.stop()
    px.set_dir_servo_angle(0)
