# Project Context - IRIS

> **Current checkpoint (December 22, 2026):** See [docs/IRIS_CURRENT_CHECKPOINT.md](docs/IRIS_CURRENT_CHECKPOINT.md). Later measured results and the simplified stock Robot HAT integration plan supersede earlier next-action notes. External relay experiments deferred; independent motor cutoff remains unverified.

**Last checkpoint: December 20, 2026 (Arizona time)**
**Current phase:** OV5647 intrinsic calibration and held-out validation complete; initial camera tuning and ORB/SIFT place-recognition experiments complete. MPU6500-compatible six-axis IMU communication, accelerometer calibration, automatic gyroscope startup calibration, coordinate mapping, relative orientation estimation, 65 Windows simulation tests, and stationary integrated Raspberry Pi software validation are complete. Initial sensor subsystems are validated for navigation development, not autonomous driving.
**Immediate next task:** Finish IMU documentation, confirm the Pi test-suite output if needed, and commit/push the targeted IMU files from Windows. Then benchmark the existing ultrasonic reader and non-moving safety decisions, followed by lightweight object-detection inference and latency on Raspberry Pi. The drive motors remain disconnected pending power-load stability, independent cutoff and supervised motor testing.
**Hard safety constraint:** No powered autonomous movement until the prior unexpected motor rotation/undervoltage issue and stopping safeguards have been resolved and tested. The safety controller must remain independent of vision, speech and LLM decisions.

## Current state at a glance (authoritative)

| Subsystem | Status at December 20 checkpoint |
|---|---|
| Mechanical assembly, servo offsets and I2C | Assembled; Robot HAT 0x14, IMU 0x68; drive motors disconnected |
| Camera intrinsics | Independently validated; calibration commit a94afce pushed |
| Camera angle/exposure/white balance | Initial characterization; fixed +10° navigation tilt and cloudy AWB provisional |
| Natural-language speech and dialogue | Windows demonstrations verified; Pi deployment and latency pending |
| Open-vocabulary detection | Quantized OWLv2 ONNX verified on Windows at roughly 2 s/image; Pi runtime not measured |
| Visual place recognition | Experimental ORB + undistortion candidate; 3/4 correct known rankings, shifted A query fails |
| Visual odometry / SLAM | Not validated; full SLAM and metric map not implemented |
| IMU | Calibrated; permanent driver and orientation filter passed stationary Pi monitor; local changes not yet confirmed committed |
| Ultrasonic sensing | Prior live stationary ranges/invalid-reading STOP verified; latency, coverage and fail-safe timing pending |
| Motor control / braking | Historical supervised/simulated tests only; motor-load stability and independent cutoff not verified |
| Navigation, semantic mapping and local replanning | Offline graph/planning prototypes and simulations; no physical autonomous execution |
| LLM | Research deferred; none installed on IRIS |

**How to use this document:** The latest state above and the December 20 sections below supersede older pending-task notes. Sections dated December 17–18 are preserved as an experiment history, not instructions to repeat completed work. Keep measured evidence separate from proposed targets, simulated behavior, and hardware capabilities. Do not claim a commit, hardware test, or deployment that has not been reported.

## 1. User goal and learning approach

Build an autonomous, goal-oriented indoor robot using Raspberry Pi 5 and SunFounder PiCar-X. The robot should understand spoken destinations such as "Go near the chair," "Go to the bedroom," "Go to the kitchen," "Go to the bathroom," or "Find the light stand and beep." It should locate itself, recognize landmarks, map the apartment without LiDAR, plan a path, safely navigate, verify arrival and give audible feedback. Low-level forward/left/right commands are development primitives, NOT the final user interface.

The objective is learning end-to-end hardware/software integration, embedded systems, computer vision, robotics and AI, with a portfolio-quality engineering record. The owner prefers one actionable step at a time: explain why, give exact commands or connections, wait for the physical result, and only then continue. Avoid redundant purchases and excessive manual calibration. Whisper Base English and quantized OWLv2 are the current speech and open-vocabulary vision candidates; both have demonstrated Windows inference. Pi-side model selection remains subject to measured latency, memory and power budgets. ROS 2, the SLAM engine and the LLM remain undecided.

## 2. Hardware and environment

- Raspberry Pi 5 Model B Rev 1.1, 4 GB RAM; 2 GB swap.
- Debian GNU/Linux 13.7 (Trixie), Python 3.13.5, Git 2.47.3, ARM64 packages and aarch64 kernel (pre-upgrade readings).
- Storage snapshot: 58 GiB root filesystem, 6.6 GiB used, 49 GiB available.
- Standalone idle CPU temperature 42.8 °C; throttling flags 0x0 on the wall adapter. Battery-powered SSH succeeded; December 18 undervoltage and subsequent post-charge test results are recorded in the latest hardware checkpoint below.
- Wi-Fi and SSH verified; user develops from Windows PowerShell. SSH username: pi; use the current local IP or hostname, never publish credentials or personal network details.
- System packages updated, audited and rebooted as reported by user; exact post-upgrade versions not rechecked.
- Motion camera-monitoring software was not found; unnecessary for this project.
- Robot assembled with Robot HAT V4, original SunFounder rechargeable battery, rear DC motors, steering/pan/tilt servos, OV5647 camera, ultrasonic sensor, three-channel grayscale module, onboard speaker and USB PnP microphone.
- The GY-521-labeled IMU is now soldered, mounted and communicating on the Pi. I2C address 0x68, WHO_AM_I register 0x75 returns 0x70 (MPU6500-compatible identity, not conclusive silicon provenance). Six-axis measurements and calibration validated; a separate documented continuity/voltage inspection was not supplied. Do not change wiring while powered.
- Additional Arduino Uno, Arduino starter kit and ESP32 available but not needed for the current robot.
- PiCar-X uses front-wheel steering and cannot rotate in place. No wheel encoders installed.

## 3. Software and working directory

On the Pi: ~/picar-x is the manufacturer's local clone. The installed robot_hat library was located at /usr/local/lib/python3.13/dist-packages/robot_hat/music.py. Official PiCar-X examples are in example/ (singular). Calibration helper, Picarx API and Music API successfully executed on this system. Exact upstream version/installation procedure not captured.

The project repository is https://github.com/ray021207/AutonomousNavigation_PiCarX. This is separate from the manufacturer's clone. Test scripts were manually created in ~/picar-x; repository copies are reconstructed from the conversation rather than retrieved directly from the device. Historical repository copies of early hardware scripts were reconstructed from conversation. Later camera and IMU scripts were transferred between Windows and the Pi by the user. The IMU software was tested in ~/iris_imu_validation, separate from the Pi Git working tree.

