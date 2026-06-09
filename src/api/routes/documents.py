import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from db.database import SessionLocal
from db.models import DocumentChunk, DocumentMetadata, DocumentStatus
from embeddings.retriever import retrieve_with_source
from file_types import ALLOWED_EXTENSIONS
from logging_config import get_logger
from storage import get_storage
from workers.tasks import (
    delete_by_filename,
    ingest_raw_content,
    process_file_for_embedding,
    replace_document,
)

logger = get_logger(__name__)

router = APIRouter()


class SearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=5, ge=1, le=50)
    score_threshold: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Minimum cosine similarity (0-1). Higher = more strict filtering",
    )


class IngestRequest(BaseModel):
    content: str
    source_id: str = Field(
        description="Stable unique ID, e.g. 'google_calendar:event_abc123'"
    )
    title: str = Field(
        default="", description="Human-readable title (stored in metadata)"
    )
    metadata: dict[str, Any] = Field(default_factory=dict)


@router.post("/ingest", status_code=202)
async def ingest_content(request: IngestRequest):
    db = SessionLocal()
    try:
        existing = (
            db.query(DocumentMetadata)
            .filter(DocumentMetadata.filename == request.source_id)
            .first()
        )
        if existing:
            existing.status = DocumentStatus.PROCESSING
            existing.last_error = None
            existing.updated_at = datetime.now(UTC)
        else:
            doc_meta = DocumentMetadata(
                filename=request.source_id,
                file_path=f"connector://{request.source_id}",
                file_type="connector",
                status=DocumentStatus.PROCESSING,
            )
            db.add(doc_meta)
        db.commit()
    finally:
        db.close()

    task = ingest_raw_content.delay(
        request.content, request.source_id, request.metadata
    )

    db = SessionLocal()
    try:
        doc = (
            db.query(DocumentMetadata)
            .filter(DocumentMetadata.filename == request.source_id)
            .first()
        )
        if doc:
            doc.celery_task_id = task.id
            doc.updated_at = datetime.now(UTC)
            db.commit()
    finally:
        db.close()

    return JSONResponse(
        status_code=202,
        content={
            "source_id": request.source_id,
            "task_id": task.id,
            "status": DocumentStatus.PROCESSING,
            "status_url": f"/api/v1/documents/{request.source_id}/status",
            "message": "Content accepted and queued for processing",
        },
    )


@router.post("/", status_code=202)
async def create_document(file: UploadFile = File(...)):  # noqa: B008
    file_ext = Path(file.filename).suffix.lower()

    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"File type '{file_ext}' not allowed. "
                f"Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
            ),
        )

    storage = get_storage()

    db = SessionLocal()
    try:
        existing = (
            db.query(DocumentMetadata)
            .filter(DocumentMetadata.filename == file.filename)
            .first()
        )
        if existing and existing.status == DocumentStatus.READY:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"File '{file.filename}' is already indexed. "
                    f"Use PUT /api/v1/documents/{file.filename} to replace."
                ),
            )
        if existing and existing.status != DocumentStatus.READY:
            logger.info(
                "cleaning_up_stale_document: %s (status=%s)",
                file.filename,
                existing.status,
            )
            db.query(DocumentChunk).filter(
                DocumentChunk.document_id == existing.id
            ).delete(synchronize_session=False)
            db.delete(existing)
            db.commit()
    finally:
        db.close()

    if storage.exists(file.filename):
        logger.info("removing_orphan_file: %s", file.filename)
        storage.delete(file.filename)

    try:
        stored_path = storage.save(file.filename, file.file)
    except Exception as e:
        logger.error("file_save_failed: %s", e)
        raise HTTPException(
            status_code=500, detail=f"Failed to save file: {e!s}"
        ) from e
    finally:
        file.file.close()

    file_path = stored_path

    db = SessionLocal()
    try:
        doc_meta = DocumentMetadata(
            filename=file.filename,
            file_path=str(file_path),
            file_type=file_ext.lstrip("."),
            status=DocumentStatus.UPLOADED,
        )
        db.add(doc_meta)
        db.commit()
    finally:
        db.close()

    task = process_file_for_embedding.delay(str(file_path), file.filename)

    db = SessionLocal()
    try:
        doc = (
            db.query(DocumentMetadata)
            .filter(DocumentMetadata.filename == file.filename)
            .first()
        )
        if doc:
            doc.celery_task_id = task.id
            doc.status = DocumentStatus.PROCESSING
            doc.updated_at = datetime.utcnow()
            db.commit()
    finally:
        db.close()

    return JSONResponse(
        status_code=202,
        content={
            "filename": file.filename,
            "size": os.path.getsize(file_path),
            "path": str(file_path),
            "task_id": task.id,
            "status": DocumentStatus.PROCESSING,
            "status_url": f"/api/v1/documents/{file.filename}/status",
            "message": "File accepted and queued for processing",
        },
    )


