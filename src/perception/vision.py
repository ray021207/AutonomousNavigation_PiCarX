"""Opt-in local models for arbitrary text queries against saved images.

Models load only from local directories. No hardware, network access or
automatic model download is required by the core software.
"""
from dataclasses import dataclass
from pathlib import Path
import math


@dataclass(frozen=True)
class Match:
    query: str
    similarity: float


@dataclass(frozen=True)
class Detection:
    label: str
    score: float
    box_xyxy: tuple[float, float, float, float]


def _queries(queries):
    if isinstance(queries, str):
        raise TypeError("Supply an iterable of query strings")
    result = tuple(dict.fromkeys(q.strip() for q in queries
                                if isinstance(q, str) and q.strip()))
    if not result:
        raise ValueError("At least one text query is required")
    return result


class ClipMatcher:
    """Compare text to full camera frames; scores are not probabilities."""

    def __init__(self, model_dir):
        import torch
        from transformers import AutoProcessor, CLIPModel
        if not Path(model_dir).is_dir():
            raise FileNotFoundError(model_dir)
        self.torch = torch
        self.processor = AutoProcessor.from_pretrained(
            str(model_dir), local_files_only=True)
        self.model = CLIPModel.from_pretrained(
            str(model_dir), local_files_only=True).eval()

    def match(self, image_path, queries):
        from PIL import Image
        queries = _queries(queries)
        with Image.open(image_path) as source:
            image = source.convert("RGB")
        inputs = self.processor(
            text=[f"a photo of {q}" for q in queries], images=image,
            return_tensors="pt", padding=True, truncation=True,
        )
        with self.torch.inference_mode():
            result = self.model(**inputs)
            image_features = self.torch.nn.functional.normalize(result.image_embeds, dim=-1)
            text_features = self.torch.nn.functional.normalize(result.text_embeds, dim=-1)
            scores = (image_features @ text_features.T)[0].tolist()
        return sorted((Match(q, float(score)) for q, score in zip(queries, scores)
                       if math.isfinite(score)),
                      key=lambda match: match.similarity, reverse=True)


class OwlDetector:
    """Open-vocabulary bounding-box detections; not distance estimates."""

    def __init__(self, model_dir):
        import torch
        from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection
        if not Path(model_dir).is_dir():
            raise FileNotFoundError(model_dir)
        self.torch = torch
        self.processor = AutoProcessor.from_pretrained(
            str(model_dir), local_files_only=True)
        self.model = AutoModelForZeroShotObjectDetection.from_pretrained(
            str(model_dir), local_files_only=True).eval()

    def detect(self, image_path, queries, threshold=0.3):
        from PIL import Image
        queries = _queries(queries)
        if not math.isfinite(threshold) or not 0 <= threshold <= 1:
            raise ValueError("Invalid score threshold")
        with Image.open(image_path) as source:
            image = source.convert("RGB")
        labels = [list(queries)]
        inputs = self.processor(text=labels, images=image, return_tensors="pt")
        with self.torch.inference_mode():
            outputs = self.model(**inputs)
        result = self.processor.post_process_grounded_object_detection(
            outputs, threshold=threshold,
            target_sizes=[(image.height, image.width)], text_labels=labels,
        )[0]
        detections = []
        for label, score, box in zip(result["text_labels"], result["scores"],
                                     result["boxes"]):
            values = tuple(map(float, box.tolist()))
            score = float(score)
            if len(values) == 4 and math.isfinite(score) and all(map(math.isfinite, values)):
                detections.append(Detection(str(label), score, values))
        return sorted(detections, key=lambda d: d.score, reverse=True)


class SceneCaptioner:
    """Generate a free-text description. Captions remain unverified evidence."""

    def __init__(self, model_dir):
        import torch
        from transformers import BlipProcessor, BlipForConditionalGeneration
        if not Path(model_dir).is_dir():
            raise FileNotFoundError(model_dir)
        self.torch = torch
        self.processor = BlipProcessor.from_pretrained(
            str(model_dir), local_files_only=True)
        self.model = BlipForConditionalGeneration.from_pretrained(
            str(model_dir), local_files_only=True).eval()

    def describe(self, image_path):
        from PIL import Image
        with Image.open(image_path) as source:
            image = source.convert("RGB")
        inputs = self.processor(images=image, return_tensors="pt")
        with self.torch.inference_mode():
            output = self.model.generate(**inputs, max_new_tokens=40)
        return self.processor.decode(output[0], skip_special_tokens=True).strip()


def main():
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("match", "detect", "caption"))
    p.add_argument("image")
    p.add_argument("--model", required=True, help="Local model directory")
    p.add_argument("--query", action="append", default=[])
    args = p.parse_args()
    if args.mode == "match":
        result = ClipMatcher(args.model).match(args.image, args.query)
    elif args.mode == "detect":
        result = OwlDetector(args.model).detect(args.image, args.query)
    else:
        result = [SceneCaptioner(args.model).describe(args.image)]
    for item in result:
        print(item)
    print("Candidate evidence only; no movement dispatched.")


if __name__ == "__main__":
    main()