Windows development: project at `D:\PROJECTS\AutonomousNavigation_PiCarX`. Python 3.14.3 was used in earlier tests; a Python 3.13.15 venv was subsequently created. The December 20 terminal test interpreter was not explicitly rechecked. Pi Python is 3.13; keep reusable modules compatible. Use one Windows clone and venv, and stage changes explicitly. User staged, committed (`711b503`) and reported pushing the safety controller; five files verified remotely on main. Six additional movement, replay and hardware adapter files have now been verified on main.

Previously tested API calls:
- from picarx import Picarx; px = Picarx()
- px.forward(20), px.backward(20), px.stop()
- px.set_dir_servo_angle(0), -25 for left, +25 for right
- px.set_cam_pan_angle(angle), px.set_cam_tilt_angle(angle)
- px.ultrasonic.read() (centimeters), px.get_grayscale_data() (three channels)
- from picarx.music import Music; Music().sound_play(path, volume=100)

## 4. Earlier completed work and verified values (December 17–18 history)

### Mechanical/electrical assembly
Pi, active cooler and Robot HAT mounted on standoffs; motors, sensors, camera and battery connected; cables organized. Servo horns were detached, all three servos electrically zeroed one at a time via the Robot HAT V4 ZERO/P11 procedure, then linkages reattached and calibrated. Initial battery-powered boot had no smoke, grinding, unexpected movement or continuous buzzing. SSH succeeded.

### Calibration (saved by official calibration helper)
- Steering offset: -7.2 degrees
- Camera pan offset: -1.6 degrees
- Camera tilt offset: -4.0 degrees
- Motor directions: [1, 1], both forward
- Servo test swept steering, pan and tilt and returned to neutral.

### Sensors and audio
- Ultrasonic: readings approximately 9–10 cm and 19–21 cm validated against a ruler. Readings varied with object position. -2 occurred in open patio where a nearby echo was unavailable; treat all invalid/negative readings as unavailable, not clear. Exact error code semantics still to inspect.
- Grayscale: all three channels respond independently to light/dark surfaces and air. Stable floor readings L 1332–1338, M 1431–1436, R 1063–1068; representative open-air readings around 20. No final line/cliff reference saved. Do not rely on grayscale alone to protect against stairs.
- Camera: OV5647 detected (2592x1944 maximum), JPEG capture and transfer to Windows successful. Slight color tint, clear orientation. Live streaming and vision processing not implemented.
- Speaker: card 2 HifiBerry DAC detected. Raw speaker-test was silent; official Music class calls enable_speaker() and playback worked.
- USB microphone: card 3, device 0 at the time of testing; 16 kHz, 16-bit mono. Capture gain 100% (+23.81 dB), AGC on. Original five-second clip mean -36.8 dBFS, peak -20.2 dBFS. FFmpeg version 3 enhancement (see audio doc) sounded good to user. Speech recognition is not installed/tested yet.

### Motion
- Forward/stop/backward/stop bench test and steering -25/0/+25 bench test passed.
- Floor test speed setting 20, steering 0, one-second motor command: 27 cm in three trials. This is a time-based displacement estimate under current conditions, not encoder-measured or a general speed guarantee.
- Right turn: +25 degrees steering, speed 20, 2.2 s approximately 90 degrees right, based on user's observation.
- Left turn: -25 degrees, speed 20, 2.2 s estimated approximately 105 degrees by image comparison; precise heading not established. Earlier photo orientation and duration interpretations were ambiguous and corrected by user. No final left-turn duration adopted.
- Precise turns postponed until IMU integration; do not keep repeating manual timer calibration.

### Offline safety prototype (December 17, 2026)
- `src/safety/controller.py`: `evaluate_distance(distance)` rejects missing, nonnumeric, nonfinite and out-of-range values, then returns STOP (<=20 cm), SLOW (<=40 cm), or CLEAR. Provisional accepted range 2–350 cm.
- `evaluate_reading(distance, age_seconds)` rejects invalid, negative or >=0.5 s age before evaluating distance. The later ultrasonic adapter adds timestamp acquisition; it is not yet hardware-tested.
- `safe_forward_speed(requested_speed, distance, age_seconds)` returns 0 for invalid/nonpositive requests or unsafe readings. It caps forward motor settings at 20 (CLEAR) and 10 (SLOW); these are not physical velocity or proven-safe values. Negative requests are rejected.
- `simulation/test_safety.py` (12 cases), `simulation/test_reading_age.py` (10 cases), `simulation/test_safe_speed.py` (12 cases): all 34 passed on the user's Windows laptop as shown in their terminal.
- `simulation/obstacle_scenario.py`: scripted distances 100,70,45,35,24,18 cm yielded permitted settings 20,20,20,10,10,0. Loop ends on STOP. No hardware or actual physics involved.
- Motion must pass deterministic safety checks, be bounded and cancellable, and stop on exit or failure. No motion with a missing or stale measurement. Real sensor timing, hardware watchdog/failure handling, reverse/side sensing, stop distance and obstacle safety remain unverified.

### Offline movement and sensor integration prototype (December 17, 2026)
- `simulation/simulated_motor.py`: records forward/stop commands, without physical motor output.
- `src/movement/controller.py`: `MovementController` receives a motor interface, evaluates allowed speed and calls forward or stop. Six integration cases passed on Windows, bringing the total to 40 passing cases. A live cyclic controller with bounded motion and independent failure cutoff is not yet implemented.
- `simulation/replay_ultrasonic.py`: used real earlier sensor measurements, with synthetic 0.1 s reading age. Observed slow at 23.30 and 22.76 cm, clear again at farther ranges, stop at 15.82 cm, and cleanup stop. This validates decision behavior on recorded values, not live sensor timing, motor output or stopping distance.
- `src/hardware/ultrasonic.py`: reads the physical ultrasonic interface and captures a monotonic timestamp before the sensor call; exceptions produce an invalid reading.
- `src/hardware/monitor_ultrasonic.py`: stationary sensor monitoring with distance, age and safety decision output, motor stop and exit cleanup. Both hardware modules passed Windows syntax checks. Neither has been run on the Pi. Potential blocking I/O and actuator watchdog behavior need review before powered motion.

## 5. Earlier roadmap (historical, superseded by December 20 next-session plan)

