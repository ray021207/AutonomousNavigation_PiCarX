"""Capture a single stationary Pi camera frame to a local path."""
import argparse
import subprocess
from pathlib import Path


def capture_image(path):
    path = Path(path).resolve()
    if path.suffix.lower() not in (".jpg", ".jpeg"):
        raise ValueError("Choose a JPEG output path")
    if path.exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["rpicam-still", "-n", "-t", "2000",
                    "--width", "640", "--height", "480",
                    "-o", str(path)], check=True, timeout=15)
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError("No image saved")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    args = parser.parse_args()
    print(capture_image(args.path))
