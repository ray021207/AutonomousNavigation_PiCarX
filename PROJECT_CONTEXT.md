# Project Context - IRIS

**Last checkpoint: December 18, 2026 (Arizona time)**
**Current phase:** Windows vision and two-way dialogue verified; post-charge idle and two-core CPU load tests passed on the Pi. Motors disconnected; MPU6050 electrical verification blocked. Real-image visual place-recognition diagnostics performed on Windows; held-out query failed the current ORB matcher. Physical localization and integration pending.
**Immediate next task:** Verify soldered MPU6050 electrical safety and I2C if equipment permits; otherwise begin camera calibration and fixed-angle visual localization capture with the robot's OV5647 camera; repeat tonight's ORB/SIFT experiment on held-out and unrelated observations. LLM installation deferred until core robotics and resource profiling are complete.

## 1. User goal and learning approach

Build an autonomous, goal-oriented indoor robot using Raspberry Pi 5 and SunFounder PiCar-X. The robot should understand spoken destinations such as "Go near the chair," "Go to the bedroom," "Go to the kitchen," "Go to the bathroom," or "Find the light stand and beep." It should locate itself, recognize landmarks, map the apartment without LiDAR, plan a path, safely navigate, verify arrival and give audible feedback. Low-level forward/left/right commands are development primitives, NOT the final user interface.

The objective is learning end-to-end hardware/software integration, embedded systems, computer vision, robotics and AI, with a portfolio-quality engineering record. The owner prefers one actionable step at a time: explain why, give exact commands or connections, wait for the physical result, and only then continue. Avoid redundant purchases and excessive manual calibration. Whisper Base English and quantized OWLv2 have been selected for speech recognition and object detection respectively. ROS 2, the SLAM engine and the LLM remain undecided.

## 2. Hardware and environment

- Raspberry Pi 5 Model B Rev 1.1, 4 GB RAM; 2 GB swap.
- Debian GNU/Linux 13.7 (Trixie), Python 3.13.5, Git 2.47.3, ARM64 packages and aarch64 kernel (pre-upgrade readings).
- Storage snapshot: 58 GiB root filesystem, 6.6 GiB used, 49 GiB available.
- Standalone idle CPU temperature 42.8 °C; throttling flags 0x0 on the wall adapter. Battery-powered SSH succeeded; December 18 undervoltage and subsequent post-charge test results are recorded in the latest hardware checkpoint below.
- Wi-Fi and SSH verified; user develops from Windows PowerShell. SSH username: pi; use the current local IP or hostname, never publish credentials or personal network details.
- System packages updated, audited and rebooted as reported by user; exact post-upgrade versions not rechecked.
- Motion camera-monitoring software was not found; unnecessary for this project.
- Robot assembled with Robot HAT V4, original SunFounder rechargeable battery, rear DC motors, steering/pan/tilt servos, OV5647 camera, ultrasonic sensor, three-channel grayscale module, onboard speaker and USB PnP microphone.
- MPU6050/GY-521 headers soldered as reported. Reliable continuity/short checks, electrical compatibility and I2C communication remain unverified; do not power or connect the module until these checks pass.
- Additional Arduino Uno, Arduino starter kit and ESP32 available but not needed for the current robot.
- PiCar-X uses front-wheel steering and cannot rotate in place. No wheel encoders installed.

## 3. Software and working directory

On the Pi: ~/picar-x is the manufacturer's local clone. The installed robot_hat library was located at /usr/local/lib/python3.13/dist-packages/robot_hat/music.py. Official PiCar-X examples are in example/ (singular). Calibration helper, Picarx API and Music API successfully executed on this system. Exact upstream version/installation procedure not captured.

The project repository is https://github.com/ray021207/AutonomousNavigation_PiCarX. This is separate from the manufacturer's clone. Test scripts were manually created in ~/picar-x; repository copies are reconstructed from the conversation rather than retrieved directly from the device. The Pi's filesystem has not been changed by the documentation update.

Windows development: cloned the project at `D:\\PROJECTS\\AutonomousNavigation_PiCarX`, Python 3.14.3, `.venv` created and activated successfully. Pi Python is 3.13; keep reusable modules compatible. The Pi is not connected during offline development. User staged, committed (`711b503`) and reported pushing the safety controller; five files verified remotely on main. Six additional movement, replay and hardware adapter files have now been verified on main.

Previously tested API calls:
- from picarx import Picarx; px = Picarx()
- px.forward(20), px.backward(20), px.stop()
- px.set_dir_servo_angle(0), -25 for left, +25 for right
- px.set_cam_pan_angle(angle), px.set_cam_tilt_angle(angle)
- px.ultrasonic.read() (centimeters), px.get_grayscale_data() (three channels)
- from picarx.music import Music; Music().sound_play(path, volume=100)

## 4. Completed work and verified values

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

## 5. Earlier roadmap (see updated Step 5–16 walkthrough in Section 7)