1. Start offline speech-to-text and destination interpretation, using Windows while the robot is disconnected. Treat spoken destinations as goals, not direct motor commands. Verify software compatibility with Windows Python 3.14 and Pi Python 3.13 before choosing dependencies; no model selected yet.
2. Review hardware integration, then test the actual ultrasonic adapter and monitor stationary/bench-only. Build and verify bounded live movement, stop/cancel, cleanup, nonblocking or time-bounded sensing, and independent motor cutoff before supervised low-speed floor tests, keeping a physical cutoff accessible. The official obstacle-avoidance example reverses on low/negative readings: do NOT use it as our safety controller. Rear/side obstacles are not covered by the forward ultrasonic sensor.
3. Integrate the MPU6050 after reliable headers are soldered. Verify actual HAT I2C connector and module pin labels before wiring; power off and disconnect battery first. Planned logical connections 3V3 -> VCC, GND -> GND, SCL -> SCL, SDA -> SDA. Mount flat and fixed to insulated chassis, not the moving camera. Detect address (usually 0x68), read axes, calibrate gyro bias, estimate relative yaw and implement feedback-based turns. Its gyro yaw drifts; no absolute heading from MPU6050 alone.
4. Develop live camera streaming and perception. Integrate the tested audio pipeline and validate speech while motors run.
5. Establish room/landmark recognition and a camera-based navigation baseline. Evaluate visual odometry/SLAM, metric-scale estimation, environmental mapping and pose estimation. A single camera's sparse map is not automatically a navigable occupancy map; IMU alone cannot fix all drift or scale problems. Consider encoders or better depth sensing only if needed.
6. Design semantic destinations, route planning compatible with car-style steering, obstacle avoidance, arrival verification, and constrained AI goal interpretation. Keep motor safety deterministic and independent of AI.
7. Document each experiment, measurements, limitations, and demos in this repo.

## 6. Safety and open issues (still applicable unless explicitly resolved)

- No verified autonomous obstacle avoidance or navigation yet. Keep all physical motion supervised; never test near stairs, pets or fragile objects.
- Grayscale thresholds pending; sonar has limited field/range and can miss obstacles.
- Check battery level and power stability under load; verify official charging instructions for exact HAT/battery before charging or using alternative supplies.
- Shut down via sudo shutdown -h now and fully disconnect power before wiring. One earlier abrupt power-off happened; subsequent boot succeeded.
- No external power bank or USB-C mixed-power setup has been validated.
- Keep private recordings, apartment images/maps, model weights, network addresses and passwords out of the public repo. Camera intrinsics and sensor calibration metadata may be shared only intentionally; local_data/ and models/ remain private. User-reported Pi logs establish test outcomes; the assistant has not independently accessed the physical robot.
- Update this file after major milestones and preserve factual test evidence vs hypotheses.


## 7. Independent offline foundation — December 17, 2026

The user confirmed the final objective is open-vocabulary vision-based semantic
autonomous navigation (any observable household object or area, including
open-plan spaces). Do not hardcode room/object destination names. The parser's
limited grammar is a temporary baseline, not full natural-language understanding.
The user's local intent_parser.py version was reproduced on a separate branch;
their Windows clone was left untouched. A typed kitchen command passed on
the user's laptop. Additional tests ran here on Linux Python 3.12.16 only.

- Review branch: offline-autonomy-foundation, based on the existing main safety
  and movement milestone. Review before merging.
- Phase 1: src/voice/intent_parser.py extracts arbitrary text; speech.py validates
  PCM WAV, optionally records and invokes an installed local whisper.cpp binary.
  No speech model or microphone was tested here.
- Phase 2: src/perception/vision.py offers optional local CLIP similarity,
  OWLv2 bounding-box detection and BLIP captioning; src/hardware/capture_image.py
  wraps a stationary rpicam-still command. No real model or new camera inference.
- Phase 3: src/mapping/ implements a versioned JSON guide graph with arbitrary,
  possibly overlapping labels, relative image paths, confirmed directed edges,
  and image-query candidate ranking. Guided map is not a metric occupancy map;
  automatic region/room inference and map building are unfinished.
- Phase 4: src/localization/yaw.py estimates relative yaw from timestamps with
  gyro bias; hardware/mpu6050.py provides optional I2C read/configuration, tested
  only with a fake bus conversion; place_recognition.py offers optional ORB
  keyframe ranking (unverified on real images). No full SLAM or camera/IMU fusion.
- Phase 5: src/navigation/ plans shortest directed route, rejects invalid,
  unknown, ambiguous or unreachable goals, and rehearses a latched safety stop
  and explicit arrival confirmation. No live motor control or trajectory follower.
- Phase 6: simulation/demo_autonomy.py ran synthetic route progression with
  earlier real distance samples, synthetic ages/position feedback and simulated
  motor/beep. 38 new unittest methods passed and original 40 passed again.
  78 total; optional dependency/model compatibility, latency and physical
  performance are not proven.

The learning record is docs/LEARNING_WALKTHROUGH.md (Steps 5–16 with commands,
expected results and stop points) and docs/OFFLINE_AUTONOMY_ARCHITECTURE.md
(phases, data flow, limitations and validation). Keep manual verification
incremental. Before any hardware movement, review the cutoff/watchdog, bounded
sensory reads, steering/pose estimation, cliff and obstacle coverage, and
physical braking; no autonomous exploration or hardware-driving fallback.
Private recordings, apartment images/maps and weights must stay local and
not be published. No model weights installed or uploaded.

## 8. Windows integration and local obstacle replanning — December 17, 2026

- The user rejected the separate-worktree workflow; keep a single Windows clone and virtual environment. An untracked local voice module was stashed with `git stash push -u -m "Backup local voice module"`. Fast-forwarded main to the autonomy foundation (fd7f642); comparison showed only the added docstring and trailing newline. Stash retained as backup, not popped or deleted. Pushed the integrated main with local replan commit d0d3741, verified remotely.
- Step 5: "find my black bottle" parsed dynamically, beep false. "where is my white bottle?" returned None: current grammar supports three command forms only, not location questions. Future interpretation should distinguish a request for location from permission to move.
- Steps 7–8: All 38 new and 40 original test cases passed on Windows Python 3.14.3. Integrated simulation stopped at 15.82 cm, slowed at 23.30 cm and resumed only with synthetic clearance; synthetic viewpoint/arrival confirmation produced simulated beep. No hardware actuation.
- Step 8A: `src/navigation/local_grid.py` accepts arbitrary rectangular free/occupied/unknown grids. Square cell clearance treats unknown and out-of-bounds as nontraversable. `src/navigation/local_planner.py` uses A* with Manhattan heuristic and four-connected unit-cost motion. Returns None when no traversable grid path. It does not compute car-feasible trajectories or drive hardware.
- `simulation/test_local_grid.py`: seven baseline tests passed. A modified test grid initially caused the expected free-cell assertion to fail correctly; updated fixture expectation. `test_dynamic_grid.py`: 6,366 checks across 30 reproducible generated maps, independent distance-to-obstacle/boundary oracle. `test_local_planner.py`: 100 generated map comparisons against BFS, 34 reachable / 66 unreachable. `demo_local_replan.py`: user-selected 10x12 map, current path index 1 at (3,4), obstacle (3,1), clearance 1, destination (5,1); alternative path (3,4),(3,3),(4,3),(5,3),(5,2),(5,1). Starting on an obstacle and an overly large clearance correctly rejected routes. Coordinate input with missing space crashed in the simulation UI; add input validation later.
- Local replanning is an independent simulation subsystem, not yet connected to the autonomous session. Real local occupancy generation, metric scale/pose, obstacle sensing including sides and rear, robot dimensions, steering feasibility, trajectory execution, continuous safety/independent cutoff and dynamic obstacle handling remain pending. No automatic resume or physical detour is implemented.
- Step 9 next: verify speech with actual laptop microphone, preserving the existing Windows Python venv unless compatibility requires a separate one.

