"""Camera + IMU data capture; no hardware motion APIs or fusion.

Records raw camera sensor timestamps and host monotonic/boottime samples,
not a calibrated camera-IMU clock transform. IMU sample time is the driver's
I2C midpoint estimate. Run with an external timeout to bound driver stalls.
"""
import argparse
import csv
from dataclasses import asdict
import json
import math
from pathlib import Path
import statistics
import threading
import time


def intervals(timestamps):
    if len(timestamps) < 2:
        return {"count": len(timestamps), "rate_hz": None, "max_gap_ms": None}
    gaps = [b - a for a, b in zip(timestamps, timestamps[1:])]
    if any(not math.isfinite(g) or g <= 0 for g in gaps):
        raise ValueError("Non-increasing or invalid timestamps")
    return {"count": len(timestamps),
            "rate_hz": round(1 / statistics.mean(gaps), 3),
            "max_gap_ms": round(1000 * max(gaps), 3)}


def frame_metadata(meta):
    timestamp = meta.get("SensorTimestamp")
    if type(timestamp) is not int or timestamp <= 0:
        raise ValueError("Missing or invalid camera SensorTimestamp")
    crop = meta.get("ScalerCrop")
    return {"sensor_timestamp_ns": timestamp,
            "exposure_us": meta.get("ExposureTime"),
            "analogue_gain": meta.get("AnalogueGain"),
            "digital_gain": meta.get("DigitalGain"),
            "frame_duration_us": meta.get("FrameDuration"),
            "scaler_crop": list(crop) if crop is not None else None}


PHASES = (
    (0, "HOLD", "Keep IRIS still."),
    (5, "TRANSLATE", "Gently reposition the chassis forward 15–20 cm; do not force wheels."),
    (12, "HOLD_AFTER_TRANSLATION", "Keep IRIS still."),
    (17, "TURN", "Gently reposition the chassis through a small left yaw turn; camera fixed."),
    (24, "HOLD_FINAL", "Keep IRIS still until completion."),
)


def motion_phase(elapsed):
    return max((p for p in PHASES if p[0] <= elapsed), default=PHASES[0])


def exposure_gain(baseline_us, baseline_gain, target_us, minimum, maximum):
    values = (baseline_us, baseline_gain, target_us, minimum, maximum)
    if any(not math.isfinite(v) or v <= 0 for v in values) or maximum < minimum:
        raise ValueError("Invalid exposure or gain")
    return min(maximum, max(minimum, baseline_us * baseline_gain / target_us))


