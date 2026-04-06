"""
Hybrid Agentic RAG Engine.

Routing logic:
 - "analytics" queries  → AnalyticsEngine (Pandas + code sandbox)
 - "rag" queries        → FAISS semantic search + LLM synthesis
"""
import logging
from typing import Any

from app.config import Settings
from app.models.schemas import ChatResponse, QueryType, Source
from app.services.analytics_engine import AnalyticsEngine
from app.services.gemini_client import generate_text
from app.services.vector_store import VectorStore
from app.utils.pii_filter import filter_pii

logger = logging.getLogger(__name__)

ROUTER_SYSTEM = """You are a query classifier for a document analytics system.
Classify the user query as either:
 - "analytics": if the question requires numerical computation, statistics, aggregations, trends, comparisons, rankings, or chart generation from tabular data.
 - "rag": if the question requires reading, summarising, or explaining text from documents without numerical analysis.

Reply with a single word: analytics OR rag. Nothing else."""

RAG_SYSTEM = """You are an expert document analyst. Using ONLY the provided context excerpts, answer the user's question clearly and accurately.
If the answer is not found in the context, say "I could not find this information in the provided documents."
Always cite the source document and page when available."""


class RAGEngine:
    def __init__(self, vector_store: VectorStore, settings: Settings):
        self.vector_store = vector_store
        self.settings = settings
        self._analytics_engine = AnalyticsEngine(settings)

    async def query(
        self,
        message: str,
        doc_ids: list[str] | None,
        pii_filter: bool,
        dataframes: dict[str, Any] | None = None,
    ) -> ChatResponse:
        clean_message = filter_pii(message) if pii_filter else message
        query_type = await self._route(clean_message)

        if query_type == QueryType.ANALYTICS and dataframes:
            return await self._analytics_engine.analyze(
                question=clean_message,
                dataframes=dataframes,
                query_type=query_type,
            )

        return await self._rag_query(
            question=clean_message,
            doc_ids=doc_ids,
            query_type=QueryType.RAG,
        )

    async def _route(self, question: str) -> QueryType:
        try:
            label, _ = await generate_text(
                self.settings,
                system_instruction=ROUTER_SYSTEM,
                user_message=question,
                model=self.settings.gemini_router_model,
                temperature=0.0,
            )
            label = label.lower()
            return QueryType.ANALYTICS if "analytics" in label else QueryType.RAG
        except Exception as e:
            logger.warning("Router LLM failed: %s. Defaulting to RAG.", e)
            return QueryType.RAG

    async def _rag_query(
        self,
        question: str,
        doc_ids: list[str] | None,
        query_type: QueryType,
    ) -> ChatResponse:
        hits = self.vector_store.search(question, top_k=self.settings.top_k_results, doc_ids=doc_ids)

        if not hits:
            return ChatResponse(
                answer="No relevant documents found. Please upload documents first.",
                query_type=query_type,
            )

        context_parts = []
        sources: list[Source] = []
        seen_ids: set[str] = set()

        for hit in hits:
            context_parts.append(
                f"[{hit['filename']}, page {hit.get('page', 'N/A')}]\n{hit['text']}"
            )
            if hit["chunk_id"] not in seen_ids:
                seen_ids.add(hit["chunk_id"])
                sources.append(
                    Source(
                        doc_id=hit["doc_id"],
                        filename=hit["filename"],
                        page=hit.get("page"),
                        score=hit.get("score"),
                        excerpt=hit["text"][:200] + "…" if len(hit["text"]) > 200 else hit["text"],
                    )
                )

        context = "\n\n---\n\n".join(context_parts)
        user_block = f"""Context:
{context}

Question: {question}"""

        answer, tokens = await generate_text(
            self.settings,
            system_instruction=RAG_SYSTEM,
            user_message=user_block,
            model=self.settings.gemini_model,
            temperature=0.1,
        )

        return ChatResponse(
            answer=answer or "The model returned no text. Try rephrasing your question.",
            query_type=query_type,
            sources=sources,
            tokens_used=tokens,
        )