## 9. Live Windows speech recognition — December 17, 2026

- Single project venv recreated using uv managed Python 3.13.15 (Pi system Python was 3.13.5). No project dependencies existed before recreation; 38 autonomy tests passed again on Windows 3.13.15. Python 3.14 and 3.12 remain installed separately.
- sounddevice 0.5.6, cffi 2.1.1 and pycparser 3.12 installed successfully; default laptop Realtek microphone device 1, not the Pi's USB mic.
- Recorded five-second mono 16 kHz 16-bit PCM WAV, listened to recording and confirmed quality. Private file under local_data/ (gitignored).
- Downloaded official CPU Windows x64 whisper.cpp v1.8.3 ZIP to local_data/ and verified SHA-256 before extraction; CLI help ran successfully. Downloaded whisper Base English GGML weights (148 MB) into models/ (gitignored). User reported completing model download/check; exact hash output not pasted.
- Real transcript "Find my white bottle." matched the spoken request, yielding find/my white bottle/beep false. Added src/voice/listener.py: explicit Enter to record, temporary WAV automatically cleaned up, local transcription and structured goal only. Real command "Go to the lamp and beep." returned go to/lamp/beep true. No movement dispatched. Commit c131a39 verified on main.
- Keep only necessary AI models: one local speech model and evaluate one lightweight vision candidate first. Existing CLIP, OWLv2 and BLIP interfaces are alternatives, not required simultaneous installations. No vision model yet installed; no Pi speech benchmarking or always-listening/wake-word implementation. Current 3-form parser rejects questions such as "where is ..."; clarify location queries versus authorization to move before expanding grammar.
- Next: real visual inference on private laptop images, then guided mapping/localization experiments. All vision runtime, Pi resource/latency measurements, local map generation, SLAM, real detour and motor safety integration remain pending.

## 10. Vision research checkpoint — December 17, 2026

Research only, paused at user's request until tomorrow. See docs/VISION_RESEARCH.md for sources and experiment plan. The earlier full OWLv2 F32 checkpoint is 620 MB; recommend testing a single community INT8/quantized ONNX conversion (~163 MB) first on Windows Python 3.13, after checking provenance, graph inputs and compatible dependencies. ONNX Runtime Python 3.13 packages exist for Windows x64 and Linux ARM64; no actual runtime or Pi performance verified. Existing PyTorch OwlDetector adapter cannot run ONNX directly; add separate adapter after input inspection. YOLOE-26n is compact backup, but runtime text prompts require encoder and exported prompts may be fixed; do not lock arbitrary destination names. MobileCLIP is retrieval-only candidate, deferred. No model downloads or installation performed. Benchmark stationary memory/latency and recognition quality before choosing Pi deployment. Use human-reviewed open-plan semantic labels on guided graph initially; full automatic spatial/semantic mapping remains future work. Resume Step 10.2 with private room_test.jpg and minimal dependency installation.

## Technical checkpoint — December 18, 2026 (history)

### Project identity
IRIS - Open-Vocabulary Semantic Autonomous Navigation Robot.

### Development environment
- Windows Python 3.13.15.
- Raspberry Pi Python 3.13.5, ARM64, Debian 13.
- One GitHub repository and one working project folder.

### AI models
- Whisper.cpp with Base English model.
- Quantized OWLv2 ONNX model, approximately 163 MB.
- OWLv2 inference measured at approximately 2 seconds per image
  on the Windows development machine.
- Qwen3-0.6B Q4_K_M with llama.cpp shortlisted, not installed; deployment deferred.
- Raspberry Pi inference performance remains unverified.

### Voice architecture
Microphone -> Whisper -> Intent Parser -> Dialogue Manager
-> Text-to-Speech or Navigation Goal.

The dialogue manager supports clarification and retry handling.
The current intent parser supports conversational prefixes,
dynamic destinations and optional arrival beeps.

### Hardware safety
Raspberry Pi undervoltage was observed during hardware testing.
Reported EXT5V_V was approximately 4.646 V.
Reported throttling flags were 0x50000.
Unexpected motor behavior and SSH disconnection were observed.
The motors were disconnected and the original battery recharged. Post-charge idle and bounded CPU-load tests passed with motors disconnected; motor-load stability remains unverified.

Do not resume powered motor testing until power stability,
motor cutoff and supervised safety procedures are verified.

### Remaining limitations
- MPU6050 mounting and electrical verification are pending.
- Visual SLAM is not integrated.
- Metric apartment mapping is not implemented.
- Physical obstacle detours are not verified.
- Windows text-to-speech is verified; Linux support is pending.
- Multi-step requests require structured task interpretation.
- Unsupported compound commands must not dispatch movement.
- Open-vocabulary detections require arrival verification.
- Wake-word detection, voice activity detection and noise
  suppression remain future improvements.

### Deferred LLM research
Qwen3-0.6B Q4_K_M (~484 MB weights) is the first candidate; Qwen3.5-0.8B is an alternative. No LLM downloaded or benchmarked on IRIS. Revisit only after core navigation works and shared RAM, storage, CPU, latency and battery budgets are measured.

The LLM must not directly control motors. Its output must pass
through validated task, navigation and safety controllers.


## Hardware checkpoint and original next-session roadmap — December 18, 2026 (history)

- Real stationary ultrasonic monitoring applied the existing safety logic to live readings. Invalid -2 echoes caused STOP. One short elevated-wheel command succeeded; later tests showed unexpected continuous rotation and SSH disconnection. Motor cutoff is not verified.
- Before charge: EXT5V_V 4.64578 V, throttled=0x50000; kernel logged undervoltage.
- After recharge: EXT5V_V 5.23002 V, throttled=0x0, 25.7°C initially. Ten idle samples ranged 5.23538–5.23940 V, all flags 0x0. A bounded 20-second two-process CPU workload yielded ten readings 5.18982–5.22332 V, temperatures 29–34°C, flags 0x0 and no reported SSH loss. Motors were disconnected throughout. These readings do not establish motor-load stability or the cause of prior uncontrolled rotation.
- Software inspection: MovementController gates forward commands at each invocation; no continuous timeout or independent watchdog implemented. Picarx.forward uses opposite signs for mirrored motors; nonzero requested speed is mapped to int(abs(speed)/2)+50 before per-motor calibration. Picarx.stop sends zero PWM twice over the HAT interface. A Python stop attempt cannot guarantee electrical cutoff if the Pi or I2C path fails.
- MPU6050 headers soldered; electrical verification did not complete. ESP32 testing was blocked by an unavailable USB data-transfer cable, and Arduino/I2C voltage compatibility was unresolved. Sensor communication and stationary gyro bias remain unverified. Do not connect an unverified module to the Pi. Keep motors disconnected; shut down and remove power before wiring.

