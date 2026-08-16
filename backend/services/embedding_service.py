from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np
import torch
from PIL import Image, ImageOps
from transformers import AutoImageProcessor, AutoModel


class EmbeddingService:
    """Loads DINOv2 once and creates L2-normalized image embeddings."""

    MODEL_NAME = "facebook/dinov2-small"

    def __init__(self) -> None:
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.cache_dir = Path(__file__).resolve().parents[2] / "data" / "model_cache"
        self.processor: AutoImageProcessor | None = None
        self.model: AutoModel | None = None

    def load(self) -> None:
        if self.model is not None:
            return
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.processor = AutoImageProcessor.from_pretrained(self.MODEL_NAME, cache_dir=self.cache_dir)
        self.model = AutoModel.from_pretrained(self.MODEL_NAME, cache_dir=self.cache_dir).to(self.device)
        self.model.eval()

    @staticmethod
    def _open_image(image: Image.Image | Path) -> Image.Image:
        if isinstance(image, Path):
            with Image.open(image) as opened:
                return ImageOps.exif_transpose(opened).convert("RGB").copy()
        return ImageOps.exif_transpose(image).convert("RGB")

    def embed_images(self, images: Iterable[Image.Image | Path]) -> np.ndarray:
        image_list = [self._open_image(image) for image in images]
        if not image_list:
            return np.empty((0, 0), dtype=np.float32)
        self.load()
        assert self.processor is not None and self.model is not None
        inputs = self.processor(images=image_list, return_tensors="pt")
        inputs = {key: value.to(self.device) for key, value in inputs.items()}
        with torch.inference_mode():
            output = self.model(**inputs)
            vectors = output.last_hidden_state[:, 0, :].cpu().numpy().astype("float32")
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        return vectors / np.clip(norms, 1e-12, None)

    def embed_image(self, image: Image.Image | Path) -> np.ndarray:
        return self.embed_images([image])[0]