def collect(duration, fps, output, calibration, manual_calibration=False,
            exposure_us=None, elevated_bench=False):
    from picamera2 import Picamera2
    from smbus2 import SMBus
    from src.hardware.mpu6050 import SixAxisIMU

    calibration = Path(calibration)
    config = json.loads(calibration.read_text(encoding="utf-8"))
    size = (config["image_width"], config["image_height"])
    if size != (1296, 972) or config.get("status") != "validated_for_initial_visual_odometry":
        raise ValueError("Expected validated 1296x972 calibration")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    (output / "frames").mkdir()
    (output / "camera_intrinsics.json").write_text(json.dumps(config, indent=2))
    stop = threading.Event()
    imu_times, cam_times, errors = [], [], []
    summary = {"status": "INCOMPLETE", "requested_seconds": duration,
               "target_camera_hz": fps, "clock_alignment_validated": False,
               "metric_pose": False, "recording_mode": ("elevated_bench" if elevated_bench else
                                  "manual_calibration" if manual_calibration else "stationary")}
    summary_path = output / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2))
    with SMBus(1) as bus:
        imu = SixAxisIMU(bus)
        imu.configure()
        result = imu.calibrate_gyro()
        (output / "gyro_calibration.json").write_text(json.dumps(result, indent=2))
        camera = Picamera2()
        worker = None
        camera_started = False
        try:
            camera.configure(camera.create_video_configuration(
                main={"size": size, "format": "RGB888"},
                sensor={"output_size": size, "bit_depth": 10},
                buffer_count=4))
            summary["camera_configuration"] = str(camera.camera_configuration())
            camera.start()
            camera_started = True
            time.sleep(2)
            if exposure_us is not None:
                baseline = camera.capture_metadata()
                min_exp, max_exp, _ = camera.camera_controls["ExposureTime"]
                min_gain, max_gain, _ = camera.camera_controls["AnalogueGain"]
                if not min_exp <= exposure_us <= max_exp:
                    raise ValueError("Exposure outside supported camera range")
                gain = exposure_gain(baseline["ExposureTime"], baseline["AnalogueGain"],
                                     exposure_us, float(min_gain), min(8.0, float(max_gain)))
                camera.set_controls({"AeEnable": False, "ExposureTime": exposure_us,
                                     "AnalogueGain": gain})
                time.sleep(2)
                observed = camera.capture_metadata()
                summary["exposure_experiment"] = {
                    "baseline_exposure_us": baseline["ExposureTime"],
                    "baseline_analogue_gain": baseline["AnalogueGain"],
                    "requested_exposure_us": exposure_us,
                    "requested_analogue_gain": gain,
                    "observed_exposure_us": observed.get("ExposureTime"),
                    "observed_analogue_gain": observed.get("AnalogueGain")}
                print("Exposure settings:", summary["exposure_experiment"], flush=True)
                if not observed.get("ExposureTime") or abs(observed["ExposureTime"] - exposure_us) > max(500, exposure_us * .1):
                    raise RuntimeError("Requested exposure not observed in metadata")
            start = time.monotonic()
            end = start + duration

            def imu_loop():
                try:
                    with (output / "imu.csv").open("w", newline="") as handle:
                        writer = None
                        target = start
                        while not stop.is_set() and time.monotonic() < end:
                            sample = imu.read()
                            row = asdict(sample)
                            if not all(math.isfinite(x) for x in row.values()):
                                raise ValueError("Nonfinite IMU sample")
                            if imu_times and sample.timestamp <= imu_times[-1]:
                                raise ValueError("IMU timestamp not increasing")
                            imu_times.append(sample.timestamp)
                            if writer is None:
                                writer = csv.DictWriter(handle, fieldnames=list(row))
                                writer.writeheader()
                            writer.writerow(row)
                            target += 1 / imu.rate
                            now = time.monotonic()
                            if target < now:
                                target += math.ceil((now - target) * imu.rate) / imu.rate
                            stop.wait(max(0, target - time.monotonic()))
                except Exception as exc:
                    errors.append(str(exc))
                    stop.set()

            worker = threading.Thread(target=imu_loop, name="imu-recorder")
            worker.start()
            next_frame = start
            last_phase = None
            phase_events = []
            print("Recording started. Keep camera mount fixed.", flush=True)
            if elevated_bench:
                print("Elevated bench recording active. This recorder does not control motors.", flush=True)
                phase_events.append({"phase": "BENCH_RECORDING",
                                     "cue_monotonic_ns": time.monotonic_ns()})
            with (output / "frames.jsonl").open("w") as log:
                while not stop.is_set() and time.monotonic() < end:
                    if manual_calibration:
                        phase = motion_phase(time.monotonic() - start)
                        if phase != last_phase:
                            print(f"[{phase[0]:02d}s] {phase[2]}", flush=True)
                            phase_events.append({"phase": phase[1],
                                                 "cue_monotonic_ns": time.monotonic_ns()})
                            last_phase = phase
                    before = time.monotonic_ns()
                    request = camera.capture_request()
                    after = time.monotonic_ns()
                    boot = time.clock_gettime_ns(time.CLOCK_BOOTTIME)
                    mono = time.monotonic_ns()
                    try:
                        meta = frame_metadata(request.get_metadata())
                        timestamp = meta["sensor_timestamp_ns"]
                        if cam_times and timestamp <= cam_times[-1]:
                            raise ValueError("Camera timestamps not increasing")
                        name = f"frames/frame_{len(cam_times):05d}.jpg"
                        request.save("main", str(output / name))
                        cam_times.append(timestamp)
                        meta.update({"image": name, "request_before_monotonic_ns": before,
                                     "request_after_monotonic_ns": after,
                                     "host_boottime_ns": boot,
                                     "host_monotonic_ns": mono,
                                     "cue_phase_at_request": ("BENCH_RECORDING" if elevated_bench else
                                                              last_phase[1] if last_phase else "HOLD")})
                        log.write(json.dumps(meta) + "\n")
                        log.flush()
                    finally:
                        request.release()
                    next_frame += 1 / fps
                    now = time.monotonic()
                    if next_frame < now:
                        next_frame += math.ceil((now - next_frame) * fps) / fps
                    stop.wait(max(0, min(next_frame, end) - time.monotonic()))
            if errors:
                raise RuntimeError("; ".join(errors))
            worker.join()
            if errors:
                raise RuntimeError("; ".join(errors))
            if len(cam_times) < 2 or len(imu_times) < 2:
                raise RuntimeError("Insufficient samples")
            summary.update({"status": "RECORDED_NOT_FUSED",
                            "camera": intervals([x / 1e9 for x in cam_times]),
                            "imu": intervals(imu_times), "phase_cues": phase_events})
        finally:
            stop.set()
            if worker is not None:
                worker.join()
            if camera_started:
                camera.stop()
            camera.close()
            summary_path.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    print("Local files:", output)
    print("No motor commands dispatched.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--duration", type=float, default=15)
    p.add_argument("--fps", type=float, default=5)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--exposure-us", type=int, help="Optional fixed exposure experiment, 1000–30000 microseconds")
    p.add_argument("--calibration", default="local_data/calibration/camera_intrinsics.json")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--stationary-confirmed", action="store_true",
                   help="Confirm robot stationary and propulsion physically disconnected")
    mode.add_argument("--manual-calibration-confirmed", action="store_true",
                      help="Propulsion physically disconnected; stay still during startup, then follow manual cues")
    mode.add_argument("--elevated-bench-confirmed", action="store_true",
                      help="Secure stand, all wheels clear, independent physical cutoff verified; recorder does not actuate motors")
    a = p.parse_args()
    if not (1 <= a.duration <= 60 and 1 <= a.fps <= 10):
        p.error("Duration 1–60 seconds and FPS 1–10 required")
    if a.manual_calibration_confirmed and a.duration != 30:
        p.error("Manual calibration uses a fixed 30-second recording")
    if a.exposure_us is not None and not 1000 <= a.exposure_us <= 30000:
        p.error("Exposure must be 1000–30000 microseconds")
    collect(a.duration, a.fps, a.output, a.calibration, a.manual_calibration_confirmed, a.exposure_us, a.elevated_bench_confirmed)


if __name__ == "__main__":
    main()
