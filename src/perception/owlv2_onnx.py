
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from tokenizers import Tokenizer, Padding


class OwlV2ONNX:

    def __init__(self, model_dir):
        self.model_dir = Path(model_dir)

        # Load image preprocessing configuration.
        with open(
            self.model_dir / "preprocessor_config.json",
            encoding="utf-8"
        ) as file:
            self.image_config = json.load(file)

        # Load text preprocessing configuration.
        with open(
            self.model_dir / "tokenizer_config.json",
            encoding="utf-8"
        ) as file:
            self.text_config = json.load(file)

        # Load and compile tokenizer for Tokenizers v1.
        self.tokenizer = Tokenizer.from_file(
            str(self.model_dir / "tokenizer.json")
        ).compile()

        self.max_length = self.text_config["model_max_length"]

        pad_token = self.text_config["pad_token"]
        pad_id = self.tokenizer.token_to_id(pad_token)

        if pad_id is None:
            raise ValueError("Tokenizer padding token not found")

        # Configure fixed-length padding.
        self.padding = Padding(
            length=self.max_length,
            pad_id=pad_id,
            pad_token=pad_token,
            direction="right"
        )

    def preprocess_image(self, image_path):
        # Open image and correct orientation.
        with Image.open(image_path) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")

        width, height = image.size
        side = max(width, height)

        # Pad to a square without stretching the original image.
        padded = Image.new(
            "RGB",
            (side, side),
            (128, 128, 128)
        )

        padded.paste(image, (0, 0))

        # Read expected dimensions from the model configuration.
        size = self.image_config["size"]

        resized = padded.resize(
            (size["width"], size["height"]),
            Image.Resampling.BILINEAR
        )

        # Convert pixels to floating-point values.
        pixels = np.asarray(resized, dtype=np.float32)

        # Rescale pixel values.
        pixels *= self.image_config["rescale_factor"]

        # Load normalization parameters.
        mean = np.asarray(
            self.image_config["image_mean"],
            dtype=np.float32
        )

        std = np.asarray(
            self.image_config["image_std"],
            dtype=np.float32
        )

        # Normalize image.
        pixels = (pixels - mean) / std

        # Convert HWC format to batched NCHW format.
        pixels = np.ascontiguousarray(
            pixels.transpose(2, 0, 1)[None, ...]
        )

        return image, pixels

    def preprocess_text(self, queries):
        # Validate user-provided object descriptions.
        if isinstance(queries, str) or not queries or any(
            not isinstance(query, str) or not query.strip()
            for query in queries
        ):
            raise ValueError("Provide a list of nonempty text queries")

        # Encode arbitrary text descriptions.
        encoded = self.tokenizer.encode_batch(
            queries,
            padding=self.padding,
            truncation=None
        )

        # Reject queries exceeding the model's token limit.
        if any(
            len(item.ids) != self.max_length
            for item in encoded
        ):
            raise ValueError(
                "A query exceeds the model's token limit. "
                "Use a shorter object description."
            )

        # Convert token IDs into ONNX-compatible arrays.
        input_ids = np.asarray(
            [item.ids for item in encoded],
            dtype=np.int64
        )

        # Convert attention masks into ONNX-compatible arrays.
        attention_mask = np.asarray(
            [item.attention_mask for item in encoded],
            dtype=np.int64
        )

        return input_ids, attention_mask

    def prepare_inputs(self, image_path, queries):
        # Prepare image input.
        image, pixels = self.preprocess_image(image_path)

        # Prepare text inputs.
        input_ids, attention_mask = self.preprocess_text(queries)

        # Combine all required ONNX model inputs.
        inputs = {
            "input_ids": input_ids,
            "pixel_values": pixels,
            "attention_mask": attention_mask
        }

        return image, inputs
