from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Request, UploadFile

from backend.services.embedding_service import EmbeddingService
from backend.services.image_service import read_upload_as_image
from backend.services.vector_service import IndexNotFoundError, VectorService

router = APIRouter(prefix="/api", tags=["search"])
PROJECT_ROOT = Path(__file__).resolve().parents[2]
INDEX_PATH = PROJECT_ROOT / "data" / "faiss_index" / "marble_inventory.index"
METADATA_PATH = PROJECT_ROOT / "data" / "metadata.json"

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
if not logger.handlers:
    # Dedicated handler so threshold debug logs are visible without raising the
    # root/uvicorn log level (which would also make third-party libs noisier).
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s %(name)s %(levelname)s: %(message)s"))
    logger.addHandler(_handler)
    logger.propagate = False

# Below this cosine similarity, a Top-K candidate is considered unrelated to the
# query rather than a real match, and is dropped instead of being shown.
# See docs/similarity-threshold-change.md for how this default was chosen.
DEFAULT_SIMILARITY_THRESHOLD = 0.65
NO_MATCH_MESSAGE = "No sufficiently similar marble found in the current inventory."


def _get_similarity_threshold() -> float:
    raw_value = os.getenv("SIMILARITY_THRESHOLD", str(DEFAULT_SIMILARITY_THRESHOLD))
    try:
        return float(raw_value)
    except ValueError:
        logger.warning(
            "Invalid SIMILARITY_THRESHOLD=%r, falling back to default %.2f",
            raw_value,
            DEFAULT_SIMILARITY_THRESHOLD,
        )
        return DEFAULT_SIMILARITY_THRESHOLD


def get_embedding_service(request: Request) -> EmbeddingService:
    return request.app.state.embedding_service


@router.post("/search")
async def search(request: Request, image: UploadFile = File(...), top_k: int = 5) -> dict:
    if not 1 <= top_k <= 20:
        raise HTTPException(status_code=422, detail="top_k must be between 1 and 20.")
    query_image = await read_upload_as_image(image)
    try:
        metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
        vector_service = VectorService(INDEX_PATH)
        vector_service.load()
        embedding = get_embedding_service(request).embed_image(query_image)
        scores, ids = vector_service.search(embedding, top_k)
    except IndexNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=503,
            detail="Inventory metadata is missing. Run `python backend/scripts/index_inventory.py` first.",
        ) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="The search service is temporarily unavailable.") from exc

    candidates = []
    for score, vector_id in zip(scores, ids, strict=True):
        if vector_id < 0:
            continue
        item = metadata[str(int(vector_id))]
        similarity = float(score)
        candidates.append({
            "slab_id": item["slab_id"],
            "filename": item["filename"],
            "category": item["category"],
            "similarity": round(similarity, 4),
            "similarity_percentage": round(similarity * 100, 1),
            "image_url": f"/inventory/{item['image_path']}",
        })

    threshold = _get_similarity_threshold()
    results = [candidate for candidate in candidates if candidate["similarity"] >= threshold]
    no_match = len(results) == 0

    logger.info(
        "search: scores=%s threshold=%.4f candidates_above_threshold=%d no_match=%s",
        [candidate["similarity"] for candidate in candidates],
        threshold,
        len(results),
        no_match,
    )

    if no_match:
        return {"results": [], "message": NO_MATCH_MESSAGE}
    return {"results": results}