1. Start offline speech-to-text and destination interpretation, using Windows while the robot is disconnected. Treat spoken destinations as goals, not direct motor commands. Verify software compatibility with Windows Python 3.14 and Pi Python 3.13 before choosing dependencies; no model selected yet.
2. Review hardware integration, then test the actual ultrasonic adapter and monitor stationary/bench-only. Build and verify bounded live movement, stop/cancel, cleanup, nonblocking or time-bounded sensing, and independent motor cutoff before supervised low-speed floor tests, keeping a physical cutoff accessible. The official obstacle-avoidance example reverses on low/negative readings: do NOT use it as our safety controller. Rear/side obstacles are not covered by the forward ultrasonic sensor.
3. Integrate the MPU6050 after reliable headers are soldered. Verify actual HAT I2C connector and module pin labels before wiring; power off and disconnect battery first. Planned logical connections 3V3 -> VCC, GND -> GND, SCL -> SCL, SDA -> SDA. Mount flat and fixed to insulated chassis, not the moving camera. Detect address (usually 0x68), read axes, calibrate gyro bias, estimate relative yaw and implement feedback-based turns. Its gyro yaw drifts; no absolute heading from MPU6050 alone.
4. Develop live camera streaming and perception. Integrate the tested audio pipeline and validate speech while motors run.
5. Establish room/landmark recognition and a camera-based navigation baseline. Evaluate visual odometry/SLAM, metric-scale estimation, environmental mapping and pose estimation. A single camera's sparse map is not automatically a navigable occupancy map; IMU alone cannot fix all drift or scale problems. Consider encoders or better depth sensing only if needed.
6. Design semantic destinations, route planning compatible with car-style steering, obstacle avoidance, arrival verification, and constrained AI goal interpretation. Keep motor safety deterministic and independent of AI.
7. Document each experiment, measurements, limitations, and demos in this repo.

## 6. Safety and open issues

- No verified autonomous obstacle avoidance or navigation yet. Keep all physical motion supervised; never test near stairs, pets or fragile objects.
- Grayscale thresholds pending; sonar has limited field/range and can miss obstacles.
- Check battery level and power stability under load; verify official charging instructions for exact HAT/battery before charging or using alternative supplies.
- Shut down via sudo shutdown -h now and fully disconnect power before wiring. One earlier abrupt power-off happened; subsequent boot succeeded.
- No external power bank or USB-C mixed-power setup has been validated.
- No current project files retrieved directly from the Raspberry Pi; no recordings, apartment photos, network addresses or passwords should be committed to the public repo.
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

## Latest technical checkpoint - December 18, 2026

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


## Latest hardware checkpoint and next-session roadmap — December 18, 2026

- Real stationary ultrasonic monitoring applied the existing safety logic to live readings. Invalid -2 echoes caused STOP. One short elevated-wheel command succeeded; later tests showed unexpected continuous rotation and SSH disconnection. Motor cutoff is not verified.
- Before charge: EXT5V_V 4.64578 V, throttled=0x50000; kernel logged undervoltage.
- After recharge: EXT5V_V 5.23002 V, throttled=0x0, 25.7°C initially. Ten idle samples ranged 5.23538–5.23940 V, all flags 0x0. A bounded 20-second two-process CPU workload yielded ten readings 5.18982–5.22332 V, temperatures 29–34°C, flags 0x0 and no reported SSH loss. Motors were disconnected throughout. These readings do not establish motor-load stability or the cause of prior uncontrolled rotation.
- Software inspection: MovementController gates forward commands at each invocation; no continuous timeout or independent watchdog implemented. Picarx.forward uses opposite signs for mirrored motors; nonzero requested speed is mapped to int(abs(speed)/2)+50 before per-motor calibration. Picarx.stop sends zero PWM twice over the HAT interface. A Python stop attempt cannot guarantee electrical cutoff if the Pi or I2C path fails.
- MPU6050 headers soldered; electrical verification did not complete. ESP32 testing was blocked by an unavailable USB data-transfer cable, and Arduino/I2C voltage compatibility was unresolved. Sensor communication and stationary gyro bias remain unverified. Do not connect an unverified module to the Pi. Keep motors disconnected; shut down and remove power before wiring.

### Next session: approximately 60 minutes
1. 0–10 min: check power-off state, solder joints, continuity equipment and exact HAT/IMU connector/voltage documentation.
2. 10–25 min: only if electrically verified, test I2C identity and communication. If blocked, switch to camera work.
3. 25–40 min: collect stationary gyro readings and bias if IMU works; otherwise prepare checkerboard calibration target and capture configuration.
4. 40–55 min: capture calibration views or a short timestamped visual sequence; keep pan/tilt fixed and drive motors disconnected. Store private captures under local_data/.
5. 55–60 min: record evidence, failures and next action. No motor activation, LLM downloads or full SLAM installation in this short session.

Longer-term: camera intrinsics at chosen capture resolution; visual feature matching and odometry; select/benchmark a monocular SLAM engine (ORB-SLAM3 is a candidate, not installed); metric scale and later time/extrinsic calibration for visual-inertial fusion; semantic map; safe car-compatible closed-loop navigation. Camera-only SLAM can proceed without an IMU but absolute metric scale is not available from monocular observations alone.

References: https://docs.sunfounder.com/projects/robot-hat-v4/en/latest/robot_hat_v4/hardware_introduction.html ; https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html ; https://www.raspberrypi.com/documentation/accessories/camera-software.html ; https://github.com/UZ-SLAMLab/ORB_SLAM3 .


## December 18 late checkpoint — Visual localization
OpenCV 4.13.0 confirmed on Windows. Existing ORB self-match: 1500 inliers; cross-view: 13 (44.83%); previously unseen study image: no candidate. Width normalization to 1024 improved tentative matches but not inliers (4 and 5). SIFT comparison produced 39/9 and 36/6 (good matches/inliers), with inlier fractions 23.08% and 16.67%. A single run timed ORB at 1.855 s and SIFT at 0.330 s; no repeatable benchmark or algorithm selection yet. Full table and reproduction context: docs/LEARNING_WALKTHROUGH.md. No source changes, threshold relaxation or new models. Phone capture geometry/processing and scene viewpoint are confounding factors, not a proven cause of failure. Resume with actual OV5647 data, fixed camera angle and capture mode, held-out positive and unrelated negative images. Printed checkerboard unavailable tonight; calibrate tomorrow if available. Keep motors disconnected and IMU work conditional on electrical verification.
