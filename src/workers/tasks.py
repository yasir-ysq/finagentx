"""
Celery tasks for file processing and embedding generation.
"""
import os
from pathlib import Path

from celery import shared_task
from datetime import datetime

from src.db.database import SessionLocal
from src.db.models import DocumentChunk, DocumentMetadata, DocumentStatus
from src.file_types import ALLOWED_EXTENSIONS, PLAINTEXT_EXTENSIONS
from src.logging_config import get_logger
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
import PyPDF2
import pandas as pd

logger = get_logger(__name__)

INDEX_PATH = Path(__file__).resolve().parent.parent / "embeddings" / "faiss_index"
UPLOAD_DIR = Path("data/uploads")


def load_text_from_pdf(file_path: str) -> str:
    log = logger.bind(file_path=file_path)
    log.debug("loading_text_from_pdf")
    text = ""
    with open(file_path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            text += page.extract_text() + "\n"
    return text


def load_text_from_csv(file_path: str) -> str:
    df = pd.read_csv(file_path)
    return df.to_string()


def load_text_from_excel(file_path: str) -> str:
    df = pd.read_excel(file_path)
    return df.to_string()


def extract_text(file_path: str) -> str:
    """Extract text from a file based on its extension."""
    path = Path(file_path)
    ext = path.suffix.lower()
    log = logger.bind(file_path=file_path, file_ext=ext)

    if ext not in ALLOWED_EXTENSIONS:
        log.error("extract_unsupported_type")
        raise ValueError(f"Unsupported file type: {ext}")

    log.debug("extracting_text")
    if ext == ".pdf":
        return load_text_from_pdf(file_path)
    elif ext == ".csv":
        return load_text_from_csv(file_path)
    elif ext in {".xlsx", ".xls"}:
        return load_text_from_excel(file_path)
    elif ext in PLAINTEXT_EXTENSIONS:
        return path.read_text()
    raise ValueError(f"Unsupported file type: {ext}")


def update_document_status(filename: str, status: str, last_error: str = None, chunk_count: int = None):
    log = logger.bind(filename=filename, new_status=status)
    db = SessionLocal()
    try:
        doc = db.query(DocumentMetadata).filter(DocumentMetadata.filename == filename).first()
        if doc:
            doc.status = status
            doc.last_error = last_error
            doc.updated_at = datetime.utcnow()
            if chunk_count is not None:
                doc.chunk_count = chunk_count
            db.commit()
            log.info("document_status_updated", chunk_count=chunk_count)
        else:
            log.warning("document_status_update_skipped_not_found")
    finally:
        db.close()


def save_document_chunks(file_path: str, filename: str, split_docs: list[Document]) -> int:
    log = logger.bind(filename=filename, chunk_count=len(split_docs))
    db = SessionLocal()
    try:
        doc_metadata = db.query(DocumentMetadata).filter(DocumentMetadata.filename == filename).first()
        if not doc_metadata:
            file_type = Path(file_path).suffix.lower().lstrip(".")
            doc_metadata = DocumentMetadata(
                filename=filename,
                file_path=file_path,
                file_type=file_type,
                chunk_count=len(split_docs),
                status=DocumentStatus.PROCESSING,
            )
            db.add(doc_metadata)
            db.flush()
        else:
            doc_metadata.chunk_count = len(split_docs)
            doc_metadata.updated_at = datetime.utcnow()
            db.flush()

        for idx, chunk_doc in enumerate(split_docs):
            chunk = DocumentChunk(
                document_id=doc_metadata.id,
                chunk_index=idx,
                content=chunk_doc.page_content,
            )
            db.add(chunk)

        db.commit()
        db.refresh(doc_metadata)
        log.info("chunks_saved_to_db", document_id=doc_metadata.id)
        return doc_metadata.id
    finally:
        db.close()


def delete_documents_from_faiss(filename: str) -> dict:
    log = logger.bind(filename=filename)
    embeddings = OpenAIEmbeddings()
    if not INDEX_PATH.exists():
        log.warning("faiss_index_missing")
        return {"faiss": "missing_index", "vectors_deleted": 0}

    vector_store = FAISS.load_local(str(INDEX_PATH), embeddings, allow_dangerous_deserialization=True)

    ids_to_delete: list[str] = []
    try:
        docstore_dict = getattr(vector_store.docstore, "_dict", {})
        for doc_id, doc in docstore_dict.items():
            if getattr(doc, "metadata", {}).get("filename") == filename:
                ids_to_delete.append(doc_id)
    except Exception:
        ids_to_delete = []

    if not ids_to_delete:
        log.info("faiss_no_vectors_matched")
        return {"faiss": "no_match", "vectors_deleted": 0}

    deleted = 0
    if hasattr(vector_store, "delete"):
        vector_store.delete(ids_to_delete)
        deleted = len(ids_to_delete)
        vector_store.save_local(str(INDEX_PATH))
        log.info("faiss_vectors_deleted", vectors_deleted=deleted)
        return {"faiss": "deleted", "vectors_deleted": deleted}

    remaining_docs: list[Document] = []
    docstore_dict = getattr(vector_store.docstore, "_dict", {})
    for doc_id, doc in docstore_dict.items():
        if doc_id not in set(ids_to_delete):
            remaining_docs.append(doc)

    rebuilt = FAISS.from_documents(remaining_docs, embeddings) if remaining_docs else None
    INDEX_PATH.mkdir(parents=True, exist_ok=True)
    if rebuilt is not None:
        rebuilt.save_local(str(INDEX_PATH))
    else:
        for p in INDEX_PATH.glob("*"):
            if p.is_file():
                p.unlink(missing_ok=True)

    deleted = len(ids_to_delete)
    log.info("faiss_index_rebuilt", vectors_deleted=deleted)
    return {"faiss": "rebuilt", "vectors_deleted": deleted}


def delete_chunks_from_db(filename: str) -> dict:
    log = logger.bind(filename=filename)
    db = SessionLocal()
    try:
        metas = db.query(DocumentMetadata).filter(DocumentMetadata.filename == filename).all()
        if not metas:
            log.info("delete_chunks_no_match")
            return {"db": "no_match", "chunks_deleted": 0}

        doc_ids = [m.id for m in metas]
        chunks_deleted = db.query(DocumentChunk).filter(DocumentChunk.document_id.in_(doc_ids)).delete(synchronize_session=False)
        db.commit()
        log.info("chunks_deleted_from_db", chunks_deleted=int(chunks_deleted))
        return {"db": "chunks_deleted", "chunks_deleted": int(chunks_deleted)}
    finally:
        db.close()


def delete_documents_from_db(filename: str) -> dict:
    log = logger.bind(filename=filename)
    db = SessionLocal()
    try:
        metas = db.query(DocumentMetadata).filter(DocumentMetadata.filename == filename).all()
        if not metas:
            log.info("delete_documents_no_match")
            return {"db": "no_match", "documents_deleted": 0, "chunks_deleted": 0}

        doc_ids = [m.id for m in metas]
        chunks_deleted = db.query(DocumentChunk).filter(DocumentChunk.document_id.in_(doc_ids)).delete(synchronize_session=False)
        documents_deleted = db.query(DocumentMetadata).filter(DocumentMetadata.id.in_(doc_ids)).delete(synchronize_session=False)
        db.commit()
        log.info("documents_deleted_from_db", documents_deleted=int(documents_deleted), chunks_deleted=int(chunks_deleted))
        return {"db": "deleted", "documents_deleted": int(documents_deleted), "chunks_deleted": int(chunks_deleted)}
    finally:
        db.close()


def delete_file_from_disk(filename: str) -> dict:
    log = logger.bind(filename=filename)
    file_path = UPLOAD_DIR / filename
    try:
        if file_path.exists():
            file_path.unlink()
            log.info("file_deleted_from_disk", path=str(file_path))
            return {"file": "deleted", "path": str(file_path)}
        log.warning("file_not_found_on_disk", path=str(file_path))
        return {"file": "missing", "path": str(file_path)}
    except Exception as exc:
        log.error("file_delete_failed", path=str(file_path), error=str(exc))
        return {"file": "error", "path": str(file_path), "error": str(exc)}


def process_file_for_embedding_impl(file_path: str, filename: str) -> dict:
    log = logger.bind(filename=filename, file_path=file_path)
    text = extract_text(file_path)
    if not text.strip():
        log.warning("embedding_skipped_no_text")
        return {"status": "skipped", "filename": filename, "reason": "No text extracted"}

    doc = Document(page_content=text, metadata={"source": file_path, "filename": filename})

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    split_docs = text_splitter.split_documents([doc])

    doc_id = save_document_chunks(file_path, filename, split_docs)
    for idx, chunk_doc in enumerate(split_docs):
        chunk_doc.metadata["document_id"] = doc_id
        chunk_doc.metadata["chunk_index"] = idx

    embeddings = OpenAIEmbeddings()

    if INDEX_PATH.exists():
        vector_store = FAISS.load_local(str(INDEX_PATH), embeddings, allow_dangerous_deserialization=True)
        vector_store.add_documents(split_docs)
    else:
        vector_store = FAISS.from_documents(split_docs, embeddings)

    INDEX_PATH.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(INDEX_PATH))

    log.info("embedding_completed", chunks_added=len(split_docs), document_id=doc_id)
    return {
        "status": "success",
        "filename": filename,
        "chunks_added": len(split_docs),
        "document_id": doc_id,
    }


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_file_for_embedding(self, file_path: str, filename: str) -> dict:
    """
    Process a file and add it to the FAISS index.
    
    Args:
        file_path: Path to the uploaded file
        filename: Original filename
        
    Returns:
        dict with processing results
    """
    log = logger.bind(filename=filename, file_path=file_path)
    try:
        update_document_status(filename, DocumentStatus.PROCESSING)
        result = process_file_for_embedding_impl(file_path, filename)
        update_document_status(filename, DocumentStatus.READY, chunk_count=result.get("chunks_added", 0))
        log.info("process_file_task_succeeded", chunks=result.get("chunks_added", 0))
        return result

    except Exception as exc:
        log.error("process_file_task_error", error=str(exc), retry=self.request.retries)
        if self.request.retries >= self.max_retries:
            update_document_status(filename, DocumentStatus.FAILED, last_error=str(exc))
        self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def delete_by_filename(self, filename: str) -> dict:
    log = logger.bind(filename=filename)
    try:
        faiss_result = delete_documents_from_faiss(filename)
        file_result = delete_file_from_disk(filename)
        db_result = delete_documents_from_db(filename)

        log.info("delete_task_succeeded")
        return {
            "status": "success",
            "filename": filename,
            **db_result,
            **faiss_result,
            **file_result,
        }
    except Exception as exc:
        log.error("delete_task_error", error=str(exc), retry=self.request.retries)
        if self.request.retries >= self.max_retries:
            update_document_status(filename, DocumentStatus.FAILED, last_error=str(exc))
        self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def replace_document(self, file_path: str, filename: str) -> dict:
    log = logger.bind(filename=filename, file_path=file_path)
    try:
        update_document_status(filename, DocumentStatus.REPLACING)

        db = SessionLocal()
        try:
            exists = db.query(DocumentMetadata.id).filter(DocumentMetadata.filename == filename).first() is not None
        finally:
            db.close()

        if not exists:
            raise ValueError(
                f"Cannot replace '{filename}' because it is not indexed. Use POST /api/v1/documents to add it first."
            )

        faiss_result = delete_documents_from_faiss(filename)
        delete_chunks_from_db(filename)
        process_result = process_file_for_embedding_impl(file_path, filename)
        update_document_status(filename, DocumentStatus.READY, chunk_count=process_result.get("chunks_added", 0))

        log.info("replace_task_succeeded", chunks=process_result.get("chunks_added", 0))
        return {
            "status": "success",
            "filename": filename,
            "replace": True,
            **faiss_result,
            **process_result,
        }
    except Exception as exc:
        log.error("replace_task_error", error=str(exc), retry=self.request.retries)
        if self.request.retries >= self.max_retries:
            update_document_status(filename, DocumentStatus.FAILED, last_error=str(exc))
        self.retry(exc=exc)
