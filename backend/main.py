from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api.health import router as health_router
from backend.api.search import PROJECT_ROOT, router as search_router
from backend.services.embedding_service import EmbeddingService


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Model loading is deferred until the first search, keeping health checks quick.
    app.state.embedding_service = EmbeddingService()
    yield


app = FastAPI(title="Marble Visual Search API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health_router)
app.include_router(search_router)
app.mount("/inventory", StaticFiles(directory=PROJECT_ROOT / "inventory"), name="inventory")
