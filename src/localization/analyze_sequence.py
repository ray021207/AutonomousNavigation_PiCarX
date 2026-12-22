"""Offline recording audit: candidate clock association and visual diagnostics.

Does not estimate metric position, certify sensor synchronization, or drive.
"""
import argparse
from bisect import bisect_left
from collections import Counter
import csv
import json
import math
from pathlib import Path
import statistics
import time
from src.localization.record_sequence import intervals
from src.localization.visual_odometry import estimate


def clock_candidate(frame):
    keys = ("sensor_timestamp_ns", "host_boottime_ns", "host_monotonic_ns",
            "request_before_monotonic_ns", "request_after_monotonic_ns")
    if any(type(frame.get(k)) is not int or frame[k] <= 0 for k in keys):
        raise ValueError("Missing or invalid clock metadata")
    if not frame[keys[3]] <= frame[keys[4]] <= frame[keys[2]]:
        raise ValueError("Invalid host timestamp order")
    offset = frame[keys[1]] - frame[keys[2]]
    candidate = frame[keys[0]] - offset
    arrival_age = (frame[keys[4]] - candidate) / 1e6
    return candidate / 1e9, offset / 1e6, arrival_age


def bracket(timestamps, target):
    i = bisect_left(timestamps, target)
    if i < len(timestamps) and timestamps[i] == target:
        return (0.0, 0.0)
    if i == 0 or i == len(timestamps):
        return None
    left, right = timestamps[i - 1], timestamps[i]
    return ((right - left) * 1000, min(target - left, right - target) * 1000)


def stats(values):
    return {"min": round(min(values), 4), "median": round(statistics.median(values), 4),
            "max": round(max(values), 4)} if values else None


def audit(folder, max_pairs=8):
    path = Path(folder).resolve()
    summary = json.loads((path / "summary.json").read_text())
    if summary.get("status") != "RECORDED_NOT_FUSED":
        raise ValueError("Incomplete sequence")
    with (path / "frames.jsonl").open() as f:
        frames = [json.loads(line) for line in f]
    with (path / "imu.csv").open(newline="") as f:
        imu = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]
    if len(frames) != summary["camera"]["count"] or len(imu) != summary["imu"]["count"]:
        raise ValueError("Recording counts disagree")
    if len(frames) < 2 or len(imu) < 2:
        raise ValueError("Insufficient samples")
    if any(not math.isfinite(v) for row in imu for v in row.values()):
        raise ValueError("Nonfinite IMU sample")
    imu_times = [r["timestamp"] for r in imu]
    imu_rates = intervals(imu_times)
    camera_rates = intervals([r["sensor_timestamp_ns"] / 1e9 for r in frames])
    candidate_times, offsets, ages = zip(*(clock_candidate(f) for f in frames))
    intervals(candidate_times)
    frame_paths = []
    for frame in frames:
        image = (path / frame["image"]).resolve()
        if not image.is_relative_to(path / "frames") or not image.is_file():
            raise ValueError("Missing or invalid frame path")
        frame_paths.append(image)
    if len(set(frame_paths)) != len(frame_paths):
        raise ValueError("Repeated image path")
    brackets = [bracket(imu_times, t) for t in candidate_times]
    inside = [b for b in brackets if b is not None]
    # These thresholds flag timing anomalies only, not a calibration pass.
    plausible = (len(inside) >= len(frames) - 2
                 and max(offsets) - min(offsets) < 1
                 and min(ages) >= -1 and max(ages) <= 300
                 and all(b[0] <= 30 for b in inside))
    gyro = {axis: stats([r["gyro_" + axis] for r in imu]) for axis in "xyz"}
    accel = stats([math.sqrt(sum(r["accel_" + axis]**2 for axis in "xyz")) for r in imu])
    yaw = sum((a["gyro_z"] + b["gyro_z"]) / 2 * (b["timestamp"] - a["timestamp"])
              for a, b in zip(imu, imu[1:]))
    pairs = []
    # Sample across the run; deliberately avoid all-pairs quadratic workload.
    stride = max(1, (len(frames) - 1) // max_pairs)
    for i in range(0, len(frames) - 1, stride):
        if len(pairs) >= max_pairs:
            break
        j = min(i + stride, len(frames) - 1)
        start = time.perf_counter()
        result = estimate(frame_paths[i], frame_paths[j], path / "camera_intrinsics.json")
        pairs.append({"first": i, "second": j, "status": result["status"],
                      "reason": result.get("reason"), "matches": result.get("matches"),
                      "inliers": result.get("inliers"),
                      "elapsed_ms": round((time.perf_counter() - start) * 1000, 2)})
    return {"status": "TIMING_PLAUSIBLE_NOT_CALIBRATED" if plausible else "TIMING_REVIEW_REQUIRED",
            "camera": camera_rates, "imu": imu_rates,
            "candidate_clock_offset_ms": stats(offsets),
            "candidate_frame_age_at_delivery_ms": stats(ages),
            "frames_bracketed_by_imu": len(inside),
            "frames_outside_imu_range": len(frames) - len(inside),
            "imu_bracket_width_ms": stats([b[0] for b in inside]),
            "nearest_imu_sample_ms": stats([b[1] for b in inside]),
            "scaler_crops": sorted({str(f.get("scaler_crop")) for f in frames}),
            "gyro_dps": gyro, "accel_magnitude_g": accel, "relative_z_integral_deg": round(yaw, 4),
            "visual_pair_status": dict(Counter(p["status"] for p in pairs)),
            "visual_pairs": pairs, "clock_alignment_validated": False, "metric_pose": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--max-pairs", type=int, default=8)
    a = p.parse_args()
    if not 1 <= a.max_pairs <= 30:
        p.error("Choose 1–30 diagnostic pairs")
    print(json.dumps(audit(a.folder, a.max_pairs), indent=2))
    print("Offline audit only. No hardware initialized.")


if __name__ == "__main__":
    main()
