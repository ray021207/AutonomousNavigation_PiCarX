"""Read local vendor sources without constructing a robot."""
import inspect
from picarx import Picarx


if __name__ == "__main__":
    for name in ("__init__", "set_motor_speed", "forward", "stop", "set_dir_servo_angle"):
        print("\n==", name, "==")
        print(inspect.getsource(getattr(Picarx, name)))
    for name in ("utils", "fileDB"):
        obj = Picarx.__init__.__globals__.get(name)
        if obj is not None:
            try:
                print("\n==", name, "==")
                print(inspect.getsource(obj.reset_mcu if name == "utils" else obj))
            except (AttributeError, TypeError, OSError) as exc:
                print("Unavailable:", exc)
    print("No hardware initialized.")
