from langchain.chains import RetrievalQA
from langchain.chat_models import ChatOpenAI
from retriever import get_retriever
from src.logging_config import get_logger

logger = get_logger(__name__)

def run_rag(query):
    logger.info("rag_query_started")
    retriever = get_retriever()
    llm = ChatOpenAI(model_name="gpt-4", temperature=0)
    qa = RetrievalQA.from_chain_type(llm=llm, retriever=retriever)
    answer = qa.run(query)
    logger.info("rag_query_completed")
    return answer

if __name__ == "__main__":
    query = "Summarize my bills for January 2026"
    result = run_rag(query)
    print(result)