### Original next-session plan (historical; camera and IMU items have since been attempted/completed)
1. 0–10 min: check power-off state, solder joints, continuity equipment and exact HAT/IMU connector/voltage documentation.
2. 10–25 min: only if electrically verified, test I2C identity and communication. If blocked, switch to camera work.
3. 25–40 min: collect stationary gyro readings and bias if IMU works; otherwise prepare checkerboard calibration target and capture configuration.
4. 40–55 min: capture calibration views or a short timestamped visual sequence; keep pan/tilt fixed and drive motors disconnected. Store private captures under local_data/.
5. 55–60 min: record evidence, failures and next action. No motor activation, LLM downloads or full SLAM installation in this short session.

Longer-term: camera intrinsics at chosen capture resolution; visual feature matching and odometry; select/benchmark a monocular SLAM engine (ORB-SLAM3 is a candidate, not installed); metric scale and later time/extrinsic calibration for visual-inertial fusion; semantic map; safe car-compatible closed-loop navigation. Camera-only SLAM can proceed without an IMU but absolute metric scale is not available from monocular observations alone.

References: https://docs.sunfounder.com/projects/robot-hat-v4/en/latest/robot_hat_v4/hardware_introduction.html ; https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html ; https://www.raspberrypi.com/documentation/accessories/camera-software.html ; https://github.com/UZ-SLAMLab/ORB_SLAM3 .


## December 18 late checkpoint — Visual localization
OpenCV 4.13.0 confirmed on Windows. Existing ORB self-match: 1500 inliers; cross-view: 13 (44.83%); previously unseen study image: no candidate. Width normalization to 1024 improved tentative matches but not inliers (4 and 5). SIFT comparison produced 39/9 and 36/6 (good matches/inliers), with inlier fractions 23.08% and 16.67%. A single run timed ORB at 1.855 s and SIFT at 0.330 s; no repeatable benchmark or algorithm selection yet. Full table and reproduction context: docs/LEARNING_WALKTHROUGH.md. No source changes, threshold relaxation or new models. Phone capture geometry/processing and scene viewpoint are confounding factors, not a proven cause of failure. Resume with actual OV5647 data, fixed camera angle and capture mode, held-out positive and unrelated negative images. Printed checkerboard unavailable tonight; calibrate tomorrow if available. Keep motors disconnected and IMU work conditional on electrical verification.


## 11. December 20 — OV5647 camera calibration and independent validation

**Status: complete for initial visual odometry.** Original calibration and separate validation were performed with the actual robot camera. Captures and calibration JSON remain local; software and documentation were pushed.

- Resolution/capture geometry: 1296 × 972; 8 × 6 internal checkerboard pattern (48 corners per accepted image).
- 26 calibration images; 17 accepted, 9 rejected; 65.38% detection success; 816 accepted corner observations.
- Calibration RMS reprojection error: 0.5279 px. Per-image RMS range 0.3292–0.7483 px.
- Accepted image IDs: 01, 02, 03, 07, 08, 09, 11, 12, 13, 14, 16, 18, 19, 20, 22, 25, 26. Rejected: 04, 05, 06, 10, 15, 17, 21, 23, 24.

Intrinsic matrix (pixels):

```text
[[1110.64402,    0.0,       639.960070],
 [   0.0,    1113.33910,    502.337076],
 [   0.0,       0.0,         1.0]]
```

OpenCV distortion vector (k1, k2, p1, p2, k3):

```text
[0.11878893, -0.36741197, 0.00246171, -0.00230756, 0.22520254]
```

Independent validation: four new images, all 48 corners detected, no rejected images. Original calibration parameters unchanged.

| Validation file | RMS (px) |
|---|---:|
| validation_1.jpg | 0.7270 |
| validation_2.jpg | 0.5582 |
| validation_3.jpg | 0.6780 |
| validation_4.jpg | 0.4601 |
| Overall | 0.6147 |

Original/undistorted comparisons were visually inspected and accepted. The user set status `validated_for_initial_visual_odometry` in `local_data/calibration/camera_intrinsics.json`. Camera calibration is specific to the tested resolution, optical configuration and sensor crop; a change to resolution/crop must be handled consistently, not by blindly reusing the matrix.

Files:
- `src/localization/camera_calibration.py`
- `src/localization/validate_calibration.py`
- `docs/CAMERA_CALIBRATION.md`
- `local_data/calibration/camera_intrinsics.json` (local, not in the shown commit).

Initial commit 49cde9c encountered a non-fast-forward push. Fetched origin, inspected three upstream documentation commits (cb327f8, 9a7a519, cb4b708), rebased successfully, and pushed the rebased calibration commit **a94afce** to main. The user showed a clean synchronized worktree after push. A trailing blank-line check warning in CAMERA_CALIBRATION.md was noted before the commit, not reported as corrected.

## 12. December 20 — Camera viewing angle, exposure, white balance and feature benchmarks

### Camera geometry and image quality experiments

Initial floor-height images were dark/uneven, with repeated floor texture, reflections, furniture shadows, moving people and limited stable visual features. Table-height captures were not representative and were retaken at actual vehicle height. This is a data-quality concern, not proof of a single cause of localization failure.

Installed Picarx class reported software clamps:
- Pan: -90° to +90°.
- Tilt: -35° to +65°.
- Positive tilt commands from +30° to +55° in five-degree increments were exercised. Mechanical/ribbon-cable clearance at the full software limits is not independently verified.
- Initial operating proposal: pan 0°, tilt +10° for forward localization, +25° for object scanning; these are provisional commanded angles, not measured camera-to-body extrinsics. Hold pan/tilt fixed during odometry; moving the camera changes the camera-to-vehicle transform.

Exposure compensation experiment:

| EV setting | Mean brightness | Median | Contrast SD |
|---|---:|---:|---:|
| 0 | 82.96 | 58 | 56.74 |
| +0.5 | 82.55 | 58 | 55.76 |
| +1.0 | 82.48 | 57 | 55.72 |

All three images had 66.48 ms shutter and ISO 403; changing EV did not materially improve this test. In the separate lighting test, normal lighting gave mean 86.46 / median 48 / ISO 220, versus modified lighting mean 81.04 / median 39 / ISO 213; both at 49.99 ms shutter. Modified lighting was not an improvement in that capture. Shutter times can introduce motion blur; moving-image exposure still needs testing.

White balance results (selected white target patch):

| AWB preset | RGB mean | Channel imbalance | Near-clipping |
|---|---|---:|---:|
| Auto | 209.50, 233.30, 244.31 | 34.81 | 52.80% |
| Cloudy | 231.99, 231.69, 214.38 | 17.61 | 0.13% |
| Daylight | 211.56, 229.86, 235.08 | 23.52 | 27.37% |
| Indoor | 208.08, 232.79, 243.87 | 35.79 | 50.72% |

