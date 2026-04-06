import logging
from typing import Annotated

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.config import Settings, get_settings
from app.models.schemas import ChatRequest, ChatResponse
from app.services.rag_engine import RAGEngine
from app.services.vector_store import VectorStore

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])


def _get_rag_engine(request: Request) -> RAGEngine:
    return request.app.state.rag_engine


def _get_dataframe_store(request: Request) -> dict:
    return request.app.state.dataframe_store


@router.post("/", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    rag_engine: RAGEngine = Depends(_get_rag_engine),
    dataframe_store: dict = Depends(_get_dataframe_store),
) -> ChatResponse:
    merged_dfs: dict[str, pd.DataFrame] = {}

    if body.doc_ids:
        for doc_id in body.doc_ids:
            if doc_id in dataframe_store:
                merged_dfs.update(dataframe_store[doc_id])
    else:
        for doc_dfs in dataframe_store.values():
            merged_dfs.update(doc_dfs)

    try:
        return await rag_engine.query(
            message=body.message,
            doc_ids=body.doc_ids,
            pii_filter=body.pii_filter and settings.pii_filter_enabled,
            dataframes=merged_dfs if merged_dfs else None,
        )
    except Exception as e:
        logger.exception("Chat query failed: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while processing your query.",
        )
