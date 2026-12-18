# Autonomous Indoor Navigation — PiCar-X

A hands-on robotics and edge-AI project using a Raspberry Pi 5 and SunFounder PiCar-X to develop a goal-oriented indoor robot.

## Goal

Say **"Go near the chair," "Go to the bedroom," "Go to the kitchen,"** or **"Find the light stand and beep."** The robot should understand the destination, localize itself, plan a feasible route, avoid obstacles, and confirm arrival without requiring manual steering instructions.

The project explores camera-based mapping and localization **without LiDAR**. These are development goals, not yet implemented capabilities.

## Current status — December 17, 2026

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
- [ ] Reusable movement controller with simulated actuator — **next step**
- [ ] Live sensor timing, motor integration and physical safety-stop validation
- [ ] MPU6050 IMU integration (module received; headers need soldering)
- [ ] Closed-loop turning and navigation
- [ ] Real-time vision, speech recognition, semantic mapping and goal-directed navigation

## Hardware

| Component | Role |
|---|---|
| Raspberry Pi 5 (4 GB) | Onboard processing |
| SunFounder PiCar-X / Robot HAT V4 | Front-wheel steering, rear-wheel drive, sensor interfaces and audio |
| OV5647 camera | Visual perception |
| Ultrasonic sensor | Forward range sensing |
| Three-channel grayscale sensor | Surface reflectivity |
| USB microphone and HAT speaker | Voice input and feedback |
| GY-521 MPU6050 | Planned inertial sensing (not connected) |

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

## Repository guide

- [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) — durable handoff context, preferences, architecture and next action.
- [docs/HARDWARE_AND_TEST_LOG.md](docs/HARDWARE_AND_TEST_LOG.md) — assembly, wiring, calibration and test evidence.
- [docs/AUDIO_PIPELINE.md](docs/AUDIO_PIPELINE.md) — commands and audio settings.
- [tests/](tests/) — small Python hardware tests reconstructed from the working session.
- [src/safety/controller.py](src/safety/controller.py) — provisional distance/freshness checks and forward speed gating.
- [simulation/](simulation/) — hardware-free unit cases and scripted obstacle approach.

## Offline development and tests

Developed from a Windows PowerShell virtual environment with Python 3.14.3; keep code compatible with the Pi's Python 3.13. No third-party packages are needed for this prototype. From the repository root:

```bash
python -m simulation.test_safety
python -m simulation.test_reading_age
python -m simulation.test_safe_speed
python -m simulation.obstacle_scenario
```

Reported local results: 12 distance + 10 freshness + 12 speed cases passed; the scripted approach produced motor settings 20, 20, 20, 10, 10, 0 at distances 100, 70, 45, 35, 24, 18 cm. The controller computes permitted speed only, with no physical motor output. These are not braking tests. The 20/40 cm thresholds, 2–350 cm accepted range, 0.5 s reading age cutoff and speed settings 20/10 are provisional. Real timestamps and reliable actuator stopping remain to be integrated.

## Running the hardware tests

The original SunFounder libraries were installed on the Pi during the session. See the official [PiCar-X documentation](https://docs.sunfounder.com/projects/picar-x-v20/en/latest/) and [source repository](https://github.com/sunfounder/picar-x) for the installation process appropriate to the board and OS. The precise installation commands and upstream commit hashes have not yet been recorded.

Run a test individually from an SSH terminal on the robot, after installing the hardware libraries:

```bash
sudo python3 tests/ultrasonic_test.py
```

**Safety:** Use a stable stand with the wheels elevated for bench tests. Floor tests require a clear, level area, an accessible power switch, supervision and separation from stairs, people, pets and fragile items. The motion tests are open loop; automatic obstacle avoidance is not active. Ctrl+C normally invokes cleanup, but is not a hardware emergency stop. These scripts are reconstructed from the chat and have not been rerun from this repository on the physical robot.

## Development approach

Build and validate one subsystem at a time, understand the hardware/software interface, record measurements and failure modes, then integrate. This repository is a learning and engineering log, not a finished autonomous robot.

