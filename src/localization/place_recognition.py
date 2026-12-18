"""Visual keyframe matching experiment; candidate ranking, not metric pose."""
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class KeyframeCandidate:
    viewpoint: str
    image: str
    inliers: int
    inlier_fraction: float


def rank_keyframes(semantic_map, map_directory, current_image):
    # Optional dependency, deliberately not imported by the core tests.
    import cv2
    import numpy as np
    root = Path(map_directory).resolve()
    orb = cv2.ORB_create(nfeatures=1500)
    matcher = cv2.BFMatcher(cv2.NORM_HAMMING)

    def describe(path):
        image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(f"Cannot read image: {path}")
        return orb.detectAndCompute(image, None)

    query_kp, query_desc = describe(current_image)
    if query_desc is None or len(query_desc) < 4:
        return ()
    results = []
    for node in semantic_map.nodes.values():
        best = None
        for relative in node.images:
            path = (root / relative).resolve()
            if not path.is_relative_to(root):
                raise ValueError("Image path escapes map directory")
            kp, desc = describe(path)
            if desc is None or len(desc) < 4:
                continue
            pairs = matcher.knnMatch(query_desc, desc, k=2)
            good = [pair[0] for pair in pairs
                    if len(pair) == 2 and pair[0].distance < 0.75 * pair[1].distance]
            if len(good) < 8:
                continue
            source = np.float32([query_kp[m.queryIdx].pt for m in good])
            target = np.float32([kp[m.trainIdx].pt for m in good])
            _, mask = cv2.findHomography(source, target, cv2.RANSAC, 5.0)
            if mask is None:
                continue
            count = int(mask.sum())
            if count < 8:
                continue
            item = KeyframeCandidate(node.id, relative, count, count / len(good))
            if best is None or (item.inliers, item.inlier_fraction) > (best.inliers, best.inlier_fraction):
                best = item
        if best is not None:
            results.append(best)
    return tuple(sorted(results, key=lambda c: (-c.inliers, -c.inlier_fraction, c.viewpoint)))


if __name__ == "__main__":
    import argparse
    from src.mapping.semantic_map import SemanticMap
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map", type=Path)
    parser.add_argument("current_image", type=Path)
    args = parser.parse_args()
    for candidate in rank_keyframes(SemanticMap.load(args.map),
                                    args.map.parent, args.current_image):
        print(candidate)
    print("Candidates only; a geometric match is not proof of current pose.")
