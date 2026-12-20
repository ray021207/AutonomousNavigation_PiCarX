
"""Independent camera calibration validation for IRIS."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def validate_calibration(folder):

    folder = Path(folder)

    calibration_path = folder / "camera_intrinsics.json"

    with open(calibration_path, encoding="utf-8") as file:
        calibration = json.load(file)

    camera_matrix = np.array(
        calibration["camera_matrix"],
        dtype=np.float64
    )

    distortion = np.array(
        calibration["distortion_coefficients"],
        dtype=np.float64
    )

    checkerboard = tuple(calibration["checkerboard"])

    resolution = (
        calibration["image_width"],
        calibration["image_height"]
    )

    cols, rows = checkerboard

    object_points = np.zeros(
        (rows * cols, 3),
        dtype=np.float32
    )

    object_points[:, :2] = np.mgrid[
        0:cols, 0:rows
    ].T.reshape(-1, 2)

    images = sorted(folder.glob("validation_*.jpg"))

    errors = {}
    rejected = []
    all_squared_errors = []

    print("========== INDEPENDENT VALIDATION ==========")

    print(f"Validation images: {len(images)}")

    print(
        f"Original calibration RMS: "
        f"{calibration['rms_reprojection_error']:.4f} pixels"
    )

    for path in images:

        print(f"\nProcessing: {path.name}")

        image = cv2.imread(str(path))

        if image is None:
            rejected.append(path.name)
            print("REJECTED - Cannot read image")
            continue

        height, width = image.shape[:2]

        if (width, height) != resolution:
            rejected.append(path.name)
            print("REJECTED - Incorrect resolution")
            continue

        # Correct lens distortion without recalibration.
        corrected = cv2.undistort(
            image,
            camera_matrix,
            distortion,
            None,
            camera_matrix
        )

        original_display = image.copy()
        corrected_display = corrected.copy()

        cv2.putText(
            original_display,
            "Original",
            (30, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.2,
            (255, 255, 255),
            3
        )

        cv2.putText(
            corrected_display,
            "Undistorted",
            (30, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.2,
            (255, 255, 255),
            3
        )

        comparison = cv2.hconcat([
            original_display,
            corrected_display
        ])

        output_path = (
            folder / f"comparison_{path.stem}.jpg"
        )

        if not cv2.imwrite(str(output_path), comparison):
            raise IOError(f"Cannot save {output_path}")

        print(f"Comparison saved: {output_path.name}")

        # Detect checkerboard corners in the original image.
        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        found, corners = cv2.findChessboardCornersSB(
            gray,
            checkerboard
        )

        if not found or len(corners) != rows * cols:
            rejected.append(path.name)
            print("REJECTED - Checkerboard not detected")
            continue

        # Estimate pose while keeping intrinsics fixed.
        success, rvec, tvec = cv2.solvePnP(
            object_points,
            corners,
            camera_matrix,
            distortion,
            flags=cv2.SOLVEPNP_ITERATIVE
        )

        if not success:
            rejected.append(path.name)
            print("REJECTED - Pose estimation failed")
            continue

        projected, _ = cv2.projectPoints(
            object_points,
            rvec,
            tvec,
            camera_matrix,
            distortion
        )

        residuals = (
            corners.reshape(-1, 2)
            - projected.reshape(-1, 2)
        )

        squared_errors = np.sum(
            residuals ** 2,
            axis=1
        )

        rms = float(
            np.sqrt(np.mean(squared_errors))
        )

        if not np.isfinite(rms):
            rejected.append(path.name)
            print("REJECTED - Invalid reprojection error")
            continue

        errors[path.name] = rms

        all_squared_errors.extend(
            squared_errors.tolist()
        )

        print(f"Corners detected: {len(corners)}")
        print(f"Independent RMS: {rms:.4f} pixels")

    print("\n========== VALIDATION SUMMARY ==========")

    print(f"Total images: {len(images)}")
    print(f"Successfully evaluated: {len(errors)}")
    print(f"Rejected images: {len(rejected)}")

    if errors:

        overall_rms = np.sqrt(
            np.mean(all_squared_errors)
        )

        print(
            f"Original calibration RMS: "
            f"{calibration['rms_reprojection_error']:.4f} pixels"
        )

        print(
            f"Independent validation RMS: "
            f"{overall_rms:.4f} pixels"
        )

        print(f"Lowest RMS: {min(errors.values()):.4f}")
        print(f"Highest RMS: {max(errors.values()):.4f}")

    else:
        print("No usable validation images.")

    print("\nOriginal calibration parameters unchanged.")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "folder",
        type=Path
    )

    args = parser.parse_args()

    validate_calibration(args.folder)
