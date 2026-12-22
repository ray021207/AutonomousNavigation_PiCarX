# IRIS - Open-Vocabulary Semantic Autonomous Navigation Robot

A hands-on robotics and edge-AI project using a Raspberry Pi 5 and SunFounder PiCar-X to develop a goal-oriented indoor robot.

## Goal

Say **"Go near the chair," "Go to the bedroom," "Go to the kitchen,"** or **"Find the light stand and beep."** The robot should understand the destination, localize itself, plan a feasible route, avoid obstacles, and confirm arrival without requiring manual steering instructions.

The project explores camera-based mapping and localization **without LiDAR**. These are development goals, not yet implemented capabilities.


## Latest development checkpoint — December 22, 2026

See [current integration checkpoint](docs/IRIS_CURRENT_CHECKPOINT.md) for measured
hardware/voice/camera results and next actions. IRIS uses the stock Robot HAT V4
for normal motion control; external relay experiments are deferred. The ESP32
USB heartbeat/LED diagnostic passed, but independent propulsion cutoff remains
unverified. No powered floor exploration is enabled. The next milestone is
hardware-free movement command integration and recorded-data localization.

- Pi audio wake/command and F3 voice playback tested; route preview only.
- Camera intrinsics, IMU and ultrasonic validated for initial integration work.
- YOLOE/OWLv2 Raspberry Pi benchmarks and concurrent sensor rates documented.
- Elevated motor pulses and steering commands observed; floor braking unverified.
- Visual recording and tracking diagnostics available; metric SLAM not complete.

## Historical development checkpoint - December 18, 2026 (superseded above)

### Computer vision
- Quantized OWLv2 ONNX inference verified on Windows.
- Dynamic object queries tested on real apartment images.
- Multi-view visual object search and viewpoint ranking verified.
- Real-image visual place recognition: identical-image control and a limited cross-view match succeeded; an unseen same-area image returned no ORB candidate. Resolution normalization and SIFT comparison recorded in [learning walkthrough](docs/LEARNING_WALKTHROUGH.md). No verified pose or real relocalization yet.
- False positives and occlusion remain limitations.
- Physical destination verification is still required.

### Voice interaction
- Offline Whisper Base English speech recognition verified.
- Flexible natural-language navigation intent parser implemented.
- Dialogue manager with clarification and retry handling implemented.
- Windows offline female text-to-speech integrated.
- Two-way verbal communication verified using real microphone input.

### Testing
- All 38 existing autonomy regression tests passed.
- All 18 additional natural-language command cases passed.

### Hardware integration
- Real ultrasonic measurements verified through the safety controller.
- Brief elevated-wheel motor activation verified.
- Unexpected continuous motor operation and SSH loss observed.
- Raspberry Pi undervoltage confirmed in system diagnostics.
- Both drive motors disconnected after unexpected rotation and SSH loss.
- Original battery recharged: ten idle readings (5.235–5.239 V) and ten readings during a bounded two-core CPU load (5.190–5.223 V), all with throttled=0x0; peak temperature 34°C.
- Motor-load power stability, independent cutoff and reliable watchdog remain unverified.
- MPU6050 headers soldered; electrical verification and I2C testing remain blocked. Do not power the unverified module or reconnect motors.

### Upcoming development
- Next: electrically verify MPU6050 (continuity and voltage compatibility), then test I2C and stationary measurements if safe.
- If IMU validation is blocked: acquire camera calibration images and a short fixed-pan/tilt test sequence with motors disconnected.
- Capture a controlled OV5647 camera dataset, calibrate intrinsics, retest ORB/SIFT on held-out and unrelated observations, then evaluate monocular SLAM and synchronized visual-inertial localization.
- Implement and verify independent motor cutoff/watchdog and bounded motion before further powered motor experiments.
- Profile Raspberry Pi vision, speech, localization and navigation resource usage.
- LLM research completed: Qwen3-0.6B Q4_K_M with llama.cpp is the initial candidate. Installation and multi-step reasoning deferred until core navigation and resource profiling are complete.

IRIS is currently a partially integrated robotics prototype.
Autonomous apartment navigation has not yet been demonstrated.

## Historical checkpoint — December 17, 2026 (superseded where updated above)

