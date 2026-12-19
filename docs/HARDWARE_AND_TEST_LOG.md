# Hardware and test log

Initial checkpoint: 2026-12-17; updated 2026-12-18. Recorded from the user's actual reports and terminal excerpts; not an independent electrical certification.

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
| MPU6050 | Headers soldered; not electrically verified or integrated |

Match board labels and manufacturer documentation rather than inferring pin order from this table. The table is a logical record, not a pin-level wiring drawing.

## System baseline

Debian 13.7 Trixie, Python 3.13.5, Git 2.47.3, ARM64, 4 GB RAM, 2 GB swap, 49 GiB available root storage; 42.8 °C and throttled=0x0 on the standalone Pi. Wi-Fi ping: 4/4 packets returned, 0% packet loss. SSH started and verified from Windows. Package upgrades and restart completed by user. Software version readings were captured before upgrade. Battery-powered readings were captured on December 18; see below.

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



## December 18 — Live ultrasonic and power troubleshooting

Stationary live ultrasonic monitor correctly stopped for -2/invalid echoes and close distances, slowed at intermediate ranges and cleared at larger valid distances. Single readings are not sufficient for collision prevention. In elevated-wheel tests one bounded forward command succeeded, followed by intermittent unexpected continuous rotation and SSH disconnections. Both DC motors were disconnected. No further powered motor tests authorized pending independent cutoff and fault investigation.

| Test | EXT5V_V | Throttle flags | Temperature |
|---|---|---|---|
| Before recharge | 4.64578 V | 0x50000 | 24.1°C |
| Post-charge initial | 5.23002 V | 0x0 | 25.7°C |
| Ten idle readings | 5.23538–5.23940 V | all 0x0 | not recorded in that loop |
| Ten readings under bounded CPU load | 5.18982–5.22332 V | all 0x0 | 29–34°C |

Kernel logged undervoltage before charging. Load test ran two time-limited sha256sum /dev/zero processes for 20 seconds. No reported SSH disconnection during post-charge tests. These are sampled Pi supply readings, not oscilloscope/transient measurements or motor-load certification.

Vendor function inspection: forward uses opposite signs for mirrored motors; set_motor_speed maps nonzero requested magnitude to int(speed/2)+50 before calibration; stop writes zero PWM to both motors twice. MovementController performs a safety decision per call, not a continuous watchdog. HAT MCU handles PWM via I2C. Exact prior failure cause remains unknown. Do not reconnect drive motors for sensor or camera testing; establish independent cutoff and bounded motion before subsequent motor tests.

MPU6050 header soldering completed as reported; electrical testing was blocked by missing USB data-transfer cable for the ESP32 and unresolved Arduino I2C voltage compatibility. No verified I2C identity, raw readings or calibration. Next: continuity checks, exact pin/voltage verification with power disconnected and only then controlled IMU testing. If unavailable, proceed with camera calibration and visual feature experiments without motors or IMU.