Cloudy was the best of the tested presets under this scene/lighting. It is a provisional setting, not a universal color calibration. Camera color quality is secondary to repeatable grayscale features and fast, sharp navigation captures. Do not change capture geometry/crop without checking intrinsics. The rpicam-still output-file permission issue was resolved; four AWB JPEGs were subsequently present and readable.

### Visual comparison experiment 1 (six images)

Two reference views, three known queries and one purported unknown query. ORB raw correctly ranked the three known queries but the unknown ranked reference B with 16 inliers, greater than some true matches. SIFT raw true-match inliers were 5, 6, 8; the unknown also had 8. Undistortion was mixed. SIFT undistorted misranked the B query. Unknown/reference scene overlap and capture viewpoint changes are confounders. No safe verification threshold established. Windows ORB pair timing was roughly tens of milliseconds vs SIFT roughly 190–208 ms in this benchmark; preprocessing/capture costs and Pi inference remain separate.

### Improved dataset (eight images)

Two reference images, four known queries (A near, A shift, B near, B shift), and two known-unrelated query images. Same comparison dataset for ORB raw, undistorted, and undistorted + CLAHE. Observed results:

| Configuration | Correct known rankings | Inliers at correct refs (A near, A shift, B near, B shift) | Unknown best inliers | Median preprocessing / matching on laptop |
|---|---:|---|---|---|
| ORB raw | 3/4 | 66, 2, 91, 34 | 5, 6 | 2.88 / 21.45 ms |
| ORB undistorted | 3/4 | 66, 4, 106, 29 | 5, 0 | 11.02 / 21.47 ms |
| ORB undistorted + CLAHE | 3/4 | 81, 4, 99, 22 | 5, 4 | 11.65 / 22.46 ms |

In every variant the A-shift query was incorrectly ranked as reference B (6, 6 and 11 inliers respectively). Unknown rankings are candidates only, not verified location identifications. ORB + undistortion is the provisional preference because of separation of the other known matches from unknown cases, not a finished place-recognition system. CLAHE helped A-near but degraded other known matches; evaluate with more data. Need additional viewpoints/negative cases, match geometry/spatial support and calibrated rejection logic. Never dispatch movement or declare location from the highest ranking alone.

The user ran `src/localization/feature_benchmark.py` on Windows; Git status subsequently showed that file untracked. Review and commit it separately. Do not delete it or assume it is present on the Pi. A manually moved straight-motion video (`local_data/odometry/straight_motion.mp4`, reported 1296×972, 15 fps, about 15 s) was begun/reported captured; file transfer and processing were not confirmed. Keep odometry sequences private; moving camera pose, rolling shutter, timestamp synchronization, metric scale, and SLAM remain open.

No motion commands were dispatched during feature comparisons.

## 13. December 20 — IMU physical characterization (completed initial scope)

### Electrical/communication and mounting

The user soldered and connected the GY-521-labeled module. I2C bus 1 scan returned Robot HAT at 0x14 and IMU at 0x68. WHO_AM_I register 0x75 returned 0x70 (identity, not bus address). Power management register 0x6B = 0x01; PWR_MGMT_2 = 0x00; accelerometer and gyro range registers = 0x00. These identify a working MPU6500-compatible six-axis sensor with nominal ±2g and ±250°/s ranges. Separate pre-power electrical checks were not documented in the conversation. Motors remained disconnected during these experiments.

Nominal conversion: 16,384 LSB/g and 131 LSB/(°/s); signed 16-bit high/low bytes; 14-byte bulk read at 0x3B for acceleration, temperature register words and gyro. Sensor sampling loop demonstrated 50 Hz average host sampling; actual internal sensor ODR and latency were not independently characterized.

Initial raw 10-sample measurements gave mean gravity 1.0493g and plausible six-axis output. Stationary 1,000-sample characterization over 20 s, after stabilization:

| Axis | Accelerometer mean (g) | Accelerometer SD (g) | Gyro mean (°/s) | Gyro SD (°/s) |
|---|---:|---:|---:|---:|
| X | 0.016491 | 0.002127 | 0.315130 | 0.127673 |
| Y | -0.007045 | 0.002232 | -1.413656 | 0.131807 |
| Z | 1.050685 | 0.003564 | 0.967924 | 0.125656 |

Mean gravity magnitude 1.050843g (about 5.08% high); accelerometer magnitude SD 0.003563g.

### First independent gyro bias validation

3,000 held-out stationary samples / 60 s, original offsets fixed.

| Axis | Raw drift (°) | Corrected drift (°) | Reduction |
|---|---:|---:|---:|
| X | 18.562676 | -0.338811 | 98.17% |
| Y | -85.029592 | -0.238552 | 99.72% |
| Z | 58.469737 | 0.413688 | 99.29% |

All axes met provisional residual-bias 0.05°/s and drift ±3°/60 s targets. Initial manual rotation experiments used a handheld/lifted robot; +90.145° left, -90.137° right (user adjusted the right turn after seeing the reading), later blind right -91.242°. The latter had appreciable cross-axis motion (X -8.229°) and Z peak 214.892°/s, near but below nominal range. These demonstrate heading sign and motivate repeatability testing, not independent laboratory angle accuracy. A temporary heredoc script failed with EOFError because input() read from the code stream; subsequent interactive experiments used /dev/tty.

### Power-cycle bias change and automatic startup calibration

After a shutdown and restart, identity and I2C addresses remained correct; 0x6B = 0x01, throttled=0x0, CPU 30.1°C. No motor-load test implied.

Reusing the original bias after restart gave:

| Axis | Previous bias (°/s) | New measured bias (°/s) | Corrected drift (°/60 s) |
|---|---:|---:|---:|
| X | 0.315130 | 0.236333 | -4.724850 |
| Y | -1.413656 | -1.390791 | 1.372930 |
| Z | 0.967924 | 1.028349 | 3.625301 |

X and Z failed the initial threshold; source of variation not isolated (temperature/startup/bias instability are possible). Adopt session-specific automatic stationary gyro bias estimation. The reference bias is historical evidence, NOT an offset to reload after a power cycle.

Automatic startup experiment: 30 s stabilization, 1,000 samples / 20 s, then 3,000 independent validation samples / 60 s with biases fixed.

| Axis | New startup bias (°/s) | Residual bias (°/s) | Corrected drift (°) |
|---|---:|---:|---:|
| X | 0.237641 | 0.001366 | 0.080986 |
| Y | -1.387145 | -0.002891 | -0.175717 |
| Z | 1.026206 | 0.000399 | 0.021973 |

