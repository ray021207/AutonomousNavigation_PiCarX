
import argparse
import re
import time
from pathlib import Path

import onnxruntime as ort

from src.voice.listener import listen_once
from src.voice.speech import WhisperCLI
from src.perception.owlv2_onnx import OwlV2ONNX
from src.perception.owlv2_detect import (
    postprocess,
    draw_detections
)


def destination_to_query(destination):
    """
    Remove leading possessive words that do not
    describe the visual appearance of an object.
    """

    query = re.sub(
        r"^(my|our|your)\s+",
        "",
        destination.strip(),
        flags=re.IGNORECASE
    )

    return query.strip()


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--executable", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--device", type=int)
    parser.add_argument("--seconds", type=float, default=5)

    parser.add_argument(
        "--threshold",
        type=float,
        default=0.10
    )

    parser.add_argument(
        "--output",
        default="local_data/voice_detection.jpg"
    )

    args = parser.parse_args()

    if not 0 <= args.threshold <= 1:
        parser.error("Threshold must be between 0 and 1")

    if not Path(args.image).is_file():
        parser.error("Input image not found")

    if Path(args.image).resolve() == Path(args.output).resolve():
        parser.error("Output must not overwrite the input image")

    # Initialize local speech recognition.
    recognizer = WhisperCLI(
        args.executable,
        args.model
    )

    # Wait for explicit permission to record.
    input("Press Enter when ready to speak...")

    goal = listen_once(
        recognizer,
        args.seconds,
        args.device
    )

    if goal is None:
        print("Command not understood.")
        print("No movement dispatched.")
        return

    print("\nNavigation goal:", goal)

    # Convert the spoken destination into a visual query.
    query = destination_to_query(goal.destination)

    if not query:
        print("No valid visual description provided.")
        return

    print("Visual query:", query)

    # Prepare image and dynamic text inputs.
    vision = OwlV2ONNX("models/owlv2")

    image, inputs = vision.prepare_inputs(
        args.image,
        [query]
    )

    # Initialize the vision model.
    print("Loading computer vision model...")

    session = ort.InferenceSession(
        "models/owlv2/model_quantized.onnx",
        providers=["CPUExecutionProvider"]
    )

    # Run local computer vision inference.
    print("Searching image...")

    start = time.perf_counter()

    logits, boxes = session.run(
        ["logits", "pred_boxes"],
        inputs
    )

    elapsed = time.perf_counter() - start

    # Extract candidate object locations.
    detections = postprocess(
        logits,
        boxes,
        [query],
        image.size,
        threshold=args.threshold
    )

    print(f"\nInference time: {elapsed:.2f}s")
    print(f"Candidate objects: {len(detections)}")

    if not detections:
        print("No candidate matched the current threshold.")

    else:
        for detection in detections:
            print(
                f'{detection["label"]}: '
                f'{detection["score"]:.4f}'
            )

            print("Bounding box:", detection["box"])

        print("Candidates require verification.")

    # Save results for visual inspection.
    draw_detections(
        image,
        detections,
        args.output
    )

    print("Annotated image:", args.output)

    print("No movement dispatched.")


if __name__ == "__main__":
    main()
