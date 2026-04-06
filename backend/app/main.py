import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import get_settings
from app.models.schemas import HealthResponse
from app.routers import chat, upload
from app.services.gemini_client import configure_gemini
from app.services.rag_engine import RAGEngine
from app.services.vector_store import VectorStore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()

limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.faiss_index_path).mkdir(parents=True, exist_ok=True)

    configure_gemini(settings)

    vector_store = VectorStore(settings.faiss_index_path)
    rag_engine = RAGEngine(vector_store=vector_store, settings=settings)

    app.state.vector_store = vector_store
    app.state.rag_engine = rag_engine
    app.state.dataframe_store: dict = {}

    logger.info("AnalyticDoc AI backend started.")
    yield
    logger.info("AnalyticDoc AI backend shutting down.")


app = FastAPI(
    title="AnalyticDoc AI API",
    description="Hybrid Agentic RAG — combines semantic document search with structured data analytics.",
    version=settings.app_version,
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")


@app.get("/health", response_model=HealthResponse, tags=["health"])
@limiter.limit("60/minute")
async def health(request: Request) -> HealthResponse:
    vs: VectorStore = request.app.state.vector_store
    return HealthResponse(
        status="ok",
        version=settings.app_version,
        faiss_docs=vs.total_chunks,
    )


@app.get("/", include_in_schema=False)
async def root() -> JSONResponse:
    return JSONResponse({"message": "AnalyticDoc AI is running. Visit /docs for API documentation."})
