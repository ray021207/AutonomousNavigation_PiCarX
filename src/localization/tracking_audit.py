"""Offline adjacent-frame visual tracking audit; never produces a pose."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
from statistics import median
from time import perf_counter


def track_pair(first, second):
    import cv2
    import numpy as np
    if first.shape != second.shape or first.ndim != 2:
        raise ValueError("Expected matching grayscale images")
    p = cv2.goodFeaturesToTrack(first, maxCorners=800, qualityLevel=.01,
                                minDistance=8, blockSize=7)
    if p is None:
        return {"detected": 0, "tracked": 0, "median_displacement_px": None}
    args = dict(winSize=(31, 31), maxLevel=4,
                criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, .01))
    q, status, _ = cv2.calcOpticalFlowPyrLK(first, second, p, None, **args)
    if q is None or status is None:
        return {"detected": len(p), "tracked": 0, "median_displacement_px": None}
    good = status.ravel().astype(bool) & np.isfinite(q).all(axis=(1, 2))
    p, q = p[good], q[good]
    detected = len(good)
    if not len(p):
        return {"detected": detected, "tracked": 0, "median_displacement_px": None}
    back, status, _ = cv2.calcOpticalFlowPyrLK(second, first, q, None, **args)
    if back is None or status is None:
        return {"detected": detected, "tracked": 0, "median_displacement_px": None}
    xy = q.reshape(-1, 2)
    h, w = second.shape
    keep = (status.ravel().astype(bool)
            & (np.linalg.norm((p - back).reshape(-1, 2), axis=1) <= 1.5)
            & np.isfinite(xy).all(axis=1)
            & (xy[:, 0] >= 0) & (xy[:, 0] < w)
            & (xy[:, 1] >= 0) & (xy[:, 1] < h))
    displacement = np.linalg.norm((q[keep] - p[keep]).reshape(-1, 2), axis=1)
    return {"detected": detected, "tracked": int(keep.sum()),
            "median_displacement_px": float(np.median(displacement)) if len(displacement) else None}


def phase_summary(records):
    groups = defaultdict(list)
    for row in records:
        groups[row["phase"]].append(row)
    result = {}
    for phase, rows in groups.items():
        moves = [r["median_displacement_px"] for r in rows
                 if r["median_displacement_px"] is not None]
        result[phase] = {"pairs": len(rows),
                         "median_tracks": median([r["tracked"] for r in rows]),
                         "low_track_pairs": sum(r["tracked"] < 30 for r in rows),
                         "median_displacement_px": round(median(moves), 3) if moves else None,
                         "max_displacement_px": round(max(moves), 3) if moves else None}
    return result


def run(folder):
    import cv2
    import numpy as np
    folder = Path(folder).resolve()
    summary = json.loads((folder / "summary.json").read_text())
    if summary.get("status") != "RECORDED_NOT_FUSED":
        raise ValueError("Recording incomplete")
    with (folder / "frames.jsonl").open() as f:
        frames = [json.loads(line) for line in f]
    if len(frames) != summary["camera"]["count"] or not 2 <= len(frames) <= 650:
        raise ValueError("Invalid frame count")
    cv2.setNumThreads(2)
    records, quality = [], []
    previous = None
    start = perf_counter()
    for i, frame in enumerate(frames):
        path = (folder / frame["image"]).resolve()
        if not path.is_relative_to(folder / "frames"):
            raise ValueError("Invalid frame path")
        img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if img is None or img.shape != (972, 1296):
            raise ValueError(f"Missing or wrong-size frame {i}")
        phase = frame.get("cue_phase_at_request", "UNKNOWN")
        quality.append({"frame": i, "phase": phase,
                        "laplacian_variance": round(float(cv2.Laplacian(img, cv2.CV_64F).var()), 2),
                        "mean_gray": round(float(np.mean(img)), 2),
                        "exposure_us": frame.get("exposure_us")})
        if previous is not None:
            pair = track_pair(previous, img)
            pair.update({"first": i-1, "second": i, "phase": phase})
            records.append(pair)
        previous = img
    # Absolute sharpness values are scene dependent, not a calibrated blur test.
    return {"status": "TRACKING_DIAGNOSTIC_ONLY", "pairs": len(records),
            "low_track_pairs": sum(r["tracked"] < 30 for r in records),
            "phase_summary": phase_summary(records),
            "worst_track_pairs": sorted(records, key=lambda r: r["tracked"])[:12],
            "lowest_relative_sharpness_frames": sorted(quality, key=lambda r: r["laplacian_variance"])[:10],
            "median_laplacian_variance": median([q["laplacian_variance"] for q in quality]),
            "elapsed_s": round(perf_counter()-start, 3),
            "metric_pose": False, "hardware_initialized": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder")
    a = p.parse_args()
    print(json.dumps(run(a.folder), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
