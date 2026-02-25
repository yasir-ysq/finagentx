try:
    from langchain_community.vectorstores import FAISS
except ModuleNotFoundError:  # pragma: no cover
    from langchain.vectorstores import FAISS

try:
    from langchain_openai import OpenAIEmbeddings
except ModuleNotFoundError:  # pragma: no cover
    from langchain.embeddings.openai import OpenAIEmbeddings
from pathlib import Path
from typing import List, Dict, Any, Optional

from src.db.database import SessionLocal
from src.db.models import DocumentChunk, DocumentMetadata
from src.logging_config import get_logger

logger = get_logger(__name__)

INDEX_PATH = Path(__file__).resolve().parent / "faiss_index"

def get_retriever(k=5):
    logger.debug("loading_faiss_retriever", k=k)
    embeddings = OpenAIEmbeddings()
    vector_store = FAISS.load_local(str(INDEX_PATH), embeddings, allow_dangerous_deserialization=True)
    return vector_store.as_retriever(search_kwargs={"k": k})


def retrieve_with_source(query: str, k: int = 5) -> List[Dict[str, Any]]:
    """
    Retrieve documents from FAISS and fetch corresponding PostgreSQL records.
    
    Returns a list of dicts with:
        - vector_content: The text stored in FAISS
        - db_content: The plain text from PostgreSQL DocumentChunk
        - metadata: Combined metadata (filename, source, document_id, chunk_index)
        - score: Similarity score from FAISS
    """
    log = logger.bind(k=k)
    log.debug("retrieve_with_source_started")
    embeddings = OpenAIEmbeddings()
    vector_store = FAISS.load_local(str(INDEX_PATH), embeddings, allow_dangerous_deserialization=True)
    
    # Use similarity_search_with_score to get scores
    results = vector_store.similarity_search_with_score(query, k=k)
    log.debug("faiss_search_completed", raw_results=len(results))
    
    db = SessionLocal()
    try:
        output = []
        for doc, score in results:
            document_id = doc.metadata.get("document_id")
            chunk_index = doc.metadata.get("chunk_index")
            
            db_content = None
            db_metadata = None
            
            if document_id is not None and chunk_index is not None:
                # Fetch the corresponding chunk from PostgreSQL
                chunk = db.query(DocumentChunk).filter(
                    DocumentChunk.document_id == document_id,
                    DocumentChunk.chunk_index == chunk_index
                ).first()
                
                if chunk:
                    db_content = chunk.content
                    # Also fetch document metadata
                    doc_meta = db.query(DocumentMetadata).filter(
                        DocumentMetadata.id == document_id
                    ).first()
                    if doc_meta:
                        db_metadata = {
                            "filename": doc_meta.filename,
                            "file_path": doc_meta.file_path,
                            "file_type": doc_meta.file_type,
                        }
            
            output.append({
                "vector_content": doc.page_content,
                "db_content": db_content,
                "metadata": {**doc.metadata, **(db_metadata or {})},
                "score": float(score),
            })
        
        log.info("retrieve_with_source_completed", result_count=len(output))
        return output
    finally:
        db.close()

if __name__ == "__main__":
    retriever = get_retriever()
    results = retriever.get_relevant_documents("Show me my last month's expenses")
    for doc in results:
        print(doc.metadata["source"])