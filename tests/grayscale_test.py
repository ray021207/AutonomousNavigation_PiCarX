from picarx import Picarx
import time

px = Picarx()

try:
    while True:
        left, middle, right = px.get_grayscale_data()
        print(f"Left: {left:4} | Middle: {middle:4} | Right: {right:4}")
        time.sleep(0.5)
except KeyboardInterrupt:
    print("\nGrayscale test stopped.")
finally:
    px.stop()
