from picarx import Picarx
import time

px = Picarx()

try:
    while True:
        distance = round(px.ultrasonic.read(), 2)
        print(f"Distance: {distance} cm")
        time.sleep(0.5)
except KeyboardInterrupt:
    print("\nSensor test stopped.")
finally:
    px.stop()
