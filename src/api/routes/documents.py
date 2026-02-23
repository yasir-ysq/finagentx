import os
import shutil
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from src.db.database import SessionLocal, init_db
from src.db.models import DocumentMetadata
from src.embeddings.retriever import INDEX_PATH as FAISS_INDEX_PATH
from src.embeddings.retriever import retrieve_with_source
from src.workers.tasks import delete_by_filename, process_file_for_embedding, replace_document

router = APIRouter()

UPLOAD_DIR = Path("data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".csv", ".xlsx", ".xls"}


class SearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=5, ge=1, le=50)


@router.post("/")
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

    init_db()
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
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")
    finally:
        file.file.close()

    task = process_file_for_embedding.delay(str(file_path), file.filename)

    return {
        "filename": file.filename,
        "size": os.path.getsize(file_path),
        "path": str(file_path),
        "task_id": task.id,
        "message": "File uploaded successfully and queued for processing",
    }


@router.put("/{filename}")
async def replace_existing_document(filename: str, file: UploadFile = File(...)):
    if file.filename != filename:
        raise HTTPException(
            status_code=400,
            detail=f"Filename in path ('{filename}') must match uploaded file name ('{file.filename}').",
        )

    file_ext = Path(filename).suffix.lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{file_ext}' not allowed. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    init_db()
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
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")
    finally:
        file.file.close()

    task = replace_document.delay(str(file_path), filename)

    return {
        "filename": filename,
        "size": os.path.getsize(file_path),
        "path": str(file_path),
        "task_id": task.id,
        "message": "File uploaded successfully and queued for replacement processing",
    }


@router.delete("/{filename}")
async def delete_document(filename: str):
    task = delete_by_filename.delay(filename)
    return {
        "filename": filename,
        "task_id": task.id,
        "message": "Delete queued successfully",
    }


@router.post("/search")
async def search_documents(request: SearchRequest):
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="query must be a non-empty string")

    if not FAISS_INDEX_PATH.exists():
        return {"query": request.query, "top_k": request.top_k, "results": []}

    results = retrieve_with_source(request.query, k=request.top_k)
    return {"query": request.query, "top_k": request.top_k, "results": results}
