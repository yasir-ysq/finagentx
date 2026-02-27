from langchain_classic.chains import RetrievalQA
from .retriever import get_retriever
from . import get_llm
from logging_config import get_logger

logger = get_logger(__name__)

def run_rag(query):
    retriever = get_retriever()
    llm = get_llm()
    qa = RetrievalQA.from_chain_type(llm=llm, retriever=retriever)
    logger.debug("RAG prompt → LLM: %s", query)
    answer = qa.invoke({"query": query})
    logger.debug("RAG LLM response: %s", answer["result"])
    return answer["result"]

if __name__ == "__main__":
    # query = "Is it single quote or double quotesfor SQL string literals?"
    query = "SQL clauses SELECT, FROM, JOIN, WHERE are vertically or horizontally aligned?"
    result = run_rag(query)
    print(result)