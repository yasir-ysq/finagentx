from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter()


class RAGQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, description="The question to ask against your documents")
    k: int = Field(5, ge=1, le=20, description="Number of documents to retrieve")


class RAGQueryResponse(BaseModel):
    query: str
    answer: str
    sources: list[dict]


@router.post("/query", response_model=RAGQueryResponse)
async def rag_query(request: RAGQueryRequest):
    """Run a query through the RAG pipeline: embed → retrieve → LLM answer."""
    try:
        from embeddings.rag_pipeline import run_rag
        from embeddings.retriever import retrieve_with_source

        sources = retrieve_with_source(request.query, k=request.k)
        answer = run_rag(request.query)

        return RAGQueryResponse(
            query=request.query,
            answer=answer,
            sources=sources,
        )
    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="FAISS index not found. Run the index build step first.",
        )
    except Exception:
        logger.exception("RAG query failed for: %s", request.query)
        raise HTTPException(status_code=500, detail="RAG query failed")
