# Hardware and test log

Checkpoint: 2026-12-17. Recorded from the user's actual reports and terminal excerpts; not an independent electrical certification.

## Hardware connections

| Component | Logical connection |
|---|---|
| Robot HAT V4 | Pi 40-pin header; original SunFounder battery |
| Steering servo | PWM P2 |
| Camera pan servo | PWM P0 |
| Camera tilt servo | PWM P1 |
| Rear motors | MOTOR1/MOTOR2, both confirmed forward |
| Ultrasonic | Digital D2 trigger / D3 echo, power and ground; working sensor readings verified |
| Grayscale | ADC A0/A1/A2, 3.3 V and ground; working three-channel readings verified |
| Camera | Pi CAM/DISP CSI connector |
| USB microphone | Pi USB port |
| MPU6050 | Planned I2C; not wired |

Match board labels and manufacturer documentation rather than inferring pin order from this table. The table is a logical record, not a pin-level wiring drawing.

## System baseline

Debian 13.7 Trixie, Python 3.13.5, Git 2.47.3, ARM64, 4 GB RAM, 2 GB swap, 49 GiB available root storage; 42.8 °C and throttled=0x0 on the standalone Pi. Wi-Fi ping: 4/4 packets returned, 0% packet loss. SSH started and verified from Windows. Package upgrades and restart completed by user. Software version readings were captured before upgrade. No battery-powered throttle reading captured.

Diagnostics used: `cat /etc/os-release`, `cat /proc/device-tree/model`, `python3 --version`, `git --version`, `df -h /`, `ping -c 4 google.com`, `systemctl is-active ssh`, `uname -m`, `free -h`, `vcgencmd measure_temp`, `vcgencmd get_throttled`, `dpkg --print-architecture`, `sudo apt update`, `apt list --upgradable`, `sudo apt upgrade`, `sudo dpkg --audit`.

## Servo and motor calibration

Saved values: steering -7.2°, pan -1.6°, tilt -4.0°, motor direction [1,1]. Calibration helper swept all three servos and returned to neutral; both rear wheels rotated forward. Basic forward/backward and independent steering tests succeeded. Negative steering turns left; positive turns right.

## Ultrasound

Stable ruler-checked object distances near 9 and 20 cm produced approx. 9–10 and 19–21 cm. Far patio surface (roughly 20–30 ft away) returned -2 frequently, consistent with missing echo. Exact negative return definition remains to be checked. Never use a negative result as evidence of a clear path.

## Grayscale

| Condition | Left | Middle | Right |
|---|---:|---:|---:|
| Stable house floor range | 1332–1338 | 1431–1436 | 1063–1068 |
| Representative open air | 20 | 20 | 18 |
| White surface toward right | 278 | 334 | 1457 |
| White surface toward left | 1481 | 1132 | 259 |

All channels responded. Exact black-paper and air sequences were not separately labeled; do not derive final thresholds from these mixed runs. Official grayscale calibration script actuates motors in line mode; do not run casually.

## Camera

`rpicam-hello --list-cameras` detected OV5647.
Sensor modes reported: 640x480 at 62.50 fps, 1296x972 at 46.34 fps, 1920x1080 at 32.81 fps, 2592x1944 at 15.63 fps. These are reported modes, not measured application throughput.
`rpicam-still -n -t 2000 -o ~/camera_test.jpg` completed twice; capture at full resolution. Image copied with SCP from Windows, opened and inspected. Normal orientation and reasonably clear image; slight color tint. No personal image included here.

## Movement

| Trial | Setting | Steering | Runtime | Observation |
|---|---:|---:|---:|---|
| 1 | 20 | 0° | 1 s | 27 cm |
| 2 | 20 | 0° | 1 s | 27 cm |
| 3 | 20 | 0° | 1 s | 27 cm |
| Right turn | 20 | +25° | 2.2 s | approx. 90° right |
| Left turn | 20 | -25° | 2.2 s | approx. 105° estimated visually |

Three straight-line trials were reported identical at ruler precision. The turns are provisional; photographic orientation complicated earlier estimates. Do not adopt a precise turn time or claim closed-loop control. MPU6050 will be added once soldered.

## Remaining validation

Battery runtime and charging; live video; line/cliff thresholds; IMU; wheel odometry (not present); collision-stop logic; speech recognition; localization, mapping and autonomous task completion.