- [x] Raspberry Pi OS setup, system verification, software updates and wireless SSH
- [x] Mechanical assembly and Robot HAT V4 integration
- [x] Servo zeroing, alignment and motor direction calibration
- [x] Ultrasonic distance sensor validation against a ruler
- [x] Three-channel grayscale sensor raw readings and surface tests
- [x] Camera capture and wireless image transfer
- [x] Speaker and USB microphone tests; improved speech playback using FFmpeg
- [x] Basic forward/reverse/stop and steering tests
- [x] Straight-line motion measurement (three trials, approximately 27 cm in 1 s at motor setting 20)
- [x] Offline forward safety decision logic: 34 passing unit cases and obstacle-approach simulation
- [x] Reusable movement controller with simulated actuator: 6 passing integration cases (40 passing cases total)
- [x] Replay of recorded ultrasonic measurements and stationary sensor-monitor code (syntax checked)
- [x] Real laptop microphone recording, local Whisper Base English transcription and single-command spoken destination interpretation verified on Windows
- [x] Optional local vision model interfaces for open-vocabulary detection, image matching and scene captions (runtime validation pending)
- [x] Guided semantic/topological map, optional keyframe matching, relative-yaw and graph planner prototypes
- [x] Offline end-to-end simulator with latched safety stop and simulated arrival verification
- [x] 38 new offline tests passed; 78 total with legacy tests (Linux Python 3.12 and Windows Python 3.14)
- [x] Local occupancy grid and A* detour planning: 7 baseline tests, 6,366 traversal checks across 30 generated maps and 100 route comparisons against BFS; interactive replanning verified on Windows
- [ ] Real vision model inference and image experiments on Windows — **next manual phase**
- [ ] Raspberry Pi speech model performance and remaining dependency verification
- [ ] Live sensor timing, motor integration and physical safety-stop validation
- [ ] MPU6050 IMU integration (module received; headers need soldering)
- [ ] Closed-loop turning and navigation
- [ ] Live visual-inertial localization, metric mapping, autonomous exploration and goal-directed physical navigation

## Hardware

| Component | Role |
|---|---|
| Raspberry Pi 5 (4 GB) | Onboard processing |
| SunFounder PiCar-X / Robot HAT V4 | Front-wheel steering, rear-wheel drive, sensor interfaces and audio |
| OV5647 camera | Visual perception |
| Ultrasonic sensor | Forward range sensing |
| Three-channel grayscale sensor | Surface reflectivity |
| USB microphone and HAT speaker | Voice input and feedback |
| GY-521 MPU6500-compatible module | Inertial sensing, calibrated and integrated for initial experiments |

## Planned architecture

```text
Spoken destination
  -> speech recognition -> goal interpretation
  -> semantic map + localization -> route planning
  -> movement controller -> Robot HAT -> motors / steering
                ^                |
                |                v
       vision + IMU         obstacle safety checks
  -> verify arrival -> audible confirmation
```

A deterministic safety controller should gate all movement commands; an AI agent must not bypass it. The PiCar-X cannot turn in place and currently has no verified wheel encoders.

## Offline autonomy foundation — integrated on main

The former review branch was fast-forwarded into main in the original Windows clone. The local voice code was backed up and compared before integration. Use one project folder and one virtual environment. Start at [Step 10 in the learning walkthrough](docs/LEARNING_WALKTHROUGH.md).
See [architecture and phase log](docs/OFFLINE_AUTONOMY_ARCHITECTURE.md) for
the distinction between tested logic, untested optional adapters and deferred
physical integration. No live autonomous motor controller or full SLAM system
has been implemented.

## Repository guide

