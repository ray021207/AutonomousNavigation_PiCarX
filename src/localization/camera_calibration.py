
"""Camera intrinsic calibration for IRIS."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


CHECKERBOARD = (8, 6)
EXPECTED_RESOLUTION = (1296, 972)
MIN_CALIBRATION_IMAGES = 10


def collect_calibration_points(image_folder):

    image_folder = Path(image_folder)
    images = sorted(image_folder.glob("calib_*.jpg"))

    accepted = []
    rejected = []

    for path in images:

        image = cv2.imread(
            str(path),
            cv2.IMREAD_GRAYSCALE
        )

        if image is None:
            rejected.append(path)
            print(f"{path.name}: REJECTED - Cannot read image")
            continue

        height, width = image.shape

        if (width, height) != EXPECTED_RESOLUTION:
            rejected.append(path)
            print(f"{path.name}: REJECTED - Incorrect resolution")
            continue

        found, corners = cv2.findChessboardCornersSB(
            image,
            CHECKERBOARD
        )

        expected_corners = CHECKERBOARD[0] * CHECKERBOARD[1]

        if found and len(corners) == expected_corners:

            accepted.append((path, corners))

            print(
                f"{path.name}: PASS - "
                f"{expected_corners} corners detected"
            )

        else:
            rejected.append(path)
            print(f"{path.name}: REJECTED - Pattern not detected")

    print("\n========== CALIBRATION DATASET ==========")
    print(f"Total images: {len(images)}")
    print(f"Accepted images: {len(accepted)}")
    print(f"Rejected images: {len(rejected)}")

    if images:
        success_rate = len(accepted) / len(images) * 100
        print(f"Detection success rate: {success_rate:.2f}%")

    return accepted, rejected


def calibrate_camera(accepted):

    if len(accepted) < MIN_CALIBRATION_IMAGES:
        raise ValueError(
            f"Insufficient calibration images. "
            f"At least {MIN_CALIBRATION_IMAGES} are required."
        )

    cols, rows = CHECKERBOARD

    # Generate planar checkerboard coordinates.
    # Coordinates are expressed in checkerboard-square units.
    object_points = np.zeros(
        (rows * cols, 3),
        dtype=np.float32
    )

    object_points[:, :2] = np.mgrid[
        0:cols, 0:rows
    ].T.reshape(-1, 2)

    all_object_points = [
        object_points.copy()
        for _ in accepted
    ]

    all_image_points = [
        corners
        for _, corners in accepted
    ]

    # Estimate intrinsics, distortion and per-view poses.
    rms, camera_matrix, distortion, rvecs, tvecs = (
        cv2.calibrateCamera(
            all_object_points,
            all_image_points,
            EXPECTED_RESOLUTION,
            None,
            None
        )
    )

    if not (
        np.isfinite(rms)
        and np.isfinite(camera_matrix).all()
        and np.isfinite(distortion).all()
        and camera_matrix[0, 0] > 0
        and camera_matrix[1, 1] > 0
    ):
        raise ValueError("Invalid calibration parameters")

    print("\n========== CAMERA CALIBRATION ==========")

    print("\nCamera intrinsic matrix:")
    print(camera_matrix)

    print("\nDistortion coefficients:")
    print(distortion.ravel())

    print(f"\nOverall RMS error: {rms:.4f} pixels")

    print("\n========== PER-IMAGE ERRORS ==========")

    errors = {}

    for i, (path, corners) in enumerate(accepted):

        projected, _ = cv2.projectPoints(
            all_object_points[i],
            rvecs[i],
            tvecs[i],
            camera_matrix,
            distortion
        )

        residuals = (
            corners.reshape(-1, 2)
            - projected.reshape(-1, 2)
        )

        error = np.sqrt(
            np.mean(
                np.sum(residuals ** 2, axis=1)
            )
        )

        errors[path.name] = float(error)

        print(f"{path.name}: {error:.4f} pixels")

    print(
        f"\nLowest image RMS: "
        f"{min(errors.values()):.4f}"
    )

    print(
        f"Highest image RMS: "
        f"{max(errors.values()):.4f}"
    )

    return camera_matrix, distortion, rms, errors


def save_calibration(
    image_folder,
    camera_matrix,
    distortion,
    rms,
    errors,
    accepted,
    rejected
):

    calibration_data = {
        "camera": "OV5647",
        "status": "pending_validation",
        "opencv_version": cv2.__version__,
        "image_width": EXPECTED_RESOLUTION[0],
        "image_height": EXPECTED_RESOLUTION[1],
        "checkerboard": list(CHECKERBOARD),
        "object_point_units": "checkerboard_squares",
        "camera_model": "pinhole",
        "camera_matrix": camera_matrix.tolist(),
        "distortion_coefficients": distortion.ravel().tolist(),
        "distortion_coefficient_order": [
            "k1", "k2", "p1", "p2", "k3"
        ],
        "rms_reprojection_error": float(rms),
        "total_images": len(accepted) + len(rejected),
        "accepted_images": len(accepted),
        "rejected_images": len(rejected),
        "accepted_filenames": [
            path.name for path, _ in accepted
        ],
        "rejected_filenames": [
            path.name for path in rejected
        ],
        "per_image_rms_errors": errors
    }

    output_path = (
        Path(image_folder) / "camera_intrinsics.json"
    )

    with open(output_path, "w", encoding="utf-8") as file:

        json.dump(
            calibration_data,
            file,
            indent=4,
            allow_nan=False
        )

    print("\n========== CALIBRATION SAVED ==========")
    print(f"Calibration saved to: {output_path}")
    print("Status: Pending independent validation")

    return output_path


def main():

    parser = argparse.ArgumentParser(
        description="Calibrate IRIS camera using checkerboard images."
    )

    parser.add_argument(
        "image_folder",
        type=Path,
        help="Directory containing calibration photographs"
    )

    args = parser.parse_args()

    accepted, rejected = collect_calibration_points(
        args.image_folder
    )

    camera_matrix, distortion, rms, errors = calibrate_camera(
        accepted
    )

    save_calibration(
        args.image_folder,
        camera_matrix,
        distortion,
        rms,
        errors,
        accepted,
        rejected
    )


if __name__ == "__main__":
    main()
