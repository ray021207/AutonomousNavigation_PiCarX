# IRIS integration checkpoint — December 21, 2026 (Arizona)

## What is implemented, and what is not

This checkpoint adds an offline wake-phrase and one-command gate, energy-triggered
utterance capture, Linux speech output, a route-preview application and optional
boot service. It reuses existing natural language parsing and confirmed-edge
Dijkstra planning. The voice runtime has **no actuator connection**, by design.
Speech says "motors are disabled", never claims physical arrival. The optional
service is not installed/enabled or tested on the Pi yet.

The new guided map tool captures stationary viewpoints; the existing mapping CLI
records manually verified directed edges. Place recognition and OWLv2 search
are separately runnable candidate generators. The experimental two-frame
monocular geometry script estimates rotation and translation direction only;
there is no metric scale, trajectory, loop closure, bundle adjustment, global
map optimization or calibrated camera-to-IMU extrinsic/timestamp alignment.
This is **not completed visual SLAM or VIO**. The existing camera calibration
must be copied from private local data if absent. Do not create synthetic room
locations and present them as a real apartment map.

The route rehearsal uses the existing safety session and stops on invalid/stale
sensor evidence or an unexpected viewpoint. Forward arc preview uses a
constant-curvature bicycle approximation with unknown/occupied cells blocked;
this is not a verified trajectory follower or measured swept footprint.
The existing A* path is a grid path, not a directly drivable steering sequence.

Motor source inspection and a standalone supervised single-motor pulse script
are prepared. Default pulse invocation is a no-op preview; never enable it
before the power and cutoff gates below. A time.sleep pulse and finally stop
are **not** independent hardware protection. The original runaway/SSH loss
and the latest prompt conflict remain unresolved. No live drive behavior is
claimed. Locally developed motion-guard files are not in this remote snapshot. Review and commit them separately when available.
The remote standard-library discovery suite previously ran 86 tests; after
this checkpoint it runs 105 (19 new), in the development environment.
OpenCV is not installed in that environment, so the new two-view geometry
was syntax checked only, not exercised on images.

## Known resource budget

Pi 5 ARM64, 4 GiB RAM; observed ~3.35 GiB minimum available during the
60 s stationary concurrent sensor/YOLOE raw inference benchmark, no swap,
55.4 C, throttled=0x0. Latest boot 38.9–40 C, flags 0x0. Earlier disk
reading was ~49 GiB available; recheck rather than assuming current space.
Existing OWLv2 model ~156 MiB, YOLOE ONNX ~10.6 MiB, whisper English base
~142 MiB (if transferred), plus tokenizer files. No new model downloaded.
OWLv2 ~12.2 s/image and ~1.2 GiB RSS, YOLOE ~0.175 s raw inference at
4 threads but inaccurate in this scene; 2-thread vision + sensors gave
3.78 FPS raw saved-frame inference. Do not use either to certify free space.
Start with audio only, then profile camera/IMU, then on-demand semantic search.
Do not run multiple heavy models concurrently until actual benchmark passes.

## Tomorrow: ordered bring-up (December 22)

### 1. Sync and read-only diagnostics (motors physically disconnected)

Connect to the Pi using your existing SSH setup. On Pi:

```bash
cd ~/AutonomousNavigation_PiCarX
git status --short
git pull --ff-only origin main
bash scripts/iris_preflight.sh
python3 -m unittest discover -s simulation -p 'test_*.py'
python3 scripts/inspect_motor_api.py
```

If local modifications exist, inspect before pulling; never discard them.
Preflight reports real disk, battery/power flags, available devices and
dependencies. Zero flags at idle do not prove motor-load stability. Charge
with the vendor power supply arrangement, and disconnect charger/external
power before testing drive motors. Run source inspection rather than blindly
retrying prompts. Identify why vendor initialization invokes sudo.
No password should be pasted into chat or stored in code. Do not add
NOPASSWD or broad passwordless sudo rules. Physical cutoff must be accessible.

### 2. Rehearse voice commands with no hardware

```bash
python3 -m src.runtime.assistant --text
```

Enter "hello iris", then "go to kitchen"; no known start/map is expected.
"stop" always clears pending route preview, even before wake; this is a
transcript-level cancellation, **not** a real-time emergency stop.

### 3. Offline audio on the Pi

Check `arecord -l`, `aplay -l`, and the actual Linux whisper.cpp binary/model
paths; Windows .exe files are not usable on Linux. If missing, build official
whisper.cpp ARM64 using its upstream instructions and copy the existing GGML
model with scp; verify hash. Do not download another model unnecessarily.
If sounddevice missing, use an isolated venv with system packages and install
only that dependency (PortAudio system package if absent). For Linux TTS,
install espeak-ng using apt only if not present; test speaker and mic before
launching the service. Example, adjust actual paths and microphone index:

```bash
~/.venvs/iris-vision/bin/python -c 'import sounddevice as s; print(s.query_devices())'
espeak-ng "Hello. I am Iris."
~/.venvs/iris-vision/bin/python -m src.runtime.assistant \
  --executable "$HOME/whisper.cpp/build/bin/whisper-cli" \
  --model "$PWD/models/ggml-base.en.bin" --threshold 500
```

Audio is processed locally in temporary WAV files. Energy segmentation with
300 ms preroll, 600 ms quiet endpoint, up to ~8 s utterances; threshold is
provisional. Whisper CLI reloads for each utterance. No always-listening
dedicated wake model, no streaming ASR, no barge-in while transcribing/TTS.
Measure hello detection/misses, false wakes, speech latency, silence and
background noises. A local recorded wake-word model could replace this
prototype later; do not claim hands-free reliability before measurements.
Do not enable unattended boot until the audio tests pass. The optional
`deployment/iris-preview.service` runs as pi with no motor imports.
Create /home/pi/.config/iris-preview.env with absolute WHISPER_CLI and
WHISPER_MODEL paths, verify service audio access and venv path, then
install via sudo systemctl only after human review. No start pose is set
at boot, intentionally. Default route preview remains disarmed.