All passed. Startup gyro noise SD 0.122796, 0.134103, 0.123428°/s. The later permanent driver uses 0.5°/s maximum gyro noise, 5°/s maximum stationary bias, 0.02g maximum acceleration noise and 0.02g gravity error as provisional rejection limits. These statistical checks do not guarantee true stationarity; the caller must immobilize the car with drive motors disabled.

### Blind repeatability tests

Four slow, manually established 90° turns with live angle feedback hidden until the trials ended. Current-session corrected Z results:

| Trial | Target (°) | Measured (°) | Absolute error (°) |
|---|---:|---:|---:|
| 1 left | 90 | 90.636 | 0.636 |
| 2 right | -90 | -90.602 | 0.602 |
| 3 left | 90 | 89.569 | 0.431 |
| 4 right | -90 | -90.108 | 0.108 |

Four of four passed provisional 5° acceptance. Mean absolute nominal error 0.444° (0.493%), max 0.636°; left mean 90.103°, SD 0.754°; right mean -90.355°, SD 0.349°. Peak Z rate 138.568°/s maximum across trials. Physical references were manual, not instrument-verified; do not claim 0.444° intrinsic sensor accuracy or motor-controlled turn accuracy.

### Six-position accelerometer calibration

Manually held orientations, 250 samples each at 50 Hz; six of six noise-screened positions accepted.

| Position | Raw X (g) | Raw Y (g) | Raw Z (g) | Raw magnitude (g) |
|---|---:|---:|---:|---:|
| Upright | -0.022596 | 0.019003 | 1.053567 | 1.053981 |
| Upside down | 0.016075 | -0.014852 | -0.964909 | 0.965157 |
| Nose up | -0.999428 | -0.075884 | 0.019051 | 1.002485 |
| Nose down | 0.992146 | 0.114346 | 0.029517 | 0.999150 |
| Left side up | -0.013462 | -1.005556 | 0.057309 | 1.007277 |
| Right side up | -0.126762 | 0.986181 | 0.081589 | 0.997636 |

Calculated diagonal corrections (no full cross-axis matrix fit):

| Sensor axis | Bias (g) | Scale |
|---|---:|---:|
| X | -0.003641 | 1.004230824 |
| Y | -0.0096875 | 1.004148640 |
| Z | 0.044329 | 0.990846559 |

Corrected sensor value = (nominal measured value - bias) × scale. Apply sensor-to-vehicle sign mapping afterward. The manual poses are approximate, as cross-axis readings show; static gravity calibration is not a precision fixture result.

Independent static validation with the calibration fixed:

| Pose | Raw magnitude (g) | Corrected magnitude (g) | Error |
|---|---:|---:|---:|
| Upright | 1.054720 | 1.001250 | 0.125% |
| Nose tilted up | 1.044651 | 0.998219 | 0.178% |
| Left side tilted up | 1.049804 | 0.998879 | 0.112% |

3/3 passed initial ±0.02g magnitude and 0.02g raw SD criteria. Mean absolute magnitude error 0.001384g / 0.138%. Mean error reduced from about 4.97% raw to 0.138% (about 97.2% relative reduction). This verifies stationary magnitude consistency for these orientations; not full dynamic acceleration accuracy.

### Vehicle coordinate convention

+X forward, +Y left, +Z upward (right-handed). Observed sensor-to-vehicle mapping approximately diag(-1,-1,+1); apply to both gyro and acceleration. Left yaw positive, right yaw negative. With right-handed Euler convention, nose-up corresponds to negative pitch. Sensor mounting may still have small residual tilt; avoid arbitrarily zeroing roll/pitch without a calibrated level reference.

## 14. December 20 — Permanent IMU driver and orientation estimation

### Files created/updated on the Windows clone

- `config/imu_calibration.json`: schema v1, expected 0x70 identity (112 decimal), address 0x68 (104 decimal), ranges/sensitivities, validated accelerometer bias/scale, sign mapping, historical validation evidence, and startup gyro settings. Reference gyro bias is not reused automatically.
- `src/hardware/mpu6050.py`: retains legacy MPU6050 and signed16 interface (raw selected axis) and adds SixAxisIMU and IMUSample. Configure and verify identity/ranges, bulk-read all six axes, timestamp around I2C acquisition, apply acceleration calibration and measured startup gyro bias once, transform vehicle axes, reject missing/incomplete reads and invalidate readiness when read fails. Calibrate under a physically stationary, motors-disabled condition. Readiness is sensor readiness only, not permission for motion.
- `src/localization/yaw.py`: original preserved relative-yaw estimator with trapezoidal integration, time-order/max-gap validation. When using already corrected vehicle-frame samples, use bias=0 and axis_sign=1 to avoid double correction.
- `src/localization/orientation.py`: timestamped complementary tilt filter, Euler body-rate conversion, relative unwrapped yaw, gravity correction when magnitude is sufficiently close to 1g, default time constant 0.5 s, max gap 0.25 s, tilt limit 70°, gravity tolerance 0.10g. Reject invalid/missing samples and excessive tilt. Gravity cannot correct absolute yaw or distinguish all linear acceleration from tilt. This is an initial ground-vehicle estimator; dynamic attitude accuracy is not established.
- `simulation/test_imu.py`: 15 mock-bus/clock tests, including compatibility, data decoding, calibration, correction, mapping, failure and avoiding double bias.
- `simulation/test_orientation.py`: 12 simulation tests of initial gravity orientation, pitch/roll conventions, positive/negative yaw, stationarity, dynamic magnitude rejection, timestamp faults, tilt limits and reset.

Windows results: valid JSON, py_compile of driver and orientation module succeeded, existing 38 autonomy tests passed, combined 53 passed, then combined **65/65** passed (38 original + 15 IMU + 12 orientation); final run 0.119 s, no failures. These are simulation tests, not 65 physical tests. Other earlier simulation suites are not included in that 65 count.

### Physical deployment/verification (isolated validation directory)

Laptop files transferred to `~/iris_imu_validation` on Pi, separate from the Git working tree: config, driver, yaw, orientation and dedicated test files were proposed for transfer. Physical monitor executed successfully; separate Pi 27-test output has not been provided, so do not claim it passed.

Command tested:

```bash
cd ~/iris_imu_validation
sudo python3 -m src.localization.orientation --bus 1 --duration 60
```

Startup printed 30 s stabilization and 1,000 calibration samples, then 60 seconds of roll/pitch/yaw output. Final reported values:
- Roll -1.011°, pitch +1.112°, relative yaw +0.673°.
- Gravity correction True throughout the printed samples.
- Orientation monitoring completed normally; "No movement dispatched"; no communication or timestamp exception shown.
- Roll/pitch held close to -1°/+1.1° over the run; small offsets could reflect mounting, floor tilt or calibration residuals.
- Relative yaw drift 0.673°/60 s meets the provisional 3°/min stationary target. It does not show absolute heading or dynamic accuracy.

