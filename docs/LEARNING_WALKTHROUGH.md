# Learning walkthrough — open-vocabulary autonomous navigation

December 17, 2026 checkpoint. This continues the numbered steps in the chat.
The intent parser is the user's previously saved version. The remaining modules
are now integrated on main in the user's single original folder, not installed on the robot. Do one step at a
time and report the observed result before advancing.

## Step 5 — Verify an arbitrary destination (manual)

In your existing Windows clone, with .venv activated, run:

```powershell
python -c "from src.voice.intent_parser import parse_command; print(parse_command(input('Your command: ')))"
```

Describe an object you can see, using "Find the [description] and beep".
Expected: action=find, your own destination text, beep_on_arrival=True.
This is only parsing; not proof the object exists or that the robot can find it.
The command "go to the kitchen" already passed on your laptop. The parser has
three command forms but no destination vocabulary. A future language model or
more flexible interpreter must preserve this structured goal contract.

## Step 6 — Get the independently developed code safely (manual)

Completed in the existing Windows clone, with one folder and one virtual environment. The user preferred not to create a separate worktree. The local untracked voice file was backed up using git stash -u, then the foundation was integrated using git fetch origin and git merge --ff-only origin/offline-autonomy-foundation. Comparison showed only a docstring and trailing newline difference. The stash remains as a backup. The integrated main and obstacle planner have now been pushed. Do not repeat the branch/stash steps on the current checkout.

For later updates, check git status and pull the main branch after local changes are committed.

## Step 7 — Run the offline regression suite

```powershell
python -m simulation.test_safety
python -m simulation.test_reading_age
python -m simulation.test_safe_speed
python -m simulation.test_movement
python -m simulation.test_autonomy
```

Expected: the previous 40 tests and 38 additional unittest methods pass.
They were rerun in this development environment (Python 3.12.16, Linux); the
same 78 tests also passed in the user's Windows Python 3.14.3 environment. Pi Python 3.13 is still unverified.
No third-party dependencies for this step. The tests use synthetic/mocked
inputs except the separate recorded ultrasonic replay.

## Step 8 — Rehearse navigation and safety without moving a robot

```powershell
python -m simulation.demo_autonomy
```

The demonstration creates a synthetic graph, parses a destination not in any
hardcoded parser vocabulary, chooses a route and exercises the existing speed
gate with actual previously recorded sonar distances (synthetic ages). It
stops at 15.82 cm, stays blocked until an explicit resume, simulates viewpoint
verification, then only prints an arrival beep after independent confirmation.
The graph, position feedback, motor and beep are simulated. There is no physics
model, real servo output, camera inference or real arrival detection.

## Step 8A — Dynamic local obstacle replanning (completed on Windows)

The user added free/occupied/unknown grid handling, square clearance checks and A* on a four-connected equal-cost grid. Unlike global graph replanning, the local grid planner can compute an alternate discrete path from the current cell through newly updated occupancy data. Run:

```powershell
python -m simulation.test_local_grid
python -m simulation.test_dynamic_grid
python -m simulation.test_local_planner
python -m simulation.demo_local_replan
```

Observed: all 7 baseline tests, 6,366 generated traversal checks across 30 maps, and 100 A* comparisons with BFS (34 reachable, 66 unreachable) passed. The interactive demo produced a detour around an obstacle on the user's chosen 10x12 map. It rejected occupied current positions and excessive clearance. Coordinate prompts require row and column separated by a space; malformed input may currently raise ValueError. The grid and current index are synthetic, not sensor-generated. No physical trajectory or actuation; A* grid corners cannot be assumed feasible for car steering. Do not deploy this as a motor controller. Live map construction, metric scale, safety margins and curvature-compatible trajectory planning remain pending.

## Step 9 — Record and transcribe real audio (completed on Windows)

The user installed uv-managed Python 3.13.15 and recreated the empty project .venv to match Pi Python 3.13's major/minor version. All 38 autonomy tests passed. Installed sounddevice 0.5.6 and its dependencies, selected Realtek laptop microphone device 1. The user confirmed the five-second recording was audible and accurate. On a machine where device indexing differs, enumerate devices first with python -m sounddevice.

```powershell
python -m src.voice.speech record local_data\command.wav --seconds 5 --device 1
Invoke-Item .\local_data\command.wav
```

Installed the official v1.8.3 CPU Windows x64 whisper.cpp ZIP from:
https://github.com/ggml-org/whisper.cpp/releases/tag/v1.8.3 . Verified SHA256 D824B1E37599F882B396E73F1EE0BFD5D0529F700314C48311DCBD00B803321D before extraction. Downloaded ggml-base.en.bin from https://huggingface.co/ggerganov/whisper.cpp/blob/main/ggml-base.en.bin (148 MB). Both artifacts stay local. Actual local inference produced "Find my white bottle." and a matching structured goal. The new single-command listener prompts for permission to record, uses a temporary WAV, and never drives motors:

```powershell
python -m src.voice.listener --executable ".\local_data\whisper\Release\whisper-cli.exe" --model ".\models\ggml-base.en.bin" --seconds 5 --device 1
```

