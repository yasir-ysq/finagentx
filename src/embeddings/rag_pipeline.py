from langchain_classic.chains import RetrievalQA

from logging_config import get_logger

from . import get_llm
from .retriever import get_retriever

logger = get_logger(__name__)


def run_rag(query: str, k: int = 5, return_sources: bool = False):
    retriever = get_retriever(k=k)
    llm = get_llm()
    qa = RetrievalQA.from_chain_type(
        llm=llm,
        retriever=retriever,
        return_source_documents=return_sources,
    )
    logger.debug("RAG prompt → LLM: %s", query)
    result = qa.invoke({"query": query})
    logger.debug("RAG LLM response: %s", result["result"])

    if return_sources:
        return result["result"], result.get("source_documents", [])
    return result["result"]


if __name__ == "__main__":
    # query = "Is it single quote or double quotesfor SQL string literals?"
    query = (
        "SQL clauses SELECT, FROM, JOIN, WHERE are vertically or horizontally aligned?"
    )
    result = run_rag(query)
    print(result)
