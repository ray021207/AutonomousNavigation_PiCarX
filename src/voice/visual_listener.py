
import argparse
import re
import time
from pathlib import Path

from PIL import Image, ImageOps

from src.voice.listener import listen_once
from src.voice.speech import WhisperCLI
from src.perception.owlv2_matcher import OwlV2Matcher
from src.perception.owlv2_detect import draw_detections
from src.mapping.semantic_map import SemanticMap
from src.mapping.visual_search import rank_views


def destination_to_query(destination):

    query = re.sub(
        r"^(my|our|your)\s+",
        "",
        destination.strip(),
        flags=re.IGNORECASE
    )

    return query.strip()


def search_image(matcher, image_path, query, output_path):

    print("Searching image...")

    start = time.perf_counter()

    detections = matcher.detect(
        image_path,
        [query]
    )

    elapsed = time.perf_counter() - start

    print(f"Inference time: {elapsed:.2f}s")
    print(f"Candidate objects: {len(detections)}")

    if not detections:
        print("No candidate matched the current threshold.")

    for detection in detections:
        print(
            f'{detection["label"]}: '
            f'{detection["score"]:.4f}'
        )

        print("Bounding box:", detection["box"])

    with Image.open(image_path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")

    draw_detections(
        image,
        detections,
        output_path
    )

    print("Annotated image:", output_path)


def search_map(matcher, map_path, query):

    map_path = Path(map_path)

    graph = SemanticMap.load(map_path)

    print("\nRegistered viewpoints:", len(graph.nodes))

    known_labels = graph.match(query)

    if known_labels:
        print("Recorded semantic label matches:", known_labels)

    print("Searching recorded viewpoints...")

    start = time.perf_counter()

    results = rank_views(
        graph,
        map_path.parent,
        query,
        matcher
    )

    elapsed = time.perf_counter() - start

    print(f"\nSearch time: {elapsed:.2f}s")

    if not results:
        print("No visual candidates matched.")
        print("Additional observations may be required.")
        return

    for index, result in enumerate(results, start=1):

        print(f"\nRank: {index}")
        print("Viewpoint:", result.viewpoint)
        print("Image:", result.image)
        print(f"Matching score: {result.similarity:.4f}")

    print(
        "\nSuggested viewpoint for verification:",
        results[0].viewpoint
    )

    print("This is not a verified navigation destination.")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--executable", required=True)
    parser.add_argument("--model", required=True)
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

    # Select exactly one visual search mode.
    source = parser.add_mutually_exclusive_group(required=True)

    source.add_argument("--image")
    source.add_argument("--map")

    args = parser.parse_args()

    if not 0 <= args.threshold <= 1:
        parser.error("Threshold must be between 0 and 1")

    if args.image:
        if not Path(args.image).is_file():
            parser.error("Input image not found")

        if Path(args.image).resolve() == Path(args.output).resolve():
            parser.error("Output must not overwrite the input image")

    if args.map and not Path(args.map).is_file():
        parser.error("Semantic map not found")

    recognizer = WhisperCLI(
        args.executable,
        args.model
    )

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

    query = destination_to_query(goal.destination)

    if not query:
        print("No valid visual description provided.")
        return

    print("Visual query:", query)

    print("Loading computer vision model...")

    matcher = OwlV2Matcher(
        "models/owlv2",
        threshold=args.threshold
    )

    if args.image:

        search_image(
            matcher,
            args.image,
            query,
            args.output
        )

    elif args.map:

        search_map(
            matcher,
            args.map,
            query
        )

    print("\nNo movement dispatched.")


if __name__ == "__main__":
    main()