Observed verified transcript "Go to the lamp and beep." → action go to, destination lamp, beep true; no movement dispatched. This is manual, opt-in capture, not wake-word or continuous speech recognition. More varied speech, noise, uncertainty/ambiguity, Pi inference latency and question-shaped intent parsing still need validation.

## Step 10 — Recognize an arbitrary object or area from an image

Use a privately stored image from the apartment; do not commit images. This
can first be done on the laptop; later capture Pi camera frames while stationary.
Select one model candidate first; do not download all three. Select and install compatible torch, transformers and Pillow only after reviewing the environment. Download an appropriate model to a local directory
(e.g. CLIP from openai/clip-vit-base-patch32, BLIP captioning from
Salesforce/blip-image-captioning-base, open-vocabulary OWLv2 from
google/owlv2-base-patch16-ensemble). The model directories and weights are not
in Git. These are experiment candidates, not performance-validated Pi models.

```powershell
python -m src.perception.vision caption local_data\view.jpg --model models\blip
python -m src.perception.vision match local_data\view.jpg --model models\clip --query "a place for cooking" --query "a place for sleeping"
python -m src.perception.vision detect local_data\view.jpg --model models\owl --query "your actual object description"
```

Captioning supplies free text; CLIP compares images to arbitrary text;
OWLv2 proposes bounding boxes for your runtime queries. The examples are
user-provided candidate labels, not hardcoded categories. None of these
scores is a guarantee that a target is present, and a bounding box is not a
range measurement. A caption may hallucinate. Review each result. Multiple
viewpoints with confirmed labels can describe overlapping areas such as an
open kitchen and dining room. Automatic inference of area boundaries, scene
association and metric object positions is still research/implementation work.

## Step 11 — Create a semantic map (guided recording)

Start with a deliberately synthetic learning graph, OR wait to record actual
viewpoints when the robot is safely available. Store private data under
local_data/ (ignored by Git). Do not call a real path confirmed without
independent verification.

```powershell
python -m src.mapping.cli --map local_data\learning_map.json init
python -m src.mapping.cli --map local_data\learning_map.json add v1 --label "starting place"
python -m src.mapping.cli --map local_data\learning_map.json add v2 --label "reading corner" --label "blue backpack"
python -m src.mapping.cli --map local_data\learning_map.json connect v1 v2 --cost 1 --confirmed
python -m src.mapping.cli --map local_data\learning_map.json show
```

These labels are examples of input, not robot software vocabulary. Cost 1
means a dimensionless edge cost, not one meter. Direction is explicit;
confirm and add a reverse edge independently if appropriate. A real map
uses locally captured images and confirmed labels, e.g. when the file is
present use --image views/v1.jpg relative to the map's directory. Maintain
fixed pan/tilt during mapping to make localization easier. Use several
viewpoints of an area, including both open kitchen and living space, and
review the semantic labels. No walls are required to define a semantic label.

## Step 12 — Search a map dynamically

```powershell
python -m src.mapping.cli --map local_data\learning_map.json search "blue backpack"
python -m src.mapping.cli --map local_data\learning_map.json search "unobserved object"
```

Expected: the first returns v2 and the second no known label. For a real map
containing saved image paths, add --clip-model models/clip to rank views by
an arbitrary query. Ranked images are candidates for confirmation, not
automatic proof of object identity. If a visual candidate is confirmed, add
the observation to the map after reviewing/editing its labels. Unobserved
objects must yield unknown, not a fabricated location.

## Step 13 — Investigate visual localization (offline images)

Use two privately saved photos of the same area from slightly different
positions. A real map must have images. Install opencv-python only in a
compatible environment; use the keyframe experiment:

```powershell
python -m src.localization.place_recognition local_data\apartment_map.json local_data\current.jpg
```

ORB detects and describes visual features; ratio matching and RANSAC
homography reject some incorrect correspondences. The result ranks
viewpoints, not a metric x/y position or guaranteed heading. Similar decor,
lighting, moving objects and nonplanar scenes can cause incorrect matches.
Run tests against multiple different places. Match quality/latency not yet
hardware-tested. True visual-inertial SLAM, scale, synchronization, mapping
and robust pose estimation remain pending; ORB-SLAM3 is a research candidate,
not installed or integrated.

## Step 14 — Learn IMU integration (hardware pending)

First review the exact GY-521 board and Robot HAT I2C connector, solder
reliable headers and mount the IMU securely. Power fully disconnected while
wiring; verify labels and supply levels. Do not assume the bus address or
vertical axis. Do not run a physical motor test.

The src/localization/yaw.py tests already demonstrate gyro bias subtraction,
trapezoidal integration and invalidation after missing/out-of-order data.
The optional MPU6050 reader uses an injected SMBus-compatible interface;
the register conversion test uses a fake bus. After wiring review, the
stationary bench command is:

```bash
python -m src.hardware.mpu6050 --bus VERIFIED_BUS --address VERIFIED_ADDRESS --axis VERIFIED_AXIS
```

Replace placeholders only after inspection of real hardware; install smbus2
in a verified environment. No wiring or actual I2C access was tested here.
Stationary calibration requires the robot to be physically still; low
variance is not enough to guarantee stationarity. Relative yaw drifts, and
the vertical axis/sign must be verified before interpreting turns.

## Step 15 — Plan a route without driving

```powershell
python -m src.navigation.cli --map local_data\learning_map.json --start v1 --command "find the blue backpack and beep"
```

Expected: PLANNED, route v1 -> v2, cost 1.0, dry run only. Dijkstra finds the
lowest-cost confirmed directed path. An unknown location is refused, multiple
matching viewpoints are ambiguous (use --select only after confirmation),
and disconnected paths are unreachable. The planner cannot determine if
a physical vehicle can steer along an edge. Map recording and later route
execution must account for curvature, width, orientation and reversals.

## Step 16 — Real sensor and actuation review (Raspberry Pi, pending)

After returning to the powered robot, clone or fetch the reviewed code separately
from the vendor ~/picar-x repo. Review the existing stationary sensor monitor
from the earlier manual phase and the ultrasonic timeout behavior. Check actual
timestamp age, invalid echoes, grayscale/cliff measurements and battery health
before enabling any physical motion. Keep wheels elevated for tests and a
physical cutoff available. Do NOT use the simulated demo's injected motor as
a hardware controller or swap in Picarx. The prototype is not a real-time
controller, has no verified watchdog and relies on caller-provided data.

Before any new supervised floor motion, implement and test:
- Time-bounded sensor calls; independent hardware motor cutoff and watchdog.
- Continuous checking of fresh range measurements, cliff protection, stop
  distance at selected speed and side/rear obstacle coverage.
- A bounded cancellable car-compatible edge follower with accurate steering
  and relative yaw; no blind reversal.
- Physical relocalization, safe approach distance and live arrival evidence.

Only after that, demonstrate one short verified route with safety override.
Autonomous exploration, unknown-object search, closed-loop navigation, metric
mapping and safe dynamic obstacle recovery are not yet implemented. They
require further hardware experiments.

## Upstream documentation used to design optional adapters

- Speech CLI: https://github.com/ggml-org/whisper.cpp
- CLIP: https://huggingface.co/docs/transformers/model_doc/clip
- OWLv2: https://huggingface.co/docs/transformers/main/tasks/zero_shot_object_detection
- BLIP: https://huggingface.co/docs/transformers/model_doc/blip
- MPU6050 register map: https://www.komputer.de/wordpress/wp-content/uploads/2023/06/MPU-6000.pdf
- Visual-inertial SLAM candidate: https://arxiv.org/abs/2007.11898
- Semantic language maps research: https://arxiv.org/abs/2210.05714

These are design references, not proof of compatibility with the Pi or
the Windows Python versions. Optional dependencies are deliberately not
pinned until model and package versions can be tested on target environments.


## December 18, 2026 - IRIS voice and perception integration

### Open-vocabulary perception
Implemented and tested quantized OWLv2 ONNX inference using
real apartment images. Tested dynamic object descriptions,
bounding boxes and viewpoint ranking across multiple images.

Learned that visual detections depend on viewpoint, visibility,
query wording and confidence thresholds. A detection candidate
is not equivalent to a verified navigation destination.

### Dialogue management
Implemented a dialogue manager that requests clarification
when a command cannot be understood.

### Text-to-speech
Implemented a reusable Windows speech adapter with female
voice selection, configurable volume and speaking rate.

### Two-way verbal communication
Integrated microphone capture, Whisper transcription,
intent extraction, dialogue management and speech synthesis.

### Natural-language normalization
Extended the intent parser to recognize conversational
prefixes and alternative navigation expressions without
hardcoding room names or object categories.

### Testing
- 38 existing regression tests passed.
- 18 additional language command cases passed.
- Real spoken command interpretation verified.
- Recording timing and background noise identified as
  limitations of the fixed-duration listening workflow.

### Next phase
LLM research completed; Qwen3-0.6B Q4_K_M shortlisted, but installation deferred until core navigation and resource profiling. Preserve deterministic safety and navigation controllers independently of probabilistic AI outputs.


## December 19 planned sprint (one hour; not yet performed)

- Review the hardware log's post-charge power measurements and unresolved motor fault. Leave drive motors disconnected.
- Verify soldered MPU6050 headers and electrical compatibility before powering or wiring. USB data cable and safe test setup were blockers on December 18. Reuse src/hardware/mpu6050.py and src/localization/yaw.py; no duplicate modules. If safe I2C identity succeeds, collect stationary samples and estimate bias. Otherwise stop the IMU experiment after 25 minutes.
- Begin camera calibration: use a measured flat checkerboard at multiple distances and angles (aim for at least 10 accepted views), one fixed camera configuration, and save private images locally. Estimate intrinsics, distortion coefficients and reprojection error in a later session if needed.
- Optional short visual sequence: fixed pan/tilt, motors disconnected, manual camera motion in a safe area; preserve frame timing. No physical autonomous motion. Next evaluate ORB feature matching and visual odometry using actual images before selecting a SLAM engine.
- Save results and record whether each experiment actually passed. The scope is a useful dataset or verified IMU, not full SLAM or autonomous navigation.
