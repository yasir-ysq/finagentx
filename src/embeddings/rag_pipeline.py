from langchain_classic.chains import RetrievalQA
from .retriever import get_retriever
from . import get_llm
from logging_config import get_logger

logger = get_logger(__name__)

def run_rag(query):
    retriever = get_retriever()
    llm = get_llm()
    qa = RetrievalQA.from_chain_type(llm=llm, retriever=retriever)
    answer = qa.run(query)
    return answer

if __name__ == "__main__":
    query = "Summarize my bills for January 2026"
    result = run_rag(query)
    print(result)