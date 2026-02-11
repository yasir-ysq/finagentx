from langchain.vectorstores import FAISS
from langchain.embeddings.openai import OpenAIEmbeddings
from pathlib import Path

INDEX_PATH = Path(__file__).resolve().parent / "faiss_index"

def get_retriever(k=5):
    embeddings = OpenAIEmbeddings()
    vector_store = FAISS.load_local(str(INDEX_PATH), embeddings)
    return vector_store.as_retriever(search_kwargs={"k": k})

if __name__ == "__main__":
    retriever = get_retriever()
    results = retriever.get_relevant_documents("Show me my last month's expenses")
    for doc in results:
        print(doc.metadata["source"])