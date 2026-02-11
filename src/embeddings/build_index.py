# Build Index for RAG / Vectorization
import os
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.embeddings.openai import OpenAIEmbeddings
from langchain.vectorstores import FAISS
from langchain.docstore.document import Document
from pathlib import Path
import PyPDF2
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
INDEX_PATH = Path(__file__).resolve().parent / "faiss_index"

def load_text_from_pdf(file_path):
    text = ""
    with open(file_path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            text += page.extract_text() + "\n"
    return text

def load_text_from_csv(file_path):
    df = pd.read_csv(file_path)
    return df.to_string()

def load_documents():
    docs = []
    for folder in ["bank", "paystubs", "bills", "other"]:
        path = DATA_DIR / folder
        for file in path.glob("*"):
            text = ""
            if file.suffix.lower() == ".pdf":
                text = load_text_from_pdf(file)
            elif file.suffix.lower() == ".csv":
                text = load_text_from_csv(file)
            else:
                try:
                    text = file.read_text()
                except:
                    continue
            if text.strip():
                docs.append(Document(page_content=text, metadata={"source": str(file)}))
    return docs

def build_faiss_index():
    documents = load_documents()
    print(f"Loaded {len(documents)} documents")
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    split_docs = text_splitter.split_documents(documents)

    embeddings = OpenAIEmbeddings()
    vector_store = FAISS.from_documents(split_docs, embeddings)
    
    INDEX_PATH.mkdir(exist_ok=True)
    vector_store.save_local(str(INDEX_PATH))
    print(f"Index saved at {INDEX_PATH}")

if __name__ == "__main__":
    build_faiss_index()