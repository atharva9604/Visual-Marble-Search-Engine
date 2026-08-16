from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Request, UploadFile

from backend.services.embedding_service import EmbeddingService
from backend.services.image_service import read_upload_as_image
from backend.services.vector_service import IndexNotFoundError, VectorService

router = APIRouter(prefix="/api", tags=["search"])
PROJECT_ROOT = Path(__file__).resolve().parents[2]
INDEX_PATH = PROJECT_ROOT / "data" / "faiss_index" / "marble_inventory.index"
METADATA_PATH = PROJECT_ROOT / "data" / "metadata.json"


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

    results = []
    for score, vector_id in zip(scores, ids, strict=True):
        if vector_id < 0:
            continue
        item = metadata[str(int(vector_id))]
        similarity = float(score)
        results.append({
            "slab_id": item["slab_id"],
            "filename": item["filename"],
            "category": item["category"],
            "similarity": round(similarity, 4),
            "similarity_percentage": round(similarity * 100, 1),
            "image_url": f"/inventory/{item['image_path']}",
        })
    return {"results": results}
