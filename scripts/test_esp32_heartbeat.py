"""USB-only synthetic heartbeat experiment. No GPIO or motor commands."""
import argparse
import time


def send(port, command):
    port.write((command + "\n").encode("ascii"))


def expect(port, prefix, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        line = port.readline().decode("ascii", errors="replace").strip()
        if line:
            print("ESP32:", line, flush=True)
            if line.startswith(prefix):
                return line
            if line in ("HB_REJECTED", "INVALID_INPUT") and prefix != line:
                raise RuntimeError(f"Unexpected response: {line}")
    raise RuntimeError(f"Missing response: {prefix}")


def main():
    import serial
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", required=True)
    args = p.parse_args()
    with serial.Serial(args.port, 115200, timeout=.04, write_timeout=.2) as link:
        try:
            time.sleep(2)
            link.reset_input_buffer()
            send(link, "STATUS")
            expect(link, "DRY_RUN_ONLY", 2)
            send(link, "HOST_TEST")
            expect(link, "HOST_READY", .15)
            for seq in range(15):
                start = time.monotonic()
                send(link, f"HB {seq}")
                expect(link, "HB_OK", .16)
                if seq < 14:
                    time.sleep(max(0, .1 - (time.monotonic() - start)))
            print("Withholding all heartbeats...", flush=True)
            line = expect(link, "HOST_TIMEOUT age_ms=", 2)
            age = int(line.split("=")[-1])
            if not 250 <= age <= 350:
                raise RuntimeError(f"Unexpected timeout age: {age}")
            send(link, "HB 15")
            expect(link, "HB_REJECTED", 1)
            print("PASS: USB host heartbeat interruption and late-heartbeat rejection")
            print("Simulated permit only. No physical output was switched.")
        finally:
            send(link, "STOP")


if __name__ == "__main__":
    main()
