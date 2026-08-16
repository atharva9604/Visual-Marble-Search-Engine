# Marble Visual Search — Repo Overview

This document summarizes the repository structure, the purpose of the main files, important implementation points, and the end-to-end run workflow.

**Repository layout (important paths)**
- `backend/` : FastAPI backend and service code.
- `backend/api/` : HTTP route handlers (health, search).
- `backend/services/` : Core services (embeddings, vector store, image parsing).
- `backend/scripts/` : Maintenance scripts (inventory indexing).
- `frontend/` : Next.js app (UI for uploading and viewing results).
- `inventory/` : Source inventory images (used to build the index).
- `data/` : Runtime data (model cache, generated FAISS index, metadata.json).

**Key files and what they do**

- `backend/main.py` — app entrypoint
  - Creates the `FastAPI` app and registers routes and CORS.
  - Important: the application sets up the `EmbeddingService` in the lifespan manager so the model is created lazily on first use.
  - File: [backend/main.py](backend/main.py)

- `backend/api/health.py` — simple health endpoint
  - Provides `GET /api/health` returning `{ "status": "ok" }`.
  - File: [backend/api/health.py](backend/api/health.py)

- `backend/api/search.py` — search endpoint
  - Exposes `POST /api/search` which accepts an image file and `top_k`.
  - Reads `data/metadata.json` and uses `VectorService` to load the FAISS index.
  - Calls `EmbeddingService` to compute embedding for the query image, then `VectorService.search()` for nearest neighbors.
  - If `metadata.json` or index are missing, the endpoint returns a 503 with instructions to run the indexing script.
  - File: [backend/api/search.py](backend/api/search.py)

- `backend/services/embedding_service.py` — embedding model wrapper
  - Loads a DINOv2 model (`MODEL_NAME = "facebook/dinov2-small"`) via `transformers` to produce image vectors.
  - Runs the model on images and L2-normalizes vectors before returning them. This yields cosine-similarity-ready vectors.
  - Lazy-loading: `load()` only downloads/initializes the model when first required.
  - File: [backend/services/embedding_service.py](backend/services/embedding_service.py)

- `backend/services/vector_service.py` — FAISS index wrapper
  - Wraps a FAISS `IndexFlatIP` index for inner-product (cosine when vectors are normalized).
  - `create(dimension)`, `add(embeddings)`, `save()` and `load()` are provided.
  - Raises `IndexNotFoundError` if `data/faiss_index/marble_inventory.index` is absent.
  - File: [backend/services/vector_service.py](backend/services/vector_service.py)

- `backend/services/image_service.py` — uploaded image validation
  - Validates file type, size (max 20 MB), and ensures a readable image is returned as a PIL `Image`.
  - Used by the search endpoint to safely parse incoming uploads.
  - File: [backend/services/image_service.py](backend/services/image_service.py)

- `backend/scripts/index_inventory.py` — build index & metadata
  - Scans `inventory/` for supported image files, validates them, batches them, computes embeddings via `EmbeddingService`, writes vectors to FAISS via `VectorService`, and saves `data/metadata.json`.
  - This script must be run before using the search functionality; otherwise the frontend shows "Inventory metadata is missing.".
  - File: [backend/scripts/index_inventory.py](backend/scripts/index_inventory.py)

- `frontend/` — Next.js UI
  - `frontend/package.json` contains `dev` script (`next dev`) that runs on port 3000 by default.
  - The UI allows uploading or drag-dropping a reference image and uses the backend `POST /api/search` endpoint.
  - File: [frontend/package.json](frontend/package.json)

**Important implementation details (concise)**

- Embedding model and device selection:
  - Device selection happens in `EmbeddingService.__init__()` with `torch.device("cuda" if torch.cuda.is_available() else "cpu")`.
  - The model is cached under `data/model_cache` to avoid repeated downloads.

- Vector storage and search:
  - Vectors are stored with FAISS `IndexFlatIP` (inner product). Since embedding vectors are L2-normalized, inner-product ≈ cosine similarity.
  - `VectorService.search()` returns `(scores, ids)`; the search endpoint converts these into results and attaches `image_url` that points to the static mount `/inventory/<path>`.

- Metadata mapping:
  - `index_inventory.py` writes `data/metadata.json` mapping vector IDs (stringified integers) to file info, e.g. `{"0": {"filename": "...", "image_path": "...", "slab_id": "SLAB-001"}}`.
  - `search.py` expects those keys as strings when assembling response objects.

**Run / development workflow (end-to-end)**

1. Prepare environment
   - Create and activate a Python virtual environment in `backend/`:

```powershell
cd C:\Users\asus\OneDrive\Desktop\marble-visual-search\backend
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
. .\.venv\Scripts\Activate.ps1
```

2. Install backend dependencies

```powershell
python -m pip install -r requirements.txt
```

3. Populate `inventory/` with your JPG/PNG/WEBP images (these are the items the app will match against).

4. Build the index and metadata (must run once after adding images)

```powershell
# from repo root or backend folder
python backend/scripts/index_inventory.py
```

This produces:
- `data/faiss_index/marble_inventory.index` — the FAISS index
- `data/metadata.json` — mapping vector IDs to filenames and metadata

5. Start the backend server (development)

```powershell
# from repo root
c:\Users\asus\OneDrive\Desktop\marble-visual-search\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

6. Start the frontend (Next.js)

```powershell
cd frontend
npm install    # first time only
npm run dev
# open http://localhost:3000
```

7. Use the app
 - Upload or drop a reference image in the UI; the frontend sends the image to `POST /api/search`.
 - The backend validates the image (`backend/services/image_service.py`), computes an embedding with `EmbeddingService`, performs a FAISS search via `VectorService`, then returns JSON results that the frontend displays.

**Troubleshooting / common errors**
- "Inventory metadata is missing": run `python backend/scripts/index_inventory.py` to generate `data/metadata.json` and the FAISS index.
- Model downloads take time and need disk space; the first run of the indexing script may download model files into `data/model_cache`.
- If you see `IndexNotFoundError`, ensure the path `data/faiss_index/marble_inventory.index` exists and is readable.

**Where to look when extending**
- Add new HTTP routes in `backend/api/` and register them in `backend/main.py`.
- Replace or fine-tune the embedding model in `backend/services/embedding_service.py` (change `MODEL_NAME`).
- Change search behavior by modifying `backend/services/vector_service.py` (e.g., use an IVF index for scale).

**File references**
- `backend/main.py` — [backend/main.py](backend/main.py)
- `backend/api/search.py` — [backend/api/search.py](backend/api/search.py)
- `backend/services/embedding_service.py` — [backend/services/embedding_service.py](backend/services/embedding_service.py)
- `backend/services/vector_service.py` — [backend/services/vector_service.py](backend/services/vector_service.py)
- `backend/scripts/index_inventory.py` — [backend/scripts/index_inventory.py](backend/scripts/index_inventory.py)
- `frontend/package.json` — [frontend/package.json](frontend/package.json)

---

If you'd like, I can:
- Add this overview to `README.md` or `docs/`,
- Add a one-command script to create the venv, install, index, and start both servers, or
- Add a small admin button in the frontend that triggers re-indexing (requires adding a protected route).

Tell me which next step you prefer.
