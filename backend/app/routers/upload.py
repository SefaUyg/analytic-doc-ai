import logging
import pickle
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status

from app.config import Settings, get_settings
from app.models.schemas import DocumentMetadata, UploadResponse
from app.services.document_processor import DocumentProcessor
from app.services.vector_store import VectorStore

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/upload", tags=["upload"])


def _get_vector_store(request: Request) -> VectorStore:
    return request.app.state.vector_store


def _get_dataframe_store(request: Request) -> dict:
    return request.app.state.dataframe_store


@router.post("/", response_model=UploadResponse)
async def upload_document(
    file: Annotated[UploadFile, File(description="PDF, CSV, Excel, DOCX, or TXT file")],
    settings: Annotated[Settings, Depends(get_settings)],
    vector_store: VectorStore = Depends(_get_vector_store),
    dataframe_store: dict = Depends(_get_dataframe_store),
) -> UploadResponse:
    ext = Path(file.filename or "").suffix.lower().lstrip(".")
    if ext not in settings.allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"File type '.{ext}' is not supported. Allowed: {settings.allowed_extensions}",
        )

    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > settings.max_file_size_mb:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.max_file_size_mb} MB.",
        )

    try:
        processor = DocumentProcessor(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )
        doc = processor.process(contents, file.filename or "document")

        vector_store.add_chunks(doc.chunks)

        if doc.dataframes:
            dataframe_store[doc.doc_id] = {
                f"df_{i}": df for i, df in enumerate(doc.dataframes)
            }

        logger.info(
            "Uploaded '%s' → doc_id=%s, chunks=%d, tables=%d",
            file.filename,
            doc.doc_id,
            len(doc.chunks),
            len(doc.dataframes),
        )

        return UploadResponse(
            success=True,
            message=f"Document '{file.filename}' processed successfully.",
            document=DocumentMetadata(
                filename=doc.filename,
                doc_id=doc.doc_id,
                chunk_count=len(doc.chunks),
                has_tables=doc.has_tables,
                file_type=doc.file_type,
                size_bytes=doc.size_bytes,
            ),
        )

    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))
    except Exception as e:
        logger.exception("Upload processing failed: %s", e)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Document processing failed.")


@router.delete("/{doc_id}", status_code=status.HTTP_200_OK)
async def delete_document(
    doc_id: str,
    vector_store: VectorStore = Depends(_get_vector_store),
    dataframe_store: dict = Depends(_get_dataframe_store),
) -> dict:
    removed = vector_store.delete_doc(doc_id)
    dataframe_store.pop(doc_id, None)

    if removed == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    return {"success": True, "message": f"Removed {removed} chunks for doc_id={doc_id}."}
