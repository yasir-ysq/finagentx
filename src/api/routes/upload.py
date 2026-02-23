import os
import shutil
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from src.db.database import SessionLocal, init_db
from src.db.models import DocumentMetadata
from src.workers.tasks import process_file_for_embedding

router = APIRouter()

UPLOAD_DIR = Path("data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".csv", ".xlsx", ".xls"}


@router.post("/")
async def upload_file(file: UploadFile = File(...)):
    """
    Upload a file to the server.
    
    Supported file types: PDF, TXT, CSV, XLSX, XLS
    """
    file_ext = Path(file.filename).suffix.lower()
    
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{file_ext}' not allowed. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    file_path = UPLOAD_DIR / file.filename

    if file_path.exists():
        raise HTTPException(
            status_code=409,
            detail=f"File '{file.filename}' already exists. Use PUT /api/v1/documents/{file.filename} to replace an existing indexed file.",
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
            detail=f"File '{file.filename}' is already indexed. Use PUT /api/v1/documents/{file.filename} to replace an existing indexed file.",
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
        "message": "File uploaded successfully and queued for processing"
    }
