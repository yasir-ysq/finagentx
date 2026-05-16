from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter()


class RAGQueryRequest(BaseModel):
    query: str = Field(
        ..., min_length=1, description="The question to ask against your documents"
    )
    k: int = Field(5, ge=1, le=20, description="Number of documents to retrieve")
    score_threshold: float = Field(
        0.8,
        ge=0.0,
        le=2.0,
        description="Maximum L2 distance threshold. Lower = more strict filtering",
    )
    rag_prompt_type: Literal["strict", "hybrid", "llm_only"] | None = Field(
        None,
        description="Override the prompt mode for this request. Defaults to the server setting.",
    )


class RAGQueryResponse(BaseModel):
    query: str
    answer: str
    sources: list[dict]


@router.post("/query", response_model=RAGQueryResponse)
async def rag_query(request: RAGQueryRequest):
    """Run a query through the RAG pipeline: embed → retrieve → LLM answer."""
    logger.info(
        "RAG query received: %s (k=%d, score_threshold=%s)",
        request.query,
        request.k,
        request.score_threshold,
    )
    try:
        from embeddings.rag_pipeline import run_rag
        from embeddings.retriever import enrich_documents_with_db

        answer, source_documents = run_rag(
            request.query,
            k=request.k,
            return_sources=True,
            score_threshold=request.score_threshold,
            rag_prompt_type=request.rag_prompt_type,
        )
        sources = enrich_documents_with_db(source_documents)

        return RAGQueryResponse(
            query=request.query,
            answer=answer,
            sources=sources,
        )
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=(
                "No documents have been indexed yet. "
                "Please upload and process at least one document before querying."
            ),
        ) from exc
    except Exception as exc:
        logger.exception("RAG query failed for: %s", request.query)
        raise HTTPException(status_code=500, detail="RAG query failed") from exc
