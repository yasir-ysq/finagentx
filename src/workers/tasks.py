"""
Celery tasks for file processing and embedding generation.
"""

from datetime import datetime
from pathlib import Path

import pandas as pd
import PyPDF2
from celery import shared_task
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from db.database import SessionLocal
from db.models import DocumentChunk, DocumentMetadata, DocumentStatus
from embeddings import INDEX_PATH, get_embeddings
from file_types import ALLOWED_EXTENSIONS, PLAINTEXT_EXTENSIONS
from logging_config import get_logger
from storage import get_storage

logger = get_logger(__name__)


def load_text_from_pdf(file_path: str) -> str:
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

    if ext not in ALLOWED_EXTENSIONS:
        logger.error("unsupported file type: %s", ext)
        raise ValueError(f"Unsupported file type: {ext}")

    # pdf is currently disabled
    if ext == ".pdf":
        return load_text_from_pdf(file_path)
    elif ext == ".csv":
        return load_text_from_csv(file_path)
    # excel is currently disabled
    elif ext in {".xlsx", ".xls"}:
        return load_text_from_excel(file_path)
    elif ext in PLAINTEXT_EXTENSIONS:
        return path.read_text()
    raise ValueError(f"Unsupported file type: {ext}")


def update_document_status(
    filename: str,
    status: str,
    last_error: str | None = None,
    chunk_count: int | None = None,
):
    db = SessionLocal()
    try:
        doc = (
            db.query(DocumentMetadata)
            .filter(DocumentMetadata.filename == filename)
            .first()
        )
        if doc:
            doc.status = status
            doc.last_error = last_error
            doc.updated_at = datetime.utcnow()
            if chunk_count is not None:
                doc.chunk_count = chunk_count
            db.commit()
    finally:
        db.close()


def save_document_chunks(
    file_path: str, filename: str, split_docs: list[Document]
) -> int:
    db = SessionLocal()
    try:
        doc_metadata = (
            db.query(DocumentMetadata)
            .filter(DocumentMetadata.filename == filename)
            .first()
        )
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
        return doc_metadata.id
    finally:
        db.close()


def delete_documents_from_faiss(filename: str) -> dict:
    embeddings = get_embeddings()
    if not INDEX_PATH.exists() or not any(INDEX_PATH.iterdir()):
        return {"faiss": "missing_index", "vectors_deleted": 0}

    vector_store = FAISS.load_local(
        str(INDEX_PATH), embeddings, allow_dangerous_deserialization=True
    )

    ids_to_delete: list[str] = []
    try:
        docstore_dict = getattr(vector_store.docstore, "_dict", {})
        for doc_id, doc in docstore_dict.items():
            if getattr(doc, "metadata", {}).get("filename") == filename:
                ids_to_delete.append(doc_id)
    except Exception:
        ids_to_delete = []

    if not ids_to_delete:
        return {"faiss": "no_match", "vectors_deleted": 0}

    deleted = 0
    if hasattr(vector_store, "delete"):
        vector_store.delete(ids_to_delete)
        deleted = len(ids_to_delete)
        vector_store.save_local(str(INDEX_PATH))
        return {"faiss": "deleted", "vectors_deleted": deleted}

    remaining_docs: list[Document] = []
    docstore_dict = getattr(vector_store.docstore, "_dict", {})
    for doc_id, doc in docstore_dict.items():
        if doc_id not in set(ids_to_delete):
            remaining_docs.append(doc)

    rebuilt = (
        FAISS.from_documents(remaining_docs, embeddings) if remaining_docs else None
    )
    INDEX_PATH.mkdir(parents=True, exist_ok=True)
    if rebuilt is not None:
        rebuilt.save_local(str(INDEX_PATH))
    else:
        for p in INDEX_PATH.glob("*"):
            if p.is_file():
                p.unlink(missing_ok=True)

    deleted = len(ids_to_delete)
    return {"faiss": "rebuilt", "vectors_deleted": deleted}


