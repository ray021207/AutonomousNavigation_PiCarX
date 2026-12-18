# Vision model research and next experiment (December 17, 2026)

## Constraints and decision

The robot has Raspberry Pi 5 (4 GB RAM), OV5647 monocular camera, ultrasonic sensor, steering, grayscale sensing and an MPU6050 awaiting integration. The project is no-LiDAR, open-vocabulary semantic indoor navigation. Windows Python 3.13.15 is the current experiment environment; real voice inference with Whisper Base English has already passed. Do not install multiple full vision models or buy hardware yet. No new model installed or benchmarked for this research.

**Recommendation:** Try the INT8 quantized OWLv2-base-patch16-ensemble ONNX conversion first on the laptop, rather than the 620 MB full-precision PyTorch weights. This retains the same open-vocabulary detector family. The conversion is a community artifact; verify provenance, file integrity, inputs/outputs and quality before relying on it. The current Python OwlDetector uses PyTorch and cannot run an ONNX file unchanged; implement and validate a separate ONNX Runtime adapter. Do not download every precision variant. This is a candidate decision, not a claim of actual Pi performance.

## Comparison

| Candidate | Benefits | Constraints | Decision |
|---|---|---|---|
| OWLv2 base ensemble (Google) | Arbitrary runtime text queries, bounding boxes | Official F32 safetensors about 620 MB; significant runtime memory and CPU load | Full model not downloaded; optional reference/fallback only |
| OWLv2 INT8 ONNX community conversion | 163 MB listed single graph; same detector family; CPU execution candidate | Conversion quality, dynamic query tensor signature, preprocessing, postprocessing and real ARM64 latency unverified | First experiment, only one vision checkpoint |
| YOLOE-26n (text/visual prompt) | Compact detector/segmenter, reported 3.9M/3.1M parameters in vendor benchmark table (prompted/prompt-free), masks useful | Text encoder downloaded when first setting classes; exported standard detector freezes prompts; prompt-free is built-in 4,585-name vocabulary, not arbitrary text; license review | Backup experiment if OWLv2 is too slow, not concurrent install |
| MobileCLIP-S0 | Efficient image-text matching for semantic retrieval | Image-level similarity is not bounding-box detection, nor metric range or traversable space | Defer; avoid extra models if detector + recorded map suffice |

Official OWLv2 file list shows both 620 MB safetensors and 620 MB PyTorch .bin representations of the same weights. Do not download both. Community ONNX tree lists 163 MB int8 and quantized files; select one model_quantized.onnx or inspect the explicitly named model_int8.onnx and keep only the selected file. A model file's disk size is not measured RAM usage or inference speed. Quantization may reduce accuracy. The ONNX community card shows zero-shot text detection through Transformers.js; for this Python project inspect ONNX session input and output names/shapes and test dynamic text inputs before committing. It is not established that the existing Transformers preprocessing/postprocessing runs without PyTorch in the chosen package version.

ONNX Runtime 1.31.1 publishes CPython 3.13 Windows x86-64 and Linux aarch64 wheels (14.9 MB and 21.4 MB respectively); this establishes candidate platform packaging, not Pi compatibility or availability of other dependencies. Verify actual platform and install one dependency at a time. No reliable matched Pi 5 4 GB end-to-end OWLv2 benchmark was found in these results. The project must measure it rather than claim a frame rate.

## Tomorrow's experiment, one step at a time

1. Save one real private room photo as local_data/room_test.jpg. Start with a stationary image; no camera streaming or motion.
2. Verify compatible ONNX Runtime installation inside existing Windows Python 3.13 venv; no second project folder. Pull docs update before editing. Decide lightweight tokenizer, image preprocessing and array dependencies after inspecting the model's inputs. Use trusted model sources and keep downloads in gitignored models/.
3. Download just the selected quantized model and required processor/tokenizer config, preferably pinned to the published revision; verify SHA256 against the file pointer. The published model_quantized.onnx file is 163,173,645 bytes, SHA256 88efc8080e992f8a600c069f2cf5a33b5012dff048c1fe1991e94cdb4e3127c5. Do not install extra models unless a defined experiment requires them.
4. Inspect session inputs and outputs (types/shapes); implement a Python ONNX adapter. Ensure the text is supplied dynamically from user query, and image preprocessing matches upstream configuration including resize/padding and normalization. Validate normalized center-format boxes and appropriate scaling before drawing or matching. Output candidates only, not navigation commands.
5. Test real images with user-selected descriptions of present objects, similar items with different colors, intentionally absent objects and a new unseen prompt. Record false positives/negatives, bounding boxes, score thresholds, inference latency and memory. Model scores are evidence, not trustworthy probability or proof of absence. No motion. Run the same image with a new text query without retraining.
6. If acceptable, move to fixed-camera real frames, compare multiple views and lighting. On Pi, stationary benchmark cold load, steady-state median/tail latency, peak RSS, free memory, CPU temperature and throttling while motors stopped. Test speech separately then combined; avoid concurrent inference that causes swapping or starves control processes. Prefer goal-triggered scene searches while stopped over assuming a model supplies real-time collision protection.
7. If CPU latency or memory are unsuitable, evaluate smaller YOLOE prompted candidate with transparent text-encoder footprint and export constraints; preserve arbitrary runtime prompts, do not replace them with a permanent destination vocabulary. A lighter retrieval-only model may support room/view recognition but would not replace object localization.
8. Use confirmed observed landmarks and saved image viewpoints to annotate the existing semantic graph. A cabinet, stove or sink can supply evidence of cooking area; labels can overlap in an open-plan space. A detector only scores supplied text queries, not a fully autonomous room classifier. Start with human-reviewed labels; automatic region discovery/scene reasoning is a later experiment. Do not infer free space from missing detections.

## Mapping/navigation implications

Keep pan/tilt fixed during mapping for consistent geometry (the moving camera requires separate pose calibration if used). The existing guided visual graph and ORB keyframe ranking are a reasonable first mapping baseline; they are not metric SLAM. Full camera-IMU synchronization, calibration, scale and visual-inertial SLAM still pending. ORB-SLAM3 is a research candidate with standalone examples; ROS optional in upstream, not yet selected/integrated. A monocular teach/repeat study shows that ground-plane and known camera pose assumptions can assist scale; validate assumptions in our apartment rather than import its reported accuracy. No wheel encoders or depth camera at present.

Bounding boxes/masks do not measure absolute distance or certify free space. Fuse validated geometry, camera observations, actual sonar ranges and pose to build local occupancy estimates with unknown treated conservatively, then use the existing A* and graph planner. A* grid paths still need car-compatible trajectory/clearance checks. Never make detector predictions the independent safety layer. Hardware motor watchdog, bounded sensing, safe stopping, cliffs, side/rear coverage and physical steering remain required before live autonomous motion.

## Research sources

- Original OWLv2 files/model card: https://huggingface.co/google/owlv2-base-patch16-ensemble/tree/main
- OWLv2 paper: https://arxiv.org/abs/2306.09683
- Quantized ONNX model file tree: https://huggingface.co/onnx-community/owlv2-base-patch16-ensemble-ONNX/tree/main/onnx
- Quantized graph file pointer: https://huggingface.co/onnx-community/owlv2-base-patch16-ensemble-ONNX/blame/main/onnx/model_quantized.onnx
- OWLv2 output and processor API: https://huggingface.co/docs/transformers/model_doc/owlv2
- ONNX Runtime packaging: https://pypi.org/project/onnxruntime/1.31.1/
- Quantization caveats: https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html
- YOLOE open-vocabulary modes, performance and export constraints: https://docs.ultralytics.com/models/yoloe
- YOLOE research: https://openaccess.thecvf.com/content/ICCV2025/papers/Wang_YOLOE_Real-Time_Seeing_Anything_ICCV_2025_paper.pdf
- MobileCLIP-S0 model card: https://huggingface.co/apple/MobileCLIP-S0
- ORB-SLAM3: https://github.com/UZ-SLAMLab/ORB_SLAM3
- Monocular Visual Teach and Repeat Aided by Local Ground Planarity: https://arxiv.org/abs/1707.08989
- Visual Language Maps: https://arxiv.org/abs/2210.05714

**Stop point:** Today was research only. No software or model installed on the user's systems. Resume tomorrow at Step 10.2 with a private test image, then validate the chosen minimal inference stack before committing code or hardware setup.
