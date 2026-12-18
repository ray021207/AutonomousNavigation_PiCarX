
import math
from pathlib import Path

import onnxruntime as ort

from src.perception.vision import Match
from src.perception.owlv2_onnx import OwlV2ONNX
from src.perception.owlv2_detect import postprocess


class OwlV2Matcher:
    """
    Search recorded images with a reusable
    open-vocabulary ONNX model.

    Matching scores are candidate evidence,
    not verified physical object locations.
    """

    def __init__(self, model_dir, threshold=0.10):

        if not math.isfinite(threshold) or not 0 <= threshold <= 1:
            raise ValueError("Threshold must be between 0 and 1")

        self.model_dir = Path(model_dir)
        self.threshold = threshold

        # Initialize image and text preprocessing.
        self.processor = OwlV2ONNX(self.model_dir)

        # Load the vision model only once.
        self.session = ort.InferenceSession(
            str(self.model_dir / "model_quantized.onnx"),
            providers=["CPUExecutionProvider"]
        )

    def detect(self, image_path, queries):

        if isinstance(queries, str):
            raise TypeError("Provide a sequence of text queries")

        queries = list(queries)

        # Prepare image and dynamically supplied descriptions.
        image, inputs = self.processor.prepare_inputs(
            image_path,
            queries
        )

        # Run inference using the existing model session.
        logits, boxes = self.session.run(
            ["logits", "pred_boxes"],
            inputs
        )

        return postprocess(
            logits,
            boxes,
            queries,
            image.size,
            threshold=self.threshold
        )

    def match(self, image_path, queries):

        detections = self.detect(image_path, queries)

        best_scores = {}

        # Retain the best candidate score for each query.
        for detection in detections:

            label = detection["label"]
            score = float(detection["score"])

            if label not in best_scores:
                best_scores[label] = score

            elif score > best_scores[label]:
                best_scores[label] = score

        # Return results compatible with our existing
        # semantic map's visual search interface.
        matches = [
            Match(query=label, similarity=score)
            for label, score in best_scores.items()
        ]

        return sorted(
            matches,
            key=lambda match: match.similarity,
            reverse=True
        )
