"""Build the local FAISS index from images in the project inventory directory."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, UnidentifiedImageError

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.services.embedding_service import EmbeddingService  # noqa: E402
from backend.services.vector_service import VectorService  # noqa: E402

INVENTORY_DIR = PROJECT_ROOT / "inventory"
DATA_DIR = PROJECT_ROOT / "data"
INDEX_PATH = DATA_DIR / "faiss_index" / "marble_inventory.index"
METADATA_PATH = DATA_DIR / "metadata.json"
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
BATCH_SIZE = 8


def discover_images() -> list[Path]:
    return sorted(
        path for path in INVENTORY_DIR.rglob("*")
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    )


def metadata_for(path: Path, vector_id: int) -> dict[str, str]:
    relative_path = path.relative_to(INVENTORY_DIR)
    category = relative_path.parent.name if relative_path.parent != Path(".") else "Unknown"
    return {
        "filename": path.name,
        "image_path": relative_path.as_posix(),
        "slab_id": f"SLAB-{vector_id + 1:03d}",
        "category": category,
    }


def image_is_valid(path: Path) -> bool:
    try:
        with Image.open(path) as image:
            image.verify()
        return True
    except (UnidentifiedImageError, OSError, ValueError):
        return False


def main() -> int:
    if not INVENTORY_DIR.exists():
        print(f"Inventory directory not found: {INVENTORY_DIR}")
        return 1
    images = discover_images()
    if not images:
        print("Inventory is empty. Add JPG, JPEG, PNG, or WEBP images to inventory/ and try again.")
        return 1

    print(f"Indexing inventory ({len(images)} files found)...")
    service = EmbeddingService()
    vector_service: VectorService | None = None
    metadata: dict[str, dict[str, str]] = {}
    valid_paths: list[Path] = []

    for position, path in enumerate(images, start=1):
        print(f"[{position}/{len(images)}] {path.relative_to(INVENTORY_DIR).as_posix()}")
        if not image_is_valid(path):
            print("  Skipped corrupt or unreadable image.")
            continue
        valid_paths.append(path)

    for start in range(0, len(valid_paths), BATCH_SIZE):
        batch = valid_paths[start : start + BATCH_SIZE]
        try:
            embeddings = service.embed_images(batch)
        except Exception as exc:
            print(f"  Batch failed ({exc}); retrying images individually.")
            for path in batch:
                try:
                    embeddings = service.embed_images([path])
                    if vector_service is None:
                        vector_service = VectorService(INDEX_PATH)
                        vector_service.create(embeddings.shape[1])
                    vector_id = len(metadata)
                    vector_service.add(embeddings)
                    metadata[str(vector_id)] = metadata_for(path, vector_id)
                except Exception as image_exc:
                    print(f"  Skipped {path.name}: {image_exc}")
            continue
        if vector_service is None:
            vector_service = VectorService(INDEX_PATH)
            vector_service.create(embeddings.shape[1])
        vector_service.add(embeddings)
        for offset, path in enumerate(batch):
            vector_id = len(metadata)
            metadata[str(vector_id)] = metadata_for(path, vector_id)

    if vector_service is None or not metadata:
        print("No readable images could be indexed.")
        return 1
    vector_service.save()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"Successfully indexed {len(metadata)} images.")
    print(f"FAISS index: {INDEX_PATH.relative_to(PROJECT_ROOT)}")
    print(f"Metadata: {METADATA_PATH.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
