# Marble Visual Search

A focused, local Proof of Concept for finding inventory marble images that look most similar to a reference image. It uses a pre-trained DINOv2 vision model to create embeddings and FAISS `IndexFlatIP` to retrieve the five closest normalized vectors. No model training, LLMs, cloud services, database, or Docker are required.

## Problem and solution

Finding a visually close marble slab from a large image inventory is slow when it depends on filenames or manual browsing. This app converts both inventory and uploaded reference images into DINOv2 feature vectors, then searches the local FAISS index by cosine similarity.

```text
User → Next.js frontend → FastAPI → DINOv2 → normalized embedding
                                              ↓
Inventory image → DINOv2 → FAISS IndexFlatIP + metadata.json → Top 5 matches
                                              ↓
                                  local inventory images → frontend results
```

Similarity is a visual-vector similarity, shown as a percentage for readability. It is not a probability or a guarantee that two slabs are identical.

## Tech stack

- Frontend: Next.js, React, TypeScript, Tailwind CSS
- Backend: FastAPI and Python
- Vision embeddings: pre-trained `facebook/dinov2-small` via Hugging Face Transformers
- Similarity search: FAISS CPU using normalized vectors and inner product (cosine similarity)
- Image handling: Pillow

## Project structure

```text
marble-visual-search/
├── frontend/                 # Upload and Top Matches interface
├── backend/
│   ├── api/                  # health and search routes
│   ├── services/             # DINOv2, FAISS, upload image services
│   └── scripts/              # index_inventory.py and evaluate.py
├── inventory/                # indexed images only; subfolders become categories
├── test_queries/             # never indexed; used for testing/evaluation
└── data/
    ├── faiss_index/marble_inventory.index
    └── metadata.json
```

Put inventory images directly in `inventory/`, or use categories:

```text
inventory/
  Statuario/image1.jpg
  Carrara/image2.jpg
```

An image in a category folder receives that parent-folder name as its category. Top-level images are labelled `Unknown`. The script recurses through folders and supports `.jpg`, `.jpeg`, `.png`, and `.webp`; it never scans `test_queries/`.

## Requirements

- Windows PowerShell
- Python 3.10–3.12
- Node.js 18.17+ (Node 20 recommended)
- Internet for the initial package install and initial DINOv2 download. The model is cached afterward.

## Setup and run (PowerShell)

From the project root:

```powershell
cd C:\Users\asus\OneDrive\Desktop\marble-visual-search

# Python environment and packages
python -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements.txt

# Build the index from inventory/ only
python backend\scripts\index_inventory.py
```

The first index run downloads DINOv2 automatically and may take several minutes on CPU. CUDA is used automatically when a compatible PyTorch/CUDA setup is available. Indexing writes:

- `data/faiss_index/marble_inventory.index` — FAISS vectors only
- `data/metadata.json` — vector ID, file name, relative inventory path, slab ID, and category

Start the backend in this same activated PowerShell window:

```powershell
uvicorn backend.main:app --reload --port 8000
```

In a second PowerShell window:

```powershell
cd C:\Users\asus\OneDrive\Desktop\marble-visual-search\frontend
Copy-Item .env.example .env.local
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000), upload an image from `test_queries/`, and select **Find visual matches**. The frontend calls `NEXT_PUBLIC_API_URL` from `.env.local`, which defaults to `http://localhost:8000`.

## Testing and evaluation

After creating the index, confirm the API is healthy:

```powershell
Invoke-RestMethod http://localhost:8000/api/health
```

Run all separated test queries against the local FAISS index:

```powershell
.\backend\.venv\Scripts\Activate.ps1
python backend\scripts\evaluate.py
```

The script prints each query and its five nearest inventory images with similarity scores and categories. For an API smoke test after the backend is running:

```powershell
curl.exe -X POST http://localhost:8000/api/search -F "image=@test_queries\your-query.jpg"
```

## API

- `GET /api/health` returns `{ "status": "ok" }`.
- `POST /api/search` accepts multipart field `image`; it returns the top five results by default. `?top_k=1` through `?top_k=20` is available for experimentation.
- `GET /inventory/<relative-image-path>` serves local images for the UI.

`POST /api/search` validates type, corrupt image data, and a 20 MB maximum upload. If index files are absent, it returns a clear message instructing the user to run the indexer.

## Troubleshooting

- **`Inventory index is missing`**: run `python backend\scripts\index_inventory.py` from the project root after activating the virtual environment.
- **First search is slow**: DINOv2 is lazily downloaded/loaded on the first index or search. Index once before using the UI.
- **PowerShell blocks activation**: run `Set-ExecutionPolicy -Scope Process Bypass` in the current PowerShell window, then activate again.
- **Frontend cannot reach the backend**: ensure FastAPI is listening on port 8000 and `frontend\.env.local` contains `NEXT_PUBLIC_API_URL=http://localhost:8000`; restart Next.js after changing it.
- **Out of memory during indexing**: lower `BATCH_SIZE` in `backend\scripts\index_inventory.py` from `8` to `2`.

## Future improvements (not included in this POC)

- Qdrant or another production vector database and PostgreSQL metadata
- Cloud image storage, authentication, an admin dashboard, analytics, and deployment
- Metadata filters, marble segmentation with SAM/SAM2, and image enhancement
- Text-to-image search with CLIP/SigLIP and marble-specific model fine-tuning
- RAG inventory assistant, WhatsApp integration, and mobile camera search
