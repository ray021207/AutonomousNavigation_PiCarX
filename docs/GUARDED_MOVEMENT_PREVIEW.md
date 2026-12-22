# Movement integration checkpoint (December 22, 2026)

## Implementation

- `src/movement/preview_guard.py`: pure command lease, bounded forward and steering
  settings, sensor freshness, verified pose/path gates, latched cancellation,
  no automatic restart after a fault. A 250 ms lease is checked only when the
  function runs; **not a hardware watchdog**.
- `src/navigation/guarded_arc_preview.py`: evaluates forward arc candidates on a
  known occupancy grid, rejecting unknown/occupied cells and paths that fail to
  progress toward a local waypoint. Steering preview limited to ±15 degrees.
  Simulation geometry and grid clearance are not physical clearance evidence.
- `src/movement/shadow_obstacle.py`: real range sensor with synthetic pose/path
  and simulated movement settings. Does not instantiate PiCar-X or actuate any
  motor. With a clear range, then slow, then close, then clear again, simulated
  speeds should be 15, 10, 0, 0 (latched). Existing 20/40 cm thresholds are
  provisional development values, not validated physical stop distances.
- `scripts/bench_guarded_pulse.py`: separate, explicit opt-in, elevated-wheel-only
  single pulse with stock HAT and three consecutive fresh CLEAR sonar readings.
  Any slow/blocked/missing reading inhibits the pulse. After dispatch no further
  sensor reads until the stop attempt; no auto-rearm/retry. This validates
  pre-motion gating, NOT moving obstacle avoidance, sustained drive, braking or
  independent cutoff. No voice or planner access to actuator path.

Local development: 41 new focused unit tests passed (23 guard, 10 arc, 8 bench
mock). Full local discovery: 185 run, 183 passed, 2 tracking tests skipped
because OpenCV was absent in the development environment. Hardware not run by
this code author; operator Pi results are required separately.

## Pi commands

From repository root, with IRIS stationary and safely supported:

```bash
git pull --ff-only origin main
python3 -m unittest simulation.test_preview_guard simulation.test_guarded_arc_preview simulation.test_bench_guarded_pulse -v
python3 -m src.movement.shadow_obstacle
```

For the real-sonar shadow experiment (no motor initialization; use a secure
stand with wheels clear if drive is connected):

```bash
timeout 40s python3 -u -m src.movement.shadow_obstacle --live --duration 25
```

Type PREVIEW, move a cardboard target between approximately 60, 30, 15 and 60 cm
from the sonar, clear of the chassis/wheels. Zero simulated speed must remain
latched after the near/invalid measurement. An early invalid reading also
latches; do not treat that as permission to move. A stopped or failed sensor
process is not a hardware emergency stop.

For the supervised physical bench pulse only, use battery power (charger
unplugged), a secure stable stand with wheels clear, no hands or wires near the
wheels, and verify the physical power switch works and is immediately reachable.
Do not pick up a moving robot. If unexpected motion, SSH loss, or a failed stop
occurs, use the physical switch, not another software command. Do not run any
physical pulse until these conditions are satisfied. Preview without hardware:

```bash
python3 -m scripts.bench_guarded_pulse
```

Only for a physically secured elevated bench: place a static cardboard obstacle
approximately 15 cm ahead, authenticate manually, then opt in:

```bash
sudo -v
python3 -u -m scripts.bench_guarded_pulse --execute
```

Type BENCH and CHECK only after each physical check. Expected BLOCKED_OR_INVALID
or other blocked result; verify both wheels remain stationary. If the obstacle
case passes and there are no errors, a separate explicitly confirmed run with
static target around 60 cm may produce one brief forward pulse, followed by a
stop attempt. Verify actual stationary wheels and power flags. Do not move the
cardboard during an energized pulse. No repeated or sustained drive tests. No
floor motion from this script, and no automatic hardware cutoff claim.

## Remaining work

Stock HAT docs describe a timeout for incomplete MCU messages, not a verified
automatic propulsion timeout. Previous runaway/SSH loss remains unresolved.
Keep automatic floor navigation disabled pending independent propulsion cutoff,
metric localization and controlled physical speed/steering/braking validation.
No external relay/ESP32 wiring required for this checkpoint.

See [current checkpoint](IRIS_CURRENT_CHECKPOINT.md).
