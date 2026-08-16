"""Run every test query against the already-indexed inventory."""
from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.services.embedding_service import EmbeddingService  # noqa: E402
from backend.services.vector_service import IndexNotFoundError, VectorService  # noqa: E402

QUERY_DIR = PROJECT_ROOT / "test_queries"
INDEX_PATH = PROJECT_ROOT / "data" / "faiss_index" / "marble_inventory.index"
METADATA_PATH = PROJECT_ROOT / "data" / "metadata.json"
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def main() -> int:
    queries = sorted(path for path in QUERY_DIR.rglob("*") if path.suffix.lower() in SUPPORTED_EXTENSIONS)
    if not queries:
        print("No test images found in test_queries/.")
        return 1
    try:
        metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
        vectors = VectorService(INDEX_PATH)
        vectors.load()
    except (FileNotFoundError, IndexNotFoundError) as exc:
        print(f"{exc}\nRun `python backend/scripts/index_inventory.py` first.")
        return 1
    embedder = EmbeddingService()
    for query in queries:
        print(f"\nQuery: {query.relative_to(QUERY_DIR).as_posix()}\n\nTop Matches:")
        try:
            scores, ids = vectors.search(embedder.embed_image(query), top_k=5)
        except Exception as exc:
            print(f"  Skipped unreadable query: {exc}")
            continue
        for rank, (score, vector_id) in enumerate(zip(scores, ids, strict=True), start=1):
            item = metadata[str(int(vector_id))]
            print(f"\n{rank}. {item['filename']}\n   Similarity: {score * 100:.1f}%\n   Category: {item['category']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