@router.put("/{filename}", status_code=202)
async def replace_existing_document(
    filename: str, file: UploadFile | None = File(None)
):  # noqa: B008
    if not filename or not filename.strip():
        raise HTTPException(
            status_code=400,
            detail=(
                "'filename' is required in the path parameter and a file "
                "is required in the request body as multipart form field 'file'. "
                "The path filename must match the uploaded file name."
            ),
        )
    if file is None or not getattr(file, "filename", None):
        raise HTTPException(
            status_code=400,
            detail=(
                "No file provided. Send the file in the request body "
                "as multipart form field 'file'. Also provide 'filename' "
                "in the path parameter; the path filename must match "
                "the uploaded file name."
            ),
        )
    if file.filename != filename:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Filename in path ('{filename}') must match uploaded "
                f"file name ('{file.filename}'). Provide the same name "
                "in the path and in the uploaded file."
            ),
        )

    file_ext = Path(filename).suffix.lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"File type '{file_ext}' not allowed. "
                f"Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
            ),
        )

    storage = get_storage()

    try:
        stored_path = storage.save(filename, file.file)
    except Exception as e:
        logger.error("replacement_file_save_failed: %s", e)
        raise HTTPException(
            status_code=500, detail=f"Failed to save file: {e!s}"
        ) from e
    finally:
        file.file.close()

    file_path = stored_path

    task = replace_document.delay(str(file_path), filename)

    db = SessionLocal()
    try:
        doc = (
            db.query(DocumentMetadata)
            .filter(DocumentMetadata.filename == filename)
            .first()
        )
        if doc:
            doc.celery_task_id = task.id
            doc.status = DocumentStatus.REPLACING
            doc.file_path = str(file_path)
            doc.last_error = None
            doc.updated_at = datetime.utcnow()
        else:
            doc = DocumentMetadata(
                filename=filename,
                file_path=str(file_path),
                file_type=file_ext.lstrip("."),
                status=DocumentStatus.REPLACING,
                celery_task_id=task.id,
            )
            db.add(doc)
        db.commit()
    finally:
        db.close()

    return JSONResponse(
        status_code=202,
        content={
            "filename": filename,
            "size": os.path.getsize(file_path),
            "path": str(file_path),
            "task_id": task.id,
            "status": DocumentStatus.REPLACING,
            "status_url": f"/api/v1/documents/{filename}/status",
            "message": "File accepted and queued for replacement processing",
        },
    )


@router.delete("/{filename}", status_code=202)
async def delete_document(filename: str):
    db = SessionLocal()
    try:
        doc = (
            db.query(DocumentMetadata)
            .filter(DocumentMetadata.filename == filename)
            .first()
        )
    finally:
        db.close()

    if not doc:
        raise HTTPException(
            status_code=404,
            detail=f"File '{filename}' is not indexed.",
        )

    task = delete_by_filename.delay(filename)

    db = SessionLocal()
    try:
        doc = (
            db.query(DocumentMetadata)
            .filter(DocumentMetadata.filename == filename)
            .first()
        )
        if doc:
            doc.celery_task_id = task.id
            doc.status = DocumentStatus.DELETING
            doc.last_error = None
            doc.updated_at = datetime.utcnow()
            db.commit()
    finally:
        db.close()

    return JSONResponse(
        status_code=202,
        content={
            "filename": filename,
            "task_id": task.id,
            "status": DocumentStatus.DELETING,
            "status_url": f"/api/v1/documents/{filename}/status",
            "message": "Delete accepted and queued for processing",
        },
    )


@router.get("/{filename}/status")
async def get_document_status(filename: str):
    db = SessionLocal()
    try:
        doc = (
            db.query(DocumentMetadata)
            .filter(DocumentMetadata.filename == filename)
            .first()
        )
    finally:
        db.close()

    if not doc:
        raise HTTPException(
            status_code=404,
            detail=f"No record found for '{filename}'.",
        )

    return {
        "filename": doc.filename,
        "status": doc.status,
        "celery_task_id": doc.celery_task_id,
        "last_error": doc.last_error,
        "chunk_count": doc.chunk_count,
        "created_at": doc.created_at.isoformat() if doc.created_at else None,
        "updated_at": doc.updated_at.isoformat() if doc.updated_at else None,
    }


@router.post("/search")
async def search_documents(request: SearchRequest):
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="query must be a non-empty string")

    try:
        results = retrieve_with_source(
            request.query, k=request.top_k, score_threshold=request.score_threshold
        )
    except FileNotFoundError:
        return JSONResponse(
            status_code=200,
            content={
                "query": request.query,
                "top_k": request.top_k,
                "results": [],
                "message": (
                    "No documents have been indexed yet. "
                    "Please upload and process at least one document before searching."
                ),
            },
        )

    return {"query": request.query, "top_k": request.top_k, "results": results}
