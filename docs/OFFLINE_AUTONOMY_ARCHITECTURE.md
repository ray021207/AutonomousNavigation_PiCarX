# Offline autonomy foundation — implementation and limitations

## Goal

Open-vocabulary semantic autonomous navigation using a camera and IMU, without
LiDAR. Object/area names are dynamic. The robot should eventually recognize
unfamiliar targets, clarify ambiguity, plan through navigable areas, avoid
hazards, verify live arrival and give audible feedback. A separate deterministic
guard controls the actuator; the AI must never directly set motor PWM.

## Data flow

```text
typed command or microphone WAV
    -> local speech transcript (optional whisper.cpp)
    -> dynamic NavigationGoal (action, destination, beep_on_arrival)
    -> known map labels / optional image evidence suggestions
    -> resolve one confirmed viewpoint; otherwise ask/stop
    -> confirmed directed graph + shortest-path planner
    -> offline NavigationSession (blocked / resume / arrival pending / arrived)
    -> forward speed gate -> simulated motor only

camera frame -> captions / CLIP ranking / open-vocabulary boxes (optional)
             -> reviewed semantic labels + private observations
             -> guided graph of viewpoints and confirmed connections

camera keyframe matching -> candidate viewpoint identity (optional)
IMU gyro -> timestamped relative yaw estimate (optional)
both -> future localization/fusion (not yet implemented)

verified arrival -> simulated beep; physical Music API not connected
```

## Phase-by-phase log

| Phase | Files | Implemented and verified | Pending |
|---|---|---|---|
| 1 Speech & intent | src/voice/ | Dynamic parser, WAV checks, local transcription/recording adapters; mocked CLI test | Windows microphone and Whisper verified; Pi performance, wider accuracy, flexible language, cancellation interface |
| 2 Visual perception | src/perception/vision.py, src/hardware/capture_image.py | Local CLIP, OWLv2, BLIP interfaces; query validation; stationary camera capture wrapper syntax checked | Real model installation and inference, performance/compatibility and scene interpretation |
| 3 Semantic/topological map | src/mapping/ | JSON map, multiple arbitrary labels per viewpoint, confirmed directed edges, visual search candidate ranking with fake scores | Guided mapping with actual frames, automatic region inference, metric geometry/SLAM |
| 4 Localization & IMU | src/localization/, src/hardware/mpu6050.py | Relative-yaw integration and failure checks tested; MPU conversion with mock bus; optional ORB keyframe experiment written | Soldering, I2C and axis validation, images, loop closure, scale, sensor fusion, closed-loop turning |
| 5 Planning & safety | src/navigation/ | Dijkstra route planning, unknown/ambiguous/unreachable rejection; blocked state latches until explicit resume; verified arrival required | Real trajectory follower, car-like steering constraints, stall/timeout watchdog, obstacle recovery |
| 6 Integration | simulation/demo_autonomy.py, simulation/test_autonomy.py | End-to-end simulated goal → route → gated speed → stop/resume → simulated arrival beep; regression suite | Any end-to-end real robot execution; autonomous exploration and search |

## Why topological mapping first?

A node represents an observed viewpoint or confirmed destination approach,
not an exact object coordinate. Edges represent previously checked traversable
connections. Each viewpoint can carry multiple labels and private image paths.
This supports open-plan areas: a single viewpoint may be associated with
multiple activities or areas. The graph does not require wall boundaries or
pretend to know distances. An image query can rank candidate viewpoints,
but a person or future validated perception system must confirm them before
tagging the map or executing navigation. Automatic discovery is not complete.

## Safety boundaries

The new software never imports Picarx to drive real motors. The existing
stationary monitor, test scripts, and motor API remain separate. The
NavigationSession only computes provisional permitted speed; its inputs are
not trustworthy proof of current range or location, and it is not a periodic
or hardware watchdog. The demo supplies artificial route confirmations and
reading ages. Real motor output remains gated behind an independent
hardware integration review. The proposed speech, vision, mapping and
localization components are not safety-certified.

## Validation evidence (December 17, 2026)

- Local execution environment: Linux Python 3.12.16; and user's Windows
  Python 3.14.3. Not yet tested on Raspberry Pi Python 3.13.
- 38 new standard-library unittest methods passed (including injected fake
  speech process, fake image matcher, fake I2C, synthetic gyro readings,
  persistence, route handling and arrival logic).
- Original 34 safety and 6 movement tests rerun successfully; 78 total
  passing test cases/methods. Original obstacle scenario and recorded sonar
  replay also ran separately.
- Integrated simulator: 74.88 cm -> 20; 23.30 cm -> 10; 15.82 cm -> 0 and
  BLOCKED; explicit synthetic clearance/resume; simulated viewpoint
  confirmations and arrival beep. No actual motor or beep.
- Python syntax compilation passed for src/ and simulation/.
- Optional packages/models not present in the earlier Linux development environment. Windows sounddevice and Whisper are now installed and verified with real speech. Vision, OpenCV and smbus2 still await real runtime verification.
- No new hardware connections, robot deployments, recordings, images,
  location data, or model weights added to the public repo.

## Additional phase 5A — local obstacle replanning

Committed and verified on main (d0d3741): arbitrary rectangular occupancy grid, clearance-aware four-connected A*, and independent dynamic search tests. The local planner uses an externally provided grid, current position, destination and clearance; it does not ingest live sensor data or actuate motors. Seven baseline tests, 6,366 traversal checks across 30 generated maps, and 100 A* shortest-path comparisons against BFS passed on Windows (34 reachable, 66 unreachable). The interactive simulation found a detour from the current position after an obstacle appeared and rejected unreachable or blocked start/goal situations. Coordinate syntax requires a space; malformed inputs can raise errors in the demo. A real detour requires validated live map construction, vehicle geometry, curvature-constrained motion, localization, continuous obstacle monitoring and independent cutoff; this is not integrated with the live navigation session.

## Live speech milestone

Windows Python 3.13.15 virtual environment (38 autonomy tests rerun), sounddevice 0.5.6, CPU Windows whisper.cpp v1.8.3 and Base English model. Two real spoken requests transcribed correctly and mapped to dynamic goals, including a requested beep. The opt-in listener uses temporary local audio and no physical movement. No Pi speech inference, always-on listening or broader language interpretation yet. The user prefers one speech model and one vision experiment initially, benchmarking before adding more.

Use LEARNING_WALKTHROUGH.md to reproduce the tests and proceed one step at a time.
