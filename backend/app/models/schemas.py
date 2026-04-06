from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class QueryType(str, Enum):
    RAG = "rag"
    ANALYTICS = "analytics"


class DocumentMetadata(BaseModel):
    filename: str
    doc_id: str
    chunk_count: int
    has_tables: bool
    file_type: str
    size_bytes: int


class UploadResponse(BaseModel):
    success: bool
    message: str
    document: DocumentMetadata | None = None


class ChartData(BaseModel):
    chart_type: str = Field(..., description="bar | line | pie | scatter | heatmap")
    title: str
    data: list[dict[str, Any]]
    x_key: str | None = None
    y_key: str | None = None
    color_key: str | None = None
    image_base64: str | None = None


class Source(BaseModel):
    doc_id: str
    filename: str
    page: int | None = None
    score: float | None = None
    excerpt: str


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4096)
    doc_ids: list[str] | None = None
    pii_filter: bool = True


class ChatResponse(BaseModel):
    answer: str
    query_type: QueryType
    sources: list[Source] = []
    chart: ChartData | None = None
    analysis_code: str | None = None
    tokens_used: int | None = None


class HealthResponse(BaseModel):
    status: str
    version: str
    faiss_docs: int