- [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) — durable handoff context, preferences, architecture and next action.
- [docs/HARDWARE_AND_TEST_LOG.md](docs/HARDWARE_AND_TEST_LOG.md) — assembly, wiring, calibration and test evidence.
- [docs/AUDIO_PIPELINE.md](docs/AUDIO_PIPELINE.md) — commands and audio settings.
- [tests/](tests/) — small Python hardware tests reconstructed from the working session.
- [src/safety/controller.py](src/safety/controller.py) — provisional distance/freshness checks and forward speed gating.
- [src/movement/controller.py](src/movement/controller.py) — motor interface integration with forward safety gating.
- [src/hardware/](src/hardware/) — timestamped ultrasonic adapter and stationary monitoring script; pending Pi verification.
- [src/voice/](src/voice/) — arbitrary destination parsing, microphone/Whisper CLI adapter, and opt-in single-command listener.
- [docs/VISION_RESEARCH.md](docs/VISION_RESEARCH.md) — open-vocabulary model decision and staged Pi 5 benchmark plan.
- [src/perception/](src/perception/) — optional CLIP, OWLv2 and BLIP experiments.
- [src/mapping/](src/mapping/) — guided persistent topological/semantic map and visual candidate ranking.
- [src/localization/](src/localization/) — relative gyro yaw and optional visual keyframe ranking.
- [src/navigation/](src/navigation/) — graph planner and offline state machine, no physical output.
- [simulation/](simulation/) — hardware-free unit cases, simulated actuator, scripted obstacle approach and recorded sensor replay.

## Offline development and tests

Initially developed from a Windows PowerShell virtual environment with Python 3.14.3; current Windows venv is Python 3.13.15, matching the Pi's Python 3.13 major/minor version. No third-party packages are needed for this prototype. From the repository root:

```bash
python -m simulation.test_safety
python -m simulation.test_reading_age
python -m simulation.test_safe_speed
python -m simulation.obstacle_scenario
python -m simulation.test_movement
python -m simulation.replay_ultrasonic
python -m simulation.test_autonomy
python -m simulation.demo_autonomy
python -m simulation.test_local_grid
python -m simulation.test_dynamic_grid
python -m simulation.test_local_planner
python -m simulation.demo_local_replan
```

Reported local results: 12 distance + 10 freshness + 12 speed cases passed; the scripted approach produced motor settings 20, 20, 20, 10, 10, 0 at distances 100, 70, 45, 35, 24, 18 cm. Six movement integration cases also passed. The recorded ultrasonic replay slowed at 23.30 and 22.76 cm and stopped at 15.82 cm. The replay uses real recorded distances but synthetic reading ages and a simulated motor, not live timing or physical motor output. These are not braking tests. The 20/40 cm thresholds, 2–350 cm accepted range, 0.5 s reading age cutoff and speed settings 20/10 are provisional. The timestamped adapter and stationary monitor passed syntax checks on Windows; both still require live Pi verification. A live movement loop, reliable independent motor cutoff, and physical stopping performance remain unverified.

The new offline suite ran 38 additional tests on Linux Python 3.12.16 and Windows Python 3.14.3. The local-grid tests and A* comparison suite also passed on Windows. The Windows venv was then moved to Python 3.13.15; the 38 autonomy tests passed again. Live microphone recording and Whisper inference succeeded on Windows; Pi speech performance is still pending.
Optional audio, vision and IMU adapters need separate dependency installation and
hardware/model validation. Do not install all optional dependencies blindly.
Apartment images, recordings and local maps stay in `local_data/`; downloaded
model weights stay in `models/`. Both paths are ignored by Git.

## Running the hardware tests

The original SunFounder libraries were installed on the Pi during the session. See the official [PiCar-X documentation](https://docs.sunfounder.com/projects/picar-x-v20/en/latest/) and [source repository](https://github.com/sunfounder/picar-x) for the installation process appropriate to the board and OS. The precise installation commands and upstream commit hashes have not yet been recorded.

Run only stationary sensor tests individually from an SSH terminal on the robot, after installing the hardware libraries. Keep drive motors disconnected until the motor fault and cutoff protections are resolved:

```bash
sudo python3 tests/ultrasonic_test.py
```

**Safety:** Use a stable stand with the wheels elevated for bench tests. Floor tests require a clear, level area, an accessible power switch, supervision and separation from stairs, people, pets and fragile items. The motion tests are open loop; automatic obstacle avoidance is not active. Ctrl+C normally invokes cleanup, but is not a hardware emergency stop. These scripts are reconstructed from the chat and have not been rerun from this repository on the physical robot.

## Development approach

Build and validate one subsystem at a time, understand the hardware/software interface, record measurements and failure modes, then integrate. This repository is a learning and engineering log, not a finished autonomous robot.
