
import argparse
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import ImageDraw, ImageFont

from src.perception.owlv2_onnx import OwlV2ONNX


def intersection_over_union(box_a, box_b):
    x1 = max(box_a[0], box_b[0])
    y1 = max(box_a[1], box_b[1])
    x2 = min(box_a[2], box_b[2])
    y2 = min(box_a[3], box_b[3])

    intersection = (
        max(0, x2 - x1) * max(0, y2 - y1)
    )

    area_a = (
        (box_a[2] - box_a[0]) *
        (box_a[3] - box_a[1])
    )

    area_b = (
        (box_b[2] - box_b[0]) *
        (box_b[3] - box_b[1])
    )

    union = area_a + area_b - intersection

    return intersection / union if union > 0 else 0.0


def convert_box(box, image_size):
    width, height = image_size
    side = max(width, height)

    # Convert normalized center-format box to image coordinates.
    cx, cy, bw, bh = np.asarray(box, dtype=float) * side

    x1 = max(0, cx - bw / 2)
    y1 = max(0, cy - bh / 2)
    x2 = min(width, cx + bw / 2)
    y2 = min(height, cy + bh / 2)

    if x2 <= x1 or y2 <= y1:
        return None

    return (x1, y1, x2, y2)


def postprocess(
    logits,
    boxes,
    queries,
    image_size,
    threshold=0.10,
    iou_threshold=0.45,
    max_per_query=3
):
    scores = 1 / (
        1 + np.exp(-np.clip(logits[0], -80, 80))
    )

    detections = []

    for query_index, query in enumerate(queries):

        query_scores = scores[:, query_index]
        ranked_indices = np.argsort(-query_scores)

        accepted = []

        for index in ranked_indices:

            score = float(query_scores[index])

            if not np.isfinite(score):
                continue

            if score < threshold:
                break

            if not np.all(np.isfinite(boxes[0, index])):
                continue

            box = convert_box(
                boxes[0, index],
                image_size
            )

            if box is None:
                continue

            # Suppress overlapping duplicate detections.
            duplicate = any(
                intersection_over_union(
                    box, existing["box"]
                ) > iou_threshold
                for existing in accepted
            )

            if duplicate:
                continue

            detection = {
                "label": query,
                "score": score,
                "box": box
            }

            accepted.append(detection)

            if len(accepted) >= max_per_query:
                break

        detections.extend(accepted)

    return sorted(
        detections,
        key=lambda item: item["score"],
        reverse=True
    )


def draw_detections(image, detections, output_path):
    result = image.copy()

    # Resize visualization for easier viewing.
    original_width, original_height = result.size
    result.thumbnail((1600, 1200))

    scale_x = result.width / original_width
    scale_y = result.height / original_height

    draw = ImageDraw.Draw(result)
    font = ImageFont.load_default(size=20)

    colors = [
        "#31D158",
        "#FF9F0A",
        "#64D2FF",
        "#FF375F",
        "#BF5AF2"
    ]

    label_colors = {}

    for detection in detections:

        label = detection["label"]
        score = detection["score"]

        if label not in label_colors:
            label_colors[label] = colors[
                len(label_colors) % len(colors)
            ]

        color = label_colors[label]

        x1, y1, x2, y2 = detection["box"]

        box = (
            x1 * scale_x,
            y1 * scale_y,
            min(result.width - 1, x2 * scale_x),
            min(result.height - 1, y2 * scale_y)
        )

        draw.rectangle(box, outline=color, width=4)

        text = f"{label}: {score:.3f}"

        draw.text(
            (box[0] + 4, max(0, box[1] - 25)),
            text,
            fill=color,
            font=font,
            stroke_width=2,
            stroke_fill="black"
        )

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    result.save(output_path)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--image", required=True)
    parser.add_argument("--queries", nargs="+", required=True)
    parser.add_argument("--threshold", type=float, default=0.10)
    parser.add_argument(
        "--output",
        default="local_data/detections.jpg"
    )

    args = parser.parse_args()

    if not 0 <= args.threshold <= 1:
        parser.error("Threshold must be between 0 and 1")

    if Path(args.image).resolve() == Path(args.output).resolve():
        parser.error("Output must not overwrite the original image")

    model = OwlV2ONNX("models/owlv2")

    image, inputs = model.prepare_inputs(
        args.image,
        args.queries
    )

    session = ort.InferenceSession(
        "models/owlv2/model_quantized.onnx",
        providers=["CPUExecutionProvider"]
    )

    start = time.perf_counter()

    logits, boxes = session.run(
        ["logits", "pred_boxes"],
        inputs
    )

    elapsed = time.perf_counter() - start

    detections = postprocess(
        logits,
        boxes,
        args.queries,
        image.size,
        threshold=args.threshold
    )

    print(f"Inference time: {elapsed:.2f}s")
    print(f"Detections: {len(detections)}")

    for detection in detections:
        print(
            f'{detection["label"]}: '
            f'{detection["score"]:.4f}'
        )

    draw_detections(
        image,
        detections,
        args.output
    )

    print(f"Result saved to: {args.output}")


if __name__ == "__main__":
    main()
