#!/bin/bash
# Read-only checks; no sudo, no I2C probe, no motor initialization.
set -u
cd "$(dirname "$0")/.."
printf '\n=== IRIS READ-ONLY PREFLIGHT ===\n'
uname -m
python3 --version
git log -1 --oneline 2>/dev/null || true
free -h
df -h .
if command -v vcgencmd >/dev/null; then
  vcgencmd get_throttled
  vcgencmd measure_temp
fi
for tool in arecord aplay espeak-ng rpicam-still; do
  command -v "$tool" || echo "MISSING: $tool"
done
if command -v arecord >/dev/null; then arecord -l; fi
find models -maxdepth 3 -type f -printf '%p %s bytes\n' 2>/dev/null || true
python3 - <<'PY2'
import importlib.util
for name in ('picarx','robot_hat','smbus2','numpy','cv2','sounddevice','onnxruntime','tokenizers'):
    print(name, 'available' if importlib.util.find_spec(name) else 'missing')
PY2
printf '\nNo hardware initialized.\n'
