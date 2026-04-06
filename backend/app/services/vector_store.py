import json
import logging
import pickle
from pathlib import Path
from typing import Any

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from app.services.document_processor import DocumentChunk

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
EMBEDDING_DIM = 384


class VectorStore:
    """FAISS-backed vector store for document chunks."""

    def __init__(self, index_path: str):
        self.index_path = Path(index_path)
        self.index_path.mkdir(parents=True, exist_ok=True)

        self._encoder = SentenceTransformer(EMBEDDING_MODEL)
        self._index: faiss.IndexFlatIP | None = None
        self._chunks: list[dict[str, Any]] = []

        self._load()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add_chunks(self, chunks: list[DocumentChunk]) -> None:
        texts = [c.text for c in chunks]
        embeddings = self._encode(texts)

        if self._index is None:
            self._index = faiss.IndexFlatIP(EMBEDDING_DIM)

        faiss.normalize_L2(embeddings)
        self._index.add(embeddings)

        for chunk in chunks:
            self._chunks.append(
                {
                    "chunk_id": chunk.chunk_id,
                    "doc_id": chunk.doc_id,
                    "filename": chunk.filename,
                    "page": chunk.page,
                    "chunk_index": chunk.chunk_index,
                    "text": chunk.text,
                }
            )

        self._save()
        logger.info("Added %d chunks to FAISS index (total=%d)", len(chunks), len(self._chunks))

    def search(
        self,
        query: str,
        top_k: int = 6,
        doc_ids: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        if self._index is None or len(self._chunks) == 0:
            return []

        query_vec = self._encode([query])
        faiss.normalize_L2(query_vec)

        k = min(top_k * 3, len(self._chunks))
        scores, indices = self._index.search(query_vec, k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            chunk = self._chunks[idx]
            if doc_ids and chunk["doc_id"] not in doc_ids:
                continue
            results.append({**chunk, "score": float(score)})
            if len(results) >= top_k:
                break

        return results

    def delete_doc(self, doc_id: str) -> int:
        """Remove all chunks belonging to doc_id. Rebuilds the index."""
        before = len(self._chunks)
        self._chunks = [c for c in self._chunks if c["doc_id"] != doc_id]
        removed = before - len(self._chunks)

        if removed:
            self._rebuild_index()
            self._save()
            logger.info("Deleted %d chunks for doc_id=%s", removed, doc_id)

        return removed

    @property
    def total_chunks(self) -> int:
        return len(self._chunks)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _encode(self, texts: list[str]) -> np.ndarray:
        return self._encoder.encode(texts, convert_to_numpy=True, normalize_embeddings=False).astype(np.float32)

    def _rebuild_index(self) -> None:
        if not self._chunks:
            self._index = None
            return

        self._index = faiss.IndexFlatIP(EMBEDDING_DIM)
        texts = [c["text"] for c in self._chunks]
        embeddings = self._encode(texts)
        faiss.normalize_L2(embeddings)
        self._index.add(embeddings)

    def _save(self) -> None:
        if self._index is not None:
            faiss.write_index(self._index, str(self.index_path / "index.faiss"))
        with open(self.index_path / "chunks.pkl", "wb") as f:
            pickle.dump(self._chunks, f)
        logger.debug("Persisted FAISS index and chunk metadata.")

    def _load(self) -> None:
        faiss_file = self.index_path / "index.faiss"
        chunks_file = self.index_path / "chunks.pkl"

        if faiss_file.exists() and chunks_file.exists():
            try:
                self._index = faiss.read_index(str(faiss_file))
                with open(chunks_file, "rb") as f:
                    self._chunks = pickle.load(f)
                logger.info("Loaded FAISS index with %d chunks.", len(self._chunks))
            except Exception as e:
                logger.error("Failed to load FAISS index: %s. Starting fresh.", e)
                self._index = None
                self._chunks = []
