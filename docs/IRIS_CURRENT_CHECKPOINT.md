# IRIS integration — current checkpoint (December 22, 2026)

## Decision
Use the existing Raspberry Pi 5, Robot HAT V4 and PiCar-X library for normal
motor/steering commands. The ESP32/LED experiment is complete as a diagnostic
and is deferred; do not wire the bare relay, transistor or ULN2003 into IRIS.
No extra GPIO ports, controller or models are required for the next software
milestone. Independent automatic propulsion cutoff is **not verified**. Keep
the manual physical power switch accessible and the drive disabled during
software/recorded-data tests. Do not run powered floor exploration until that
failure mode and braking/steering safety are resolved.

## Evidence reported by the operator
- Pi 5 ARM64, 4 GiB RAM; latest pre-recording disk check 47 GiB free, ~3.5 GiB
  RAM available, no swap in concurrent benchmark. Earlier power/SSH runaway
  incident remains open; subsequent unloaded/elevated runs showed flags 0x0.
- Individual rear motor pulses and a dual forward pulse (~207 ms command
  sequence), with wheels elevated, observed brief motion and stop. Steering
  commands 0, -15, 0, +15, 0 degrees completed. These are bench observations,
  not a floor braking test or a verified independent cutoff.
- OV5647 1296x972 calibration: held-out RMS reprojection error 0.6147 px.
  MPU6500-compatible IMU calibrated, stationary and relative yaw tests recorded.
- Ultrasonic 10 Hz, IMU 50 Hz and YOLOE raw saved-frame inference simultaneously:
  600 sonar samples, 3000 IMU samples, 227 vision frames/60 s, 3.783 FPS,
  zero reported sensor deadline overruns. Sonar does not see all obstacles.
- Quantized OWLv2 mean inference 12.187 s at four threads. YOLOE-26n ONNX
  mean ~0.175 s at four threads, but weak/missing chair and box detections
  and false positives. Exported YOLOE has fixed text classes; not a general
  dynamic-query replacement. Semantic detection is not the collision-stop path.
- Offline USB mic + Whisper Base English and HAT speaker via PipeWire tested.
  Four-thread 5 s WAV transcription ~4.17 s; wake phrase recognized, F3 female
  speech audible, spoken bathroom command parsed; unknown starting location
  correctly rejected. No real mapped room or physical voice navigation.
- Synthetic frontier exploration: 14 tests passed; oracle demonstration
  ends NO_REACHABLE_FRONTIER after 53 decisions. Not physical exploration.
- Manual 30 s camera/IMU sequence: 150 frames at 5 Hz, 1500 IMU samples at
  50 Hz. Timing plausible, not validated. All 12 sampled two-view pairs
  rejected; adjacent optical flow tracked >=30 features in all 149 pairs,
  with notable blur during turning. Metric scale and pose still unverified.
- Two elevated bench recordings: each 250 frames in 25 s (~10.015/10.016 Hz)
  and 1250 IMU samples at 50 Hz; actual camera exposure 9967 us, max IMU
  gaps 22.853/20.091 ms, all frames bracketed. The recording code sends no
  motor commands; operator separately reported one brief left-motor pulse.
  No timestamped motor event or translation/metric pose was established.
- ESP32: USB heartbeat test 15/15 accepted, timeout 251 ms, late heartbeat
  rejected; GPIO25 LED observed OFF -> ON -> OFF. The relay was not wired
  or energized. This validates an indicator, not propulsion cutoff.

## Next software milestone
1. Sync main and run the current standard-library simulation suite. Do not
   overwrite unpublished local files; inspect status first. In particular,
   a previously reported motion_guard test is not present on the inspected
   upstream path, so do not assume that implementation is deployed remotely.
2. Integrate a hardware-free movement command/lease guard using the existing
   safety controller, movement interface and simulated motor. Test forward,
   left/right steering requests, cancellation, expiration, stale/invalid sonar,
   localization loss and no automatic restart after a fault. The shadow runner
   must not import or initialize PiCar-X. Keep the voice runtime route-preview
   only until motion commissioning.
3. Review latest recorded data with tracking/geometry audit and develop a
   timestamped, fixed-camera visual-inertial pose pipeline with uncertainty,
   calibrated extrinsics and metric-scale verification. Do not use object
   detection boxes or unscaled optical flow as an occupancy map.
4. Connect candidate car-compatible paths to the shadow movement guard; verify
   obstacle/lost-pose rejection. Only supervised, bounded elevated tests using
   the already verified manual cutoff and explicit operator confirmation
   are considered separately. Do not add an improvised motor-power relay.
5. Investigate whether the stock HAT offers a documented and verified independent
   propulsion timeout; if not, resolve with suitable rated hardware before floor
   motion. Measure wheelbase, turn radius, speed and stopping distance in a
   controlled area after safety gates pass. Then map locally, verify room
   locations, plan, navigate and confirm arrival. No claim of completed SLAM,
   safe autonomous motion or arrival yet.

## Next commands (Pi SSH, software-only)
From the project directory, with drive disabled:
```bash
git status --short
git pull --ff-only origin main
python3 -m unittest discover -s simulation -p 'test_*.py'
git log -1 --oneline
```
Inspect local changes before pull. Stop if Git reports a conflict. These tests
are software checks, not validation of real motor stopping distance.