### 4. Teach a private apartment map with drive disabled

Keep camera fixed at calibrated angle. Carry/place robot by hand at each
viewpoint; capture only when stationary. Example, not a prebuilt map:

```bash
MAP=local_data/apartment/map.json
python3 -m src.mapping.teach --map "$MAP" --node hall --label hallway
python3 -m src.mapping.teach --map "$MAP" --node kitchen
```

Record bedroom, bathroom, entrance and intermediate doorways the same way.
Only after independently checking a real traversable connection, add each
direction separately. Example (do not blindly assert directions):

```bash
python3 -m src.mapping.cli --map "$MAP" connect hall kitchen --confirmed
python3 -m src.mapping.cli --map "$MAP" show
python3 -m src.runtime.assistant --text --map "$MAP" --start hall
```

Default costs are arbitrary units; enter measured route costs if available.
Human-confirm current viewpoint each session. Real images stay in local_data,
ignored by Git. Use existing place-recognition CLI on held-out views and
evaluate rejected/ambiguous locations, not merely top matches. For object
search run one bounded on-demand query:

```bash
~/.venvs/iris-vision/bin/python -m src.mapping.search_recorded \
  --map "$MAP" --query "a water bottle" --max-views 8
```

This searches only existing photos; not active exploration. It can mislabel or
miss objects. Do not feed predictions directly into motion.

### 5. Visual geometry and future metric SLAM

Capture ordered frames at the calibrated 1296x972 resolution and fixed camera,
under good lighting; no servo pan/tilt during geometry. Use actual intrinsics
JSON from calibration, not the camera calibration placeholder.

```bash
rpicam-still -n -t 2000 --width 1296 --height 972 -o local_data/vo1.jpg
# Reposition by hand with drive disabled; capture another overlapping view.
rpicam-still -n -t 2000 --width 1296 --height 972 -o local_data/vo2.jpg
~/.venvs/iris-vision/bin/python -m src.localization.visual_odometry \
  local_data/vo1.jpg local_data/vo2.jpg \
  --calibration /actual/path/to/camera_intrinsics.json
```

The new script rejects low feature count, low motion, ambiguous essential
matrix, planar degeneracy, weak cheirality. It is a feasibility diagnostic;
thresholds need measured tuning. Monocular translation has unknown scale.
Metric visual-inertial SLAM needs fixed calibrated camera-to-body/IMU
transformation, camera timestamps and IMU synchronization, noise and bias
model, sufficient motion/excitation, proper scale initialization, loop
closure and uncertainty. Evaluate upstream ORB-SLAM3 on recorded sequences
off-board first; ARM64 build, dependencies, GPLv3 and performance review
needed before adoption. Do not install a large ROS/SLAM stack blindly.

### 6. Motor commissioning — independent physical safety gates

First verify battery state, HAT power switch, mechanical condition, vendor
source/authentication and no unexpected initialization. Verify cutoff
independent of the Python process; if it cannot be established, stop.
Elevate chassis on a stable nonconductive stand, keep hands/wires away
from wheels, remove charger/other supplies, keep switch accessible.
Start with dry-run only:

```bash
python3 scripts/bench_motor_pulse.py --motor 1
```

Review the source and the actual vendor motor/power mapping. After diagnostics
and independent manual cutoff verification, a supervisor may explicitly
choose the separate single-pulse bench procedure. Script requires --execute,
typed BENCH and PULSE, never run unattended; use only one motor at a time.
If initialization stalls, prompts, unexpected movement, SSH loss, or
power flags appear, cut power and investigate; no repeat/escalation.
No automatic hardware timeout currently exists. Do not do floor runs until
an independent motor cutoff/watchdog is implemented and validated against
process crash, I2C failure and power faults, with measured motor-load
stability and accessible emergency stop. Test physical braking and
steering only with supervision in a controlled clear area; no stairs, people
or pets nearby. One forward ultrasonic sensor has side/rear/cliff blind spots.
Actual stopping distances must determine thresholds, not inference latency.

### 7. Autonomous motion acceptance (not implemented or passed)

Before enabling navigation: validated metric pose and confidence, measured
wheelbase/turn radius/swept clearance, physical braking and velocity
calibration, local sensor freshness and independent power cutoff, correct
path-following and stop behavior under failure. Verify cancellation, unknown
locations, blocked route recovery, alternate route, loss of localization,
verified arrival and beep. Test speech while motors disabled first.
Do not treat semantic detection or arbitrary grid cells as obstacles/free
space without calibrated measurements. Software can be prepared in one
session; physical commissioning and robust SLAM cannot be guaranteed in one day.

## Research references
- https://github.com/ggml-org/whisper.cpp — local CLI, model memory, build and WAV requirements.
- https://github.com/UZ-SLAMLab/ORB_SLAM3 — upstream visual/visual-inertial SLAM.
- https://docs.sunfounder.com/projects/robot-hat-v4/en/latest/robot_hat_v4/hardware_introduction.html — V4 power switch and motor ports.
- Existing docs/CAMERA_CALIBRATION.md, docs/IMU_CALIBRATION.md,
  docs/ULTRASONIC_VALIDATION.md and docs/VISION_AND_SENSOR_BENCHMARK.md.