**Initial IMU software is validated for initial navigation development.** The integrated orientation monitor result is a real hardware result, separate from isolated calibration scripts and simulation tests.

### Git and documentation checkpoint

As of the latest confirmed Windows status before the new tests, `src/hardware/mpu6050.py` was modified and `config/` plus `src/localization/feature_benchmark.py` untracked. The user subsequently created the test and orientation modules and ran all 65 tests. The later documentation content for `docs/IMU_CALIBRATION.md` was supplied and instructions to update README/PROJECT_CONTEXT and commit were given; file creation, staged state, commit and push have NOT been confirmed. Do not invent a commit hash. Feature benchmark remains a separate review/commit. Pi validation directory does not establish the ordinary Pi repo is updated. Review actual status before any commit or transfer.

## 15. Current next-session roadmap (December 20, supersedes earlier plans)

1. **Finish IMU checkpoint:** save this updated context; add/review IMU_CALIBRATION.md and update current README status (preserve historical logs). Confirm Pi dedicated 27-test output if needed. Stage only config, IMU driver, orientation module, 2 tests and relevant docs. Review diff/check; commit and push from the single Windows clone. Do not stage local_data, weights, private photos/maps, or unrelated feature_benchmark.py. If remote changed, fetch/inspect/rebase safely; no force push. Confirm Git status/hash and then sync the regular Pi project carefully without overwriting local changes.
2. **Ultrasonic stationary benchmark:** reuse existing src/hardware/ultrasonic.py, src/hardware/monitor_ultrasonic.py and deterministic src/safety/controller.py. Inspect whether any script instantiates a motor interface or commands stop before using it; motors must remain physically disconnected. Collect known-distance, angle/texture, no-echo and invalid-return cases; measure acquisition durations and age, timeouts, p50/p95/max and failure behavior. Negative/invalid/stale values are not clearance. Initial 10–20 Hz acquisition is a target only; do not assume achieved. Provisional 20/40 cm and 0.5 s thresholds belong to the earlier simulation and require physical timing/stopping-distance validation.
3. **Object detection benchmark:** inspect and reuse existing src/perception/owlv2_detect.py, owlv2_onnx.py, owlv2_matcher.py and vision.py. Existing quantized open-vocabulary ONNX candidate runs at ~2 s/image on Windows; don't assume Pi speed. Verify weights/dependencies are local, provenance/compatibility, then measure Pi capture/preprocessing/inference/postprocessing times, memory, CPU, thermal/power, detections and confidence against known/unknown object images with motors disabled. Evaluate lower resolution or another model only from measured evidence; maintain arbitrary-text semantic goals. Object recognition is not the emergency-stop path.
4. **Non-moving safety integration:** design time-bounded sensor polling, freshness checks, stop latch, failure/timeout handling, independent cutoff/watchdog and safe cancellation. Bench-test decision outputs against recorded/live sensor data without propulsion. No movement on stale, invalid or missing data. Prior 0x50000 power event and runaway observation not resolved by IMU or unloaded power checks.
5. **Motor power and cutoff verification:** only with power-off wiring checks, stable support, supervision and accessible physical cutoff. Investigate previous unexpected continuous motor rotation and power sag; verify independent failure cutoff, bounded commands and motor-load stability before wheels-on-floor testing. Stop distance must be physically measured as a function of speed/surface/latency; no claimed braking time or safety distance yet. Avoid stairs, pets, people and fragile objects; forward sonar alone cannot guarantee obstacle avoidance, particularly sides/rear or narrow/angled/absorptive objects.
6. **Closed-loop turning:** after safeguards, measure signed yaw while executing safe bounded low-speed curved turns. PiCar-X has car-style steering, not rotation-in-place drive. Use relative heading target, steering feasibility, bounded speed/time, independent stop and final heading verification; no repeated timer-only calibration. Evaluate dynamic bias, vibration, drift and turn repeatability under load.
7. **Visual localization/odometry:** review/commit the existing untracked feature benchmark separately; collect representative fixed-angle known and unrelated views, validate rejection logic, process timestamped straight-motion sequence, quantify inlier distribution, parallax, failure and drift. Monocular scale and map occupancy remain unresolved.
8. **Visual-inertial fusion and mapping:** establish camera-to-IMU extrinsics, time alignment, sensor delays and fixed geometry or measured servo pose; choose/benchmark SLAM/odometry approach, obtain metric scale via suitable constraints, build traversable local maps and semantic goal graph. Fuse relative IMU orientation with visual evidence; do not integrate raw acceleration twice and assume reliable position. Generate car-compatible trajectories, verify arrival, safe replanning and voice feedback.
9. **Voice/AI deployment:** integrate existing Windows-tested speech and dialogue on Pi, measure shared resource budgets. Defer additional LLM and full SLAM deployment decisions until core robotics performance is measured. Any model output must be validated as a structured task; no model may directly command motor actuation.

### Performance questions and design targets (not measured results)

- IMU host polling already demonstrated 50 Hz (nominal 20 ms between samples). This enables a responsive motion-control layer but does not make object detector inference faster by itself.
- Proposed initial ultrasonic update rate 10–20 Hz, lightweight camera detection 5–15 FPS, safety loop 10–20 ms: aspirational engineering targets, dependent on measured runtime and sensor limits. Existing Windows OWLv2 result ~2 seconds/image is slower than those targets.
- Measure total observation age, sensor acquisition, software processing, decision/command delivery, actuator response, and physical stopping distance separately. Never promise a braking latency or speed before measuring on IRIS.
- Use decoupled, freshness-aware sensing and safety rather than blocking emergency decisions on semantic recognition. A proximity stop need not classify an obstacle. IMU indicates own motion, not obstacle clearance or absolute position.
- Keep motor settings distinct from physical velocities. The 27 cm/1 s earlier displacement and timer turns were specific historical experiments, not a safe-speed specification.

### Working instructions for subsequent sessions

- Continue one actionable experiment at a time. Give exact terminal/location (PowerShell vs Pi SSH), expected outputs and stop conditions; wait for actual output before marking pass.
- Prefer existing code and tests. Add only needed dependencies and benchmark on the actual Pi, not a laptop estimate. Preserve the legacy interfaces and separate simulation results from physical tests.
- Track completed source files and commits explicitly. Use the latest `git status` before touching files; do not overwrite a user's untracked work. The IMU hardware milestone may be documented as validated without claiming the unreported Git push.
- Camera intrinsics, IMU calibration, test evidence and known failure modes are now reference inputs; no need to redo successful static experiments unnecessarily. Repeat startup gyro bias after each session; revisit other calibration only when mounting, capture geometry, temperature/dynamic performance or validation warrants it.
- Do not publish private captured images, maps, raw recordings, credentials, or network details.
- Long-term success is verified semantic goal navigation, not just detection, sensor calibration or a simulated path. No LiDAR purchase assumed; make hardware decisions from evidence.
