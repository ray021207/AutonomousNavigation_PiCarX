"""Guided camera mapping. Record views while motors are disabled; edges explicit."""
import argparse
from pathlib import Path
from uuid import uuid4
from src.mapping.semantic_map import SemanticMap
from src.hardware.capture_image import capture_image


def teach(graph_path, node, labels, capture=capture_image):
    graph_path = Path(graph_path)
    graph = SemanticMap.load(graph_path) if graph_path.exists() else SemanticMap()
    # Validate before capturing; never overwrite an existing observation.
    relative = "views/" + uuid4().hex + ".jpg"
    graph.add_viewpoint(node, labels, [relative])
    image = graph_path.parent / relative
    capture(image)
    if not image.is_file() or image.stat().st_size == 0:
        raise RuntimeError("Capture failed")
    graph.save(graph_path)
    return image


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--map", type=Path, required=True)
    p.add_argument("--node", required=True)
    p.add_argument("--label", action="append", default=[])
    args = p.parse_args()
    if input("Robot stationary, drive disabled, view verified? Type yes: ").strip().lower() != "yes":
        raise SystemExit("Cancelled")
    print(teach(args.map, args.node, args.label))


if __name__ == "__main__":
    main()
