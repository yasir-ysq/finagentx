"""
Celery tasks for file processing and embedding generation.
"""
import os
from pathlib import Path

from celery import shared_task
from src.db.database import SessionLocal, init_db
from src.db.models import DocumentChunk, DocumentMetadata
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
import PyPDF2
import pandas as pd

INDEX_PATH = Path(__file__).resolve().parent.parent / "embeddings" / "faiss_index"
UPLOAD_DIR = Path("data/uploads")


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

    if ext == ".pdf":
        return load_text_from_pdf(file_path)
    elif ext == ".csv":
        return load_text_from_csv(file_path)
    elif ext in {".xlsx", ".xls"}:
        return load_text_from_excel(file_path)
    elif ext == ".txt":
        return path.read_text()
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def save_document_metadata(file_path: str, filename: str, split_docs: list[Document]) -> int:
    db = SessionLocal()
    try:
        file_type = Path(file_path).suffix.lower().lstrip(".")
        doc_metadata = DocumentMetadata(
            filename=filename,
            file_path=file_path,
            file_type=file_type,
            chunk_count=len(split_docs),
        )
        db.add(doc_metadata)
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
    embeddings = OpenAIEmbeddings()
    if not INDEX_PATH.exists():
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

    rebuilt = FAISS.from_documents(remaining_docs, embeddings) if remaining_docs else None
    INDEX_PATH.mkdir(parents=True, exist_ok=True)
    if rebuilt is not None:
        rebuilt.save_local(str(INDEX_PATH))
    else:
        for p in INDEX_PATH.glob("*"):
            if p.is_file():
                p.unlink(missing_ok=True)

    deleted = len(ids_to_delete)
    return {"faiss": "rebuilt", "vectors_deleted": deleted}


def delete_documents_from_db(filename: str) -> dict:
    db = SessionLocal()
    try:
        metas = db.query(DocumentMetadata).filter(DocumentMetadata.filename == filename).all()
        if not metas:
            return {"db": "no_match", "documents_deleted": 0, "chunks_deleted": 0}

        doc_ids = [m.id for m in metas]
        chunks_deleted = db.query(DocumentChunk).filter(DocumentChunk.document_id.in_(doc_ids)).delete(synchronize_session=False)
        documents_deleted = db.query(DocumentMetadata).filter(DocumentMetadata.id.in_(doc_ids)).delete(synchronize_session=False)
        db.commit()
        return {"db": "deleted", "documents_deleted": int(documents_deleted), "chunks_deleted": int(chunks_deleted)}
    finally:
        db.close()


def delete_file_from_disk(filename: str) -> dict:
    file_path = UPLOAD_DIR / filename
    try:
        if file_path.exists():
            file_path.unlink()
            return {"file": "deleted", "path": str(file_path)}
        return {"file": "missing", "path": str(file_path)}
    except Exception as exc:
        return {"file": "error", "path": str(file_path), "error": str(exc)}


def process_file_for_embedding_impl(file_path: str, filename: str) -> dict:
    text = extract_text(file_path)
    if not text.strip():
        return {"status": "skipped", "filename": filename, "reason": "No text extracted"}

    doc = Document(page_content=text, metadata={"source": file_path, "filename": filename})

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    split_docs = text_splitter.split_documents([doc])

    doc_id = save_document_metadata(file_path, filename, split_docs)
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
        init_db()
        return process_file_for_embedding_impl(file_path, filename)

    except Exception as exc:
        self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def delete_by_filename(self, filename: str) -> dict:
    try:
        init_db()

        db_result = delete_documents_from_db(filename)
        faiss_result = delete_documents_from_faiss(filename)
        file_result = delete_file_from_disk(filename)

        return {
            "status": "success",
            "filename": filename,
            **db_result,
            **faiss_result,
            **file_result,
        }
    except Exception as exc:
        self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def replace_document(self, file_path: str, filename: str) -> dict:
    try:
        init_db()

        db = SessionLocal()
        try:
            exists = db.query(DocumentMetadata.id).filter(DocumentMetadata.filename == filename).first() is not None
        finally:
            db.close()

        if not exists:
            raise ValueError(
                f"Cannot replace '{filename}' because it is not indexed. Use POST /api/v1/documents to add it first."
            )

        db_result = delete_documents_from_db(filename)
        faiss_result = delete_documents_from_faiss(filename)
        process_result = process_file_for_embedding_impl(file_path, filename)

        return {
            "status": "success",
            "filename": filename,
            "replace": True,
            **db_result,
            **faiss_result,
            **process_result,
        }
    except Exception as exc:
        self.retry(exc=exc)
