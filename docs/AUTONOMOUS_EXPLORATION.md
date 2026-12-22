# Autonomous exploration — development checkpoint (2026-12-22)

Goal: let IRIS explore an apartment under supervision, build a reusable map,
then navigate to verified room or object goals. This checkpoint is software
rehearsal only. No live motion or SLAM is enabled.

## Run on Windows or Pi, from the repository root

```sh
python3 -m unittest simulation.test_exploration -v
python3 -m simulation.demo_exploration
```

On Windows substitute `python` for `python3`. The demo uses a known synthetic
world and perfect local observations; it is NOT a sensor, visual SLAM, or
real-world trajectory benchmark. The controller selects the closest reachable
frontier stand-off, excludes an exhausted observation until the grid changes,
and stops for invalid start, unavailable pose, repeated observation revision,
no reachable frontier, cancellation or a decision budget. It never traverses
unknown/occupied cells, including the configured square clearance footprint.
Remaining unknown cells may be inaccessible. Grid paths are cardinal and
must not be passed directly to car-like steering.

Voice preview: say "Hello Iris, explore the apartment" or "Hello Iris" then
"Explore and map the apartment." The assistant acknowledges but does not
start a live mapping process. Stop clears the wake and pending route state.
Voice recognition is not an emergency stop.

## Hardware gates before live exploration

- Prior elevated-wheel pulses and steering checks were successful as reported;
  floor stopping distance, velocity, turning radius and sustained motor-load
  behavior have not been measured. Previous continuous motor rotation and
  SSH disconnection remain a significant unresolved failure mode.
- Verify independent automatic propulsion cutoff under host freeze, process
  crash and I2C loss, plus an accessible independent manual cutoff.
  A software timer, SSH control or finally-block cannot provide that guarantee.
  No powered floor motion based on this checkpoint.
- Review electrical design and rated hardware before any cutoff modification.
  Do not connect improvised relay or MCU wiring to motor or battery rails.
- Keep camera fixed at a measured mount angle for visual geometry.
  Verify actual calibration JSON and capture dimensions, frame timestamps,
  camera-to-IMU transformation and time alignment.
- Build metric pose tracking and validate against measured ground truth.
  Existing two-view diagnostic returns scale-unknown relative translation;
  calibrated monocular images and IMU do not alone validate metric occupancy.
- Validate free-space/obstacle estimates and uncertainty; sonar is forward-only,
  semantic recognition is not a safety sensor. Unknown space remains blocked.
- Then test a car-compatible trajectory follower and stopping limits within
  a supervised, clear, enclosed test area. No blind reverse, no stair access,
  no people/pets near robot. Stop when no safe path exists.
- Store keyframes and labels locally; verify room identities and loop closures
  before using them for goal navigation. No unsupervised exploration yet.

See docs/IRIS_INTEGRATION_CHECKPOINT.md for existing preflight, voice and
calibration commands.
