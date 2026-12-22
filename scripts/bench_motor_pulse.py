"""Supervised, no-floor, single pulse. Never called by voice service.
No software can guarantee cutoff on an I2C/host failure. Review local source and
verify physical cutoff before use. Default mode does not import motor hardware.
"""
import argparse
import subprocess
import time


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--motor",type=int,choices=(1,2),required=True)
    p.add_argument("--execute",action="store_true")
    a=p.parse_args()
    print(f"Single motor {a.motor}, vendor setting 10, requested pulse 0.2 s")
    if not a.execute:
        print("PREVIEW ONLY. No hardware initialized.")
        return
    if input("Physical cutoff checked, chassis secure, wheels clear, battery only? Type BENCH: ").strip()!="BENCH":
        raise SystemExit("Cancelled")
    # Authenticate separately before invocation. Never ask for a password from
    # the application (vendor code may still involve subprocesses).
    subprocess.run(["sudo","-n","true"],check=True,timeout=3)
    from picarx import Picarx
    robot=None
    try:
        robot=Picarx()
        robot.stop()
        print("Controller initialized. If unexpected motion, cut power.")
        if input("Both wheels stationary and switch reachable? Type PULSE: ").strip()!="PULSE":
            return
        start=time.monotonic()
        robot.set_motor_speed(a.motor,10)
        time.sleep(.2)
        robot.stop()
        print(f"Stop returned after {(time.monotonic()-start)*1000:.1f} ms; observe physical stop separately.")
    finally:
        if robot is not None:
            robot.stop()


if __name__=="__main__":
    main()