def delete_chunks_from_db(filename: str) -> dict:
    db = SessionLocal()
    try:
        metas = (
            db.query(DocumentMetadata)
            .filter(DocumentMetadata.filename == filename)
            .all()
        )
        if not metas:
            return {"db": "no_match", "chunks_deleted": 0}

        doc_ids = [m.id for m in metas]
        chunks_deleted = (
            db.query(DocumentChunk)
            .filter(DocumentChunk.document_id.in_(doc_ids))
            .delete(synchronize_session=False)
        )
        db.commit()
        return {"db": "chunks_deleted", "chunks_deleted": int(chunks_deleted)}
    finally:
        db.close()


def delete_documents_from_db(filename: str) -> dict:
    db = SessionLocal()
    try:
        metas = (
            db.query(DocumentMetadata)
            .filter(DocumentMetadata.filename == filename)
            .all()
        )
        if not metas:
            return {"db": "no_match", "documents_deleted": 0, "chunks_deleted": 0}

        doc_ids = [m.id for m in metas]
        chunks_deleted = (
            db.query(DocumentChunk)
            .filter(DocumentChunk.document_id.in_(doc_ids))
            .delete(synchronize_session=False)
        )
        documents_deleted = (
            db.query(DocumentMetadata)
            .filter(DocumentMetadata.id.in_(doc_ids))
            .delete(synchronize_session=False)
        )
        db.commit()
        return {
            "db": "deleted",
            "documents_deleted": int(documents_deleted),
            "chunks_deleted": int(chunks_deleted),
        }
    finally:
        db.close()


def delete_file_from_storage(filename: str) -> dict:
    storage = get_storage()
    path = storage.get_path(filename)
    try:
        deleted = storage.delete(filename)
        if deleted:
            return {"file": "deleted", "path": path}
        return {"file": "missing", "path": path}
    except Exception as exc:
        logger.error("file_delete_failed: %s %s", path, exc)
        return {"file": "error", "path": path, "error": str(exc)}


def process_file_for_embedding_impl(file_path: str, filename: str) -> dict:
    text = extract_text(file_path)
    if not text.strip():
        return {
            "status": "skipped",
            "filename": filename,
            "reason": "No text extracted",
        }

    doc = Document(
        page_content=text, metadata={"source": file_path, "filename": filename}
    )

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    split_docs = text_splitter.split_documents([doc])

    doc_id = save_document_chunks(file_path, filename, split_docs)
    for idx, chunk_doc in enumerate(split_docs):
        chunk_doc.metadata["document_id"] = doc_id
        chunk_doc.metadata["chunk_index"] = idx

    embeddings = get_embeddings()

    if INDEX_PATH.exists() and any(INDEX_PATH.iterdir()):
        vector_store = FAISS.load_local(
            str(INDEX_PATH), embeddings, allow_dangerous_deserialization=True
        )
        vector_store.add_documents(split_docs)
    else:
        vector_store = FAISS.from_documents(split_docs, embeddings)

    INDEX_PATH.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(INDEX_PATH))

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
    try:
        update_document_status(filename, DocumentStatus.PROCESSING)
        result = process_file_for_embedding_impl(file_path, filename)
        update_document_status(
            filename, DocumentStatus.READY, chunk_count=result.get("chunks_added", 0)
        )
        return result

    except Exception as exc:
        logger.exception(
            "process_file_task_error: %s (retry %d)", exc, self.request.retries
        )
        if self.request.retries >= self.max_retries:
            update_document_status(filename, DocumentStatus.FAILED, last_error=str(exc))
        else:
            update_document_status(
                filename, DocumentStatus.PROCESSING, last_error=str(exc)
            )
        self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def delete_by_filename(self, filename: str) -> dict:
    try:
        faiss_result = delete_documents_from_faiss(filename)
        file_result = delete_file_from_storage(filename)
        db_result = delete_documents_from_db(filename)

        return {
            "status": "success",
            "filename": filename,
            **db_result,
            **faiss_result,
            **file_result,
        }
    except Exception as exc:
        logger.exception("delete_task_error: %s (retry %d)", exc, self.request.retries)
        if self.request.retries >= self.max_retries:
            update_document_status(filename, DocumentStatus.FAILED, last_error=str(exc))
        else:
            update_document_status(
                filename, DocumentStatus.DELETING, last_error=str(exc)
            )
        self.retry(exc=exc)


