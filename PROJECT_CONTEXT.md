# Project context — AutonomousNavigation_PiCarX

**Last checkpoint: December 17, 2026 (Arizona time)**  
**Current phase:** Movement and control; basic hardware and movement tests completed.  
**Immediate next task:** Implement and validate stationary obstacle-safety logic, then test bounded low-speed stopping.

## 1. User goal and learning approach

Build an autonomous, goal-oriented indoor robot using Raspberry Pi 5 and SunFounder PiCar-X. The robot should understand spoken destinations such as "Go near the chair," "Go to the bedroom," "Go to the kitchen," "Go to the bathroom," or "Find the light stand and beep." It should locate itself, recognize landmarks, map the apartment without LiDAR, plan a path, safely navigate, verify arrival and give audible feedback. Low-level forward/left/right commands are development primitives, NOT the final user interface.

The objective is learning end-to-end hardware/software integration, embedded systems, computer vision, robotics and AI, with a portfolio-quality engineering record. The owner prefers one actionable step at a time: explain why, give exact commands or connections, wait for the physical result, and only then continue. Avoid redundant purchases and excessive manual calibration. No ROS 2 framework, SLAM engine or speech/LLM model has been selected yet.

## 2. Hardware and environment

- Raspberry Pi 5 Model B Rev 1.1, 4 GB RAM; 2 GB swap.
- Debian GNU/Linux 13.7 (Trixie), Python 3.13.5, Git 2.47.3, ARM64 packages and aarch64 kernel (pre-upgrade readings).
- Storage snapshot: 58 GiB root filesystem, 6.6 GiB used, 49 GiB available.
- Standalone idle CPU temperature 42.8 °C; throttling flags 0x0 on the wall adapter. Battery-powered SSH and operation succeeded; no separate battery throttling output recorded.
- Wi-Fi and SSH verified; user develops from Windows PowerShell. SSH username: pi; use the current local IP or hostname, never publish credentials or personal network details.
- System packages updated, audited and rebooted as reported by user; exact post-upgrade versions not rechecked.
- Motion camera-monitoring software was not found; unnecessary for this project.
- Robot assembled with Robot HAT V4, original SunFounder rechargeable battery, rear DC motors, steering/pan/tilt servos, OV5647 camera, ultrasonic sensor, three-channel grayscale module, onboard speaker and USB PnP microphone.
- MPU6050/GY-521 received but ordinary headers are unsoldered. No soldering iron available; integration deferred.
- Additional Arduino Uno, Arduino starter kit and ESP32 available but not needed for the current robot.
- PiCar-X uses front-wheel steering and cannot rotate in place. No wheel encoders installed.

## 3. Software and working directory

On the Pi: ~/picar-x is the manufacturer's local clone. The installed robot_hat library was located at /usr/local/lib/python3.13/dist-packages/robot_hat/music.py. Official PiCar-X examples are in example/ (singular). Calibration helper, Picarx API and Music API successfully executed on this system. Exact upstream version/installation procedure not captured.

The project repository is https://github.com/ray021207/AutonomousNavigation_PiCarX. This is separate from the manufacturer's clone. Test scripts were manually created in ~/picar-x; repository copies are reconstructed from the conversation rather than retrieved directly from the device. The Pi's filesystem has not been changed by the documentation update.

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

## 5. Next work (one step at a time)

1. Obstacle safety controller: inspect official example/4.avoiding_obstacles.py already seen in chat; it uses px.ultrasonic.read(), drives at setting 50, and treats low/negative readings as a reverse command. Do NOT run that example for initial safety tests. Design a stationary sensor-only classifier that treats invalid, implausible or stale readings as STOP; test by placing/removing objects. Then add bounded forward commands at low speed only when clear, stop automatically on unsafe readings and on exit. Keep physical cutoff accessible. Rear/side obstacles are not covered by the forward ultrasonic sensor.
2. Integrate the MPU6050 after reliable headers are soldered. Verify actual HAT I2C connector and module pin labels before wiring; power off and disconnect battery first. Planned logical connections 3V3 -> VCC, GND -> GND, SCL -> SCL, SDA -> SDA. Mount flat and fixed to insulated chassis, not the moving camera. Detect address (usually 0x68), read axes, calibrate gyro bias, estimate relative yaw and implement feedback-based turns. Its gyro yaw drifts; no absolute heading from MPU6050 alone.
3. Develop reusable motion/safety modules, then live camera streaming, perception and speech-to-text. Integrate the tested audio pipeline and validate speech while motors run.
4. Establish room/landmark recognition and a camera-based navigation baseline. Evaluate visual odometry/SLAM, metric-scale estimation, environmental mapping and pose estimation. A single camera's sparse map is not automatically a navigable occupancy map; IMU alone cannot fix all drift or scale problems. Consider encoders or better depth sensing only if needed.
5. Design semantic destinations, route planning compatible with car-style steering, obstacle avoidance, arrival verification, and constrained AI goal interpretation. Keep motor safety deterministic and independent of AI.
6. Document each experiment, measurements, limitations, and demos in this repo.

## 6. Safety and open issues

- No verified autonomous obstacle avoidance or navigation yet. Keep all physical motion supervised; never test near stairs, pets or fragile objects.
- Grayscale thresholds pending; sonar has limited field/range and can miss obstacles.
- Check battery level and power stability under load; verify official charging instructions for exact HAT/battery before charging or using alternative supplies.
- Shut down via sudo shutdown -h now and fully disconnect power before wiring. One earlier abrupt power-off happened; subsequent boot succeeded.
- No external power bank or USB-C mixed-power setup has been validated.
- No current project files retrieved directly from the Raspberry Pi; no recordings, apartment photos, network addresses or passwords should be committed to the public repo.
- Update this file after major milestones and preserve factual test evidence vs hypotheses.

