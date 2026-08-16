# Marble Visual Search

A local Proof of Concept for finding inventory marble images that are visually similar to a reference image. It uses a pre-trained DINOv2 vision model to create embeddings and FAISS `IndexFlatIP` to retrieve the five closest normalized vectors.

No model training, LLM, cloud service, database, or Docker setup is required.

## Problem and solution

The application converts inventory and reference images into DINOv2 feature vectors, then uses cosine similarity to find the closest inventory matches.

```text
User -> Next.js frontend -> FastAPI -> DINOv2 -> normalized embedding
                                                    |
Inventory image -> DINOv2 -> FAISS IndexFlatIP + metadata.json -> Top 5 matches
                                                    |
                                      local inventory images -> frontend results
```

Similarity is a visual-vector similarity, shown as a percentage for readability. It is not a probability or a guarantee that two slabs are identical.

## Tech stack

- Next.js, React, TypeScript, Tailwind CSS
- FastAPI and Python
- DINOv2 (`facebook/dinov2-small`) through Hugging Face Transformers
- Pillow and Torchvision for image processing
- FAISS CPU with normalized vectors and inner product (cosine similarity)

## Project structure

```text
marble-visual-search/
|-- frontend/                 # Upload and Top Matches interface
|-- backend/
|   |-- api/                  # Health and search routes
|   |-- services/             # DINOv2, FAISS, and image services
|   `-- scripts/              # index_inventory.py and evaluate.py
|-- inventory/                # Indexed images only; folders become categories
|-- test_queries/             # Never indexed; used for evaluation
`-- data/
    |-- faiss_index/marble_inventory.index
    `-- metadata.json
```

Place images directly in `inventory/` or use category folders such as `inventory/Statuario/image1.jpg`. The parent folder becomes the category; top-level images are labelled `Unknown`. Supported formats are JPG, JPEG, PNG, and WEBP. `test_queries/` is never indexed.

## Requirements

- Windows PowerShell
- Python 3.10-3.12
- Node.js 18.17+ (Node 20 recommended)
- Internet for the first dependency install and DINOv2 model download

## First-time setup

```powershell
cd C:\Users\asus\OneDrive\Desktop\marble-visual-search

python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install --upgrade pip
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

cd frontend
Copy-Item .env.example .env.local
npm install
```

## Indexing inventory images

Build the FAISS index before the first search:

```powershell
cd C:\Users\asus\OneDrive\Desktop\marble-visual-search
.\backend\.venv\Scripts\python.exe backend\scripts\index_inventory.py
```

The first run downloads DINOv2 automatically and may take several minutes on CPU. CUDA is used automatically when compatible hardware and PyTorch are available.

The script creates:

- `data/faiss_index/marble_inventory.index` - FAISS vectors
- `data/metadata.json` - vector ID, filename, relative image path, slab ID, and category

### Updating inventory

After adding, removing, or replacing images in `inventory/`, run the same command again:

```powershell
.\backend\.venv\Scripts\python.exe backend\scripts\index_inventory.py
```

This recreates the FAISS index and metadata from the current inventory. Adding images to `test_queries/` does not require rebuilding because those files are never indexed.

## Run the application

Start the backend from the project root:

```powershell
cd C:\Users\asus\OneDrive\Desktop\marble-visual-search
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000
```

Use this command instead of a global `uvicorn` command. It ensures FastAPI, DINOv2, PyTorch, and Transformers run from the project environment rather than Anaconda or another global Python installation.

In a second PowerShell window, start the frontend:

```powershell
cd C:\Users\asus\OneDrive\Desktop\marble-visual-search\frontend
npm run dev
```

Open [http://localhost:3000](http://localhost:3000), upload a reference marble image, and select **Find visual matches**. `frontend/.env.local` sets `NEXT_PUBLIC_API_URL=http://localhost:8000` by default.

## Testing and evaluation

Check the backend:

```powershell
Invoke-RestMethod http://localhost:8000/api/health
```

Evaluate every test query against the current inventory index:

```powershell
cd C:\Users\asus\OneDrive\Desktop\marble-visual-search
.\backend\.venv\Scripts\python.exe backend\scripts\evaluate.py
```

The script prints five nearest inventory matches, similarity scores, and categories for each query.

## API

- `GET /api/health` returns `{ "status": "ok" }`.
- `POST /api/search` accepts multipart field `image` and returns five results by default.
- `POST /api/search?top_k=1` through `?top_k=20` supports experimentation.
- `GET /inventory/<relative-image-path>` serves local inventory images for the frontend.

Uploads accept JPG, JPEG, PNG, or WEBP files up to 20 MB. A missing FAISS index returns an instruction to build it.

## Troubleshooting

- **Inventory index is missing:** run the indexing command from the project root.
- **First search is slow:** DINOv2 loads at first use; index before using the UI.
- **PowerShell blocks activation:** run `Set-ExecutionPolicy -Scope Process Bypass` in the current window.
- **Anaconda, TensorFlow, or Protobuf error:** use `.\backend\.venv\Scripts\python.exe -m uvicorn ...`, not global `uvicorn`.
- **Frontend cannot reach the backend:** confirm port 8000 and `NEXT_PUBLIC_API_URL=http://localhost:8000` in `frontend/.env.local`; restart Next.js after changes.
- **Out of memory during indexing:** lower `BATCH_SIZE` in `backend/scripts/index_inventory.py` from `8` to `2`.

## Future improvements

- Production vector database and PostgreSQL metadata
- Cloud storage, authentication, admin dashboard, analytics, and deployment
- Metadata filters, marble segmentation, and image enhancement
- Text-to-image search, marble-specific fine-tuning, RAG assistant, WhatsApp, and mobile camera search