def ingest_raw_content_impl(content: str, source_id: str, extra_metadata: dict) -> dict:
    """Process raw text content directly, without reading from a file."""
    if not content.strip():
        return {
            "status": "skipped",
            "source_id": source_id,
            "reason": "No text extracted",
        }

    # Upsert: clear stale vectors and chunks so re-syncing an event is safe
    delete_documents_from_faiss(source_id)
    delete_chunks_from_db(source_id)

    doc = Document(
        page_content=content,
        metadata={"source": source_id, "filename": source_id, **extra_metadata},
    )

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    split_docs = text_splitter.split_documents([doc])

    doc_id = save_document_chunks(f"connector://{source_id}", source_id, split_docs)
    for idx, chunk_doc in enumerate(split_docs):
        chunk_doc.metadata["document_id"] = doc_id
        chunk_doc.metadata["chunk_index"] = idx

    embeddings = get_embeddings()

    if INDEX_PATH.exists() and any(INDEX_PATH.iterdir()):
        vector_store = FAISS.load_local(
            str(INDEX_PATH), embeddings, allow_dangerous_deserialization=True
        )
        vector_store.add_documents(split_docs)
    else:
        vector_store = FAISS.from_documents(split_docs, embeddings)

    INDEX_PATH.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(INDEX_PATH))

    return {
        "status": "success",
        "source_id": source_id,
        "chunks_added": len(split_docs),
        "document_id": doc_id,
    }


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def ingest_raw_content(
    self, content: str, source_id: str, extra_metadata: dict
) -> dict:
    """
    Ingest raw text content (e.g. calendar events) directly into FAISS without file I/O.

    Args:
        content: Plain-text content to embed
        source_id: Stable unique identifier (e.g. 'google_calendar:event_abc123')
        extra_metadata: Additional metadata to store alongside the chunks

    Returns:
        dict with processing results
    """
    try:
        update_document_status(source_id, DocumentStatus.PROCESSING)
        result = ingest_raw_content_impl(content, source_id, extra_metadata)
        update_document_status(
            source_id, DocumentStatus.READY, chunk_count=result.get("chunks_added", 0)
        )
        return result
    except Exception as exc:
        logger.exception(
            "ingest_raw_content_task_error: %s (retry %d)", exc, self.request.retries
        )
        if self.request.retries >= self.max_retries:
            update_document_status(
                source_id, DocumentStatus.FAILED, last_error=str(exc)
            )
        else:
            update_document_status(
                source_id, DocumentStatus.PROCESSING, last_error=str(exc)
            )
        self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def replace_document(self, file_path: str, filename: str) -> dict:
    try:
        update_document_status(filename, DocumentStatus.REPLACING)

        faiss_result = delete_documents_from_faiss(filename)
        delete_chunks_from_db(filename)
        process_result = process_file_for_embedding_impl(file_path, filename)
        update_document_status(
            filename,
            DocumentStatus.READY,
            chunk_count=process_result.get("chunks_added", 0),
        )

        return {
            "status": "success",
            "filename": filename,
            "replace": True,
            **faiss_result,
            **process_result,
        }
    except Exception as exc:
        logger.exception("replace_task_error: %s (retry %d)", exc, self.request.retries)
        if self.request.retries >= self.max_retries:
            update_document_status(filename, DocumentStatus.FAILED, last_error=str(exc))
        else:
            update_document_status(
                filename, DocumentStatus.REPLACING, last_error=str(exc)
            )
        self.retry(exc=exc)
