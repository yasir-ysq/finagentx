import os
import shutil
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from src.db.database import SessionLocal
from src.db.models import DocumentMetadata, DocumentStatus
from src.embeddings.retriever import INDEX_PATH as FAISS_INDEX_PATH
from src.embeddings.retriever import retrieve_with_source
from src.file_types import ALLOWED_EXTENSIONS
from src.logging_config import get_logger
from src.workers.tasks import delete_by_filename, process_file_for_embedding, replace_document

logger = get_logger(__name__)

router = APIRouter()

UPLOAD_DIR = Path("data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


class SearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=5, ge=1, le=50)


@router.post("/", status_code=202)
async def create_document(file: UploadFile = File(...)):
    file_ext = Path(file.filename).suffix.lower()

    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{file_ext}' not allowed. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    file_path = UPLOAD_DIR / file.filename

    if file_path.exists():
        raise HTTPException(
            status_code=409,
            detail=f"File '{file.filename}' already exists. Use PUT /api/v1/documents/{file.filename} to replace.",
        )

    db = SessionLocal()
    try:
        indexed = db.query(DocumentMetadata.id).filter(DocumentMetadata.filename == file.filename).first() is not None
    finally:
        db.close()

    if indexed:
        raise HTTPException(
            status_code=409,
            detail=f"File '{file.filename}' is already indexed. Use PUT /api/v1/documents/{file.filename} to replace.",
        )

    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        logger.error("file_save_failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")
    finally:
        file.file.close()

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
        doc = db.query(DocumentMetadata).filter(DocumentMetadata.filename == file.filename).first()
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
async def replace_existing_document(filename: str, file: UploadFile | None = File(None)):
    if not filename or not filename.strip():
        raise HTTPException(
            status_code=400,
            detail=(
                "'filename' is required in the path parameter and a file is required in the request body as multipart form field 'file'. "
                "The path filename must match the uploaded file name."
            ),
        )
    if file is None or not getattr(file, "filename", None):
        raise HTTPException(
            status_code=400,
            detail=(
                "No file provided. Send the file in the request body as multipart form field 'file'. "
                "Also provide 'filename' in the path parameter; the path filename must match the uploaded file name."
            ),
        )
    if file.filename != filename:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Filename in path ('{filename}') must match uploaded file name ('{file.filename}'). "
                "Provide the same name in the path and in the uploaded file."
            ),
        )

    file_ext = Path(filename).suffix.lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{file_ext}' not allowed. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    db = SessionLocal()
    try:
        indexed = db.query(DocumentMetadata.id).filter(DocumentMetadata.filename == filename).first() is not None
    finally:
        db.close()

    if not indexed:
        raise HTTPException(
            status_code=404,
            detail=f"File '{filename}' is not indexed. Use POST /api/v1/documents to add it first.",
        )

    file_path = UPLOAD_DIR / filename

    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        logger.error("replacement_file_save_failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")
    finally:
        file.file.close()

    task = replace_document.delay(str(file_path), filename)

    db = SessionLocal()
    try:
        doc = db.query(DocumentMetadata).filter(DocumentMetadata.filename == filename).first()
        if doc:
            doc.celery_task_id = task.id
            doc.status = DocumentStatus.REPLACING
            doc.last_error = None
            doc.updated_at = datetime.utcnow()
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
        doc = db.query(DocumentMetadata).filter(DocumentMetadata.filename == filename).first()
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
        doc = db.query(DocumentMetadata).filter(DocumentMetadata.filename == filename).first()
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
        doc = db.query(DocumentMetadata).filter(DocumentMetadata.filename == filename).first()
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

    if not FAISS_INDEX_PATH.exists():
        return {"query": request.query, "top_k": request.top_k, "results": []}

    results = retrieve_with_source(request.query, k=request.top_k)
    return {"query": request.query, "top_k": request.top_k, "results": results}
