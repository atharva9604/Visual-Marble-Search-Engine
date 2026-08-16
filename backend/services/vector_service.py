from __future__ import annotations

from pathlib import Path

import faiss
import numpy as np


class IndexNotFoundError(RuntimeError):
    pass


class VectorService:
    """Local FAISS IndexFlatIP wrapper for cosine similarity search."""

    def __init__(self, index_path: Path) -> None:
        self.index_path = index_path
        self.index: faiss.Index | None = None

    def create(self, dimension: int) -> None:
        self.index = faiss.IndexFlatIP(dimension)

    def add(self, embeddings: np.ndarray) -> None:
        if self.index is None:
            raise RuntimeError("FAISS index has not been created.")
        vectors = np.ascontiguousarray(embeddings.astype("float32"))
        self.index.add(vectors)

    def save(self) -> None:
        if self.index is None:
            raise RuntimeError("FAISS index has not been created.")
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(self.index_path))

    def load(self) -> None:
        if not self.index_path.exists():
            raise IndexNotFoundError(
                "Inventory index is missing. Run `python backend/scripts/index_inventory.py` first."
            )
        self.index = faiss.read_index(str(self.index_path))

    def search(self, embedding: np.ndarray, top_k: int = 5) -> tuple[np.ndarray, np.ndarray]:
        if self.index is None:
            self.load()
        assert self.index is not None
        if self.index.ntotal == 0:
            return np.empty((0,), dtype=np.float32), np.empty((0,), dtype=np.int64)
        query = np.ascontiguousarray(embedding.reshape(1, -1).astype("float32"))
        scores, ids = self.index.search(query, min(top_k, self.index.ntotal))
        return scores[0], ids[0]
