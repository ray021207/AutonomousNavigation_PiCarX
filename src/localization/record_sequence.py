"""Stationary camera + IMU data capture; no hardware motion APIs or fusion.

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
            "frame_duration_us": meta.get("FrameDuration"),
            "scaler_crop": list(crop) if crop is not None else None}


def collect(duration, fps, output, calibration):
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
               "metric_pose": False}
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
            with (output / "frames.jsonl").open("w") as log:
                while not stop.is_set() and time.monotonic() < end:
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
                                     "host_monotonic_ns": mono})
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
                            "imu": intervals(imu_times)})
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
    p.add_argument("--calibration", default="local_data/calibration/camera_intrinsics.json")
    p.add_argument("--stationary-confirmed", action="store_true",
                   help="Confirm robot stationary and propulsion physically disconnected")
    a = p.parse_args()
    if not (1 <= a.duration <= 60 and 1 <= a.fps <= 10):
        p.error("Duration 1–60 seconds and FPS 1–10 required")
    if not a.stationary_confirmed:
        p.error("Stationary experiment only; disconnect propulsion before confirming")
    collect(a.duration, a.fps, a.output, a.calibration)


if __name__ == "__main__":
    main()
