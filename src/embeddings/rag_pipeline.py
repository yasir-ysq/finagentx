from logging_config import get_logger

from . import get_llm
from .retriever import retrieve_with_source

logger = get_logger(__name__)


def run_rag(
    query: str, k: int = 5, return_sources: bool = False, score_threshold: float = 0.8
):
    """Run RAG query with threshold-based retrieval filtering."""
    # Retrieve documents with score threshold filtering
    retrieved_docs = retrieve_with_source(query, k=k, score_threshold=score_threshold)

    if not retrieved_docs:
        # No relevant documents found
        if return_sources:
            return (
                "I don't have relevant information in the documents to answer this question.",
                [],
            )
        return "I don't have relevant information in the documents to answer this question."

    # Build context from retrieved documents
    context_parts = []
    for doc in retrieved_docs:
        content = doc.get("db_content") or doc.get("vector_content", "")
        if content:
            context_parts.append(content)

    context = "\n\n".join(context_parts)

    # Build prompt
    prompt = f"""Based on the following context, answer the question. If the answer is not in the context, say "I don't have relevant information in the documents to answer this question."

Context:
{context}

Question: {query}

Answer:"""

    # Get LLM response
    llm = get_llm()
    logger.debug(
        "RAG prompt → LLM: %s", prompt[:500] + "..." if len(prompt) > 500 else prompt
    )
    result = llm.invoke(prompt).content
    logger.debug(
        "RAG LLM response: %s", result[:500] + "..." if len(result) > 500 else result
    )

    if return_sources:
        # Convert retrieved docs to LangChain document-like objects for compatibility
        from langchain_core.documents import Document

        source_documents = [
            Document(
                page_content=doc.get("db_content") or doc.get("vector_content", ""),
                metadata=doc.get("metadata", {}),
            )
            for doc in retrieved_docs
        ]
        return result, source_documents

    return result


if __name__ == "__main__":
    # query = "Is it single quote or double quotesfor SQL string literals?"
    query = (
        "SQL clauses SELECT, FROM, JOIN, WHERE are vertically or horizontally aligned?"
    )
    result = run_rag(query)
    print(result)
