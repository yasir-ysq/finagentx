try:
    from langchain_community.vectorstores import FAISS
except ModuleNotFoundError:  # pragma: no cover
    from langchain.vectorstores import FAISS

from typing import Any

from db.database import SessionLocal
from db.models import DocumentChunk, DocumentMetadata
from logging_config import get_logger

from . import INDEX_PATH, get_embeddings

logger = get_logger(__name__)


def _ensure_index_exists() -> None:
    """Raise FileNotFoundError when the FAISS index is missing or empty."""
    if not INDEX_PATH.exists() or not any(INDEX_PATH.iterdir()):
        raise FileNotFoundError(
            f"FAISS index not found at {INDEX_PATH}. "
            "Please upload and process at least one document before searching."
        )


def get_retriever(k=5):
    _ensure_index_exists()
    embeddings = get_embeddings()
    vector_store = FAISS.load_local(
        str(INDEX_PATH), embeddings, allow_dangerous_deserialization=True
    )
    return vector_store.as_retriever(search_kwargs={"k": k})


def _l2_distance_to_cosine_similarity(l2_distance: float) -> float:
    """Convert L2 distance between normalized vectors to cosine similarity (0-1)."""
    return max(0.0, 1.0 - (l2_distance**2) / 2.0)


def retrieve_with_source(
    query: str, k: int = 5, score_threshold: float = 0.5
) -> list[dict[str, Any]]:
    """
    Retrieve documents from FAISS and fetch corresponding PostgreSQL records.

    Returns a list of dicts with:
        - vector_content: The text stored in FAISS
        - db_content: The plain text from PostgreSQL DocumentChunk
        - metadata: Combined metadata (filename, source, document_id, chunk_index)
        - score: Cosine similarity score (0-1)

    Args:
        query: Search query string
        k: Maximum number of results to return
        score_threshold: Minimum cosine similarity (0-1). Results below this are filtered out.
    """
    _ensure_index_exists()
    embeddings = get_embeddings()
    vector_store = FAISS.load_local(
        str(INDEX_PATH), embeddings, allow_dangerous_deserialization=True
    )

    # FAISS returns L2 distance (lower = more similar). Convert to cosine similarity.
    results = vector_store.similarity_search_with_score(query, k=k)

    db = SessionLocal()
    try:
        output = []
        for doc, l2_distance in results:
            similarity = _l2_distance_to_cosine_similarity(l2_distance)
            if similarity < score_threshold:
                continue
            document_id = doc.metadata.get("document_id")
            chunk_index = doc.metadata.get("chunk_index")

            db_content = None
            db_metadata = None

            if document_id is not None and chunk_index is not None:
                # Fetch the corresponding chunk from PostgreSQL
                chunk = (
                    db.query(DocumentChunk)
                    .filter(
                        DocumentChunk.document_id == document_id,
                        DocumentChunk.chunk_index == chunk_index,
                    )
                    .first()
                )

                if chunk:
                    db_content = chunk.content
                    # Also fetch document metadata
                    doc_meta = (
                        db.query(DocumentMetadata)
                        .filter(DocumentMetadata.id == document_id)
                        .first()
                    )
                    if doc_meta:
                        db_metadata = {
                            "filename": doc_meta.filename,
                            "file_path": doc_meta.file_path,
                            "file_type": doc_meta.file_type,
                        }

            output.append(
                {
                    "vector_content": doc.page_content,
                    "db_content": db_content,
                    "metadata": {**doc.metadata, **(db_metadata or {})},
                    "score": float(similarity),
                }
            )

        return output
    finally:
        db.close()


def enrich_documents_with_db(docs: list[Any]) -> list[dict[str, Any]]:
    db = SessionLocal()
    try:
        output: list[dict[str, Any]] = []
        for doc in docs:
            document_id = getattr(doc, "metadata", {}).get("document_id")
            chunk_index = getattr(doc, "metadata", {}).get("chunk_index")

            db_content = None
            db_metadata = None

            if document_id is not None and chunk_index is not None:
                chunk = (
                    db.query(DocumentChunk)
                    .filter(
                        DocumentChunk.document_id == document_id,
                        DocumentChunk.chunk_index == chunk_index,
                    )
                    .first()
                )

                if chunk:
                    db_content = chunk.content
                    doc_meta = (
                        db.query(DocumentMetadata)
                        .filter(DocumentMetadata.id == document_id)
                        .first()
                    )
                    if doc_meta:
                        db_metadata = {
                            "filename": doc_meta.filename,
                            "file_path": doc_meta.file_path,
                            "file_type": doc_meta.file_type,
                        }

            output.append(
                {
                    "vector_content": getattr(doc, "page_content", None),
                    "db_content": db_content,
                    "metadata": {**getattr(doc, "metadata", {}), **(db_metadata or {})},
                }
            )

        return output
    finally:
        db.close()


if __name__ == "__main__":
    retriever = get_retriever()
    results = retriever.get_relevant_documents("Show me my last month's expenses")
    for doc in results:
        print(doc.metadata["source"])
