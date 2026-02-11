"""
Worker that consumes file upload messages from Redis and processes them for RAG embeddings.

Run with: python -m src.workers.embedding_worker
"""
import json
import os
import sys
from pathlib import Path

import redis
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
import PyPDF2
import pandas as pd

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
EMBEDDING_QUEUE = "embedding:queue"
INDEX_PATH = Path(__file__).resolve().parent.parent / "embeddings" / "faiss_index"


def load_text_from_pdf(file_path: str) -> str:
    text = ""
    with open(file_path, "rb") as f:
        reader = PyPDF2.PdfReader(f)
        for page in reader.pages:
            text += page.extract_text() + "\n"
    return text


def load_text_from_csv(file_path: str) -> str:
    df = pd.read_csv(file_path)
    return df.to_string()


def load_text_from_excel(file_path: str) -> str:
    df = pd.read_excel(file_path)
    return df.to_string()


def extract_text(file_path: str) -> str:
    """Extract text from a file based on its extension."""
    path = Path(file_path)
    ext = path.suffix.lower()
    
    if ext == ".pdf":
        return load_text_from_pdf(file_path)
    elif ext == ".csv":
        return load_text_from_csv(file_path)
    elif ext in {".xlsx", ".xls"}:
        return load_text_from_excel(file_path)
    elif ext == ".txt":
        return path.read_text()
    else:
        raise ValueError(f"Unsupported file type: {ext}")


def process_file(file_path: str, filename: str) -> None:
    """Process a single file and add it to the FAISS index."""
    print(f"Processing file: {filename}")
    
    text = extract_text(file_path)
    if not text.strip():
        print(f"No text extracted from {filename}, skipping")
        return
    
    doc = Document(page_content=text, metadata={"source": file_path, "filename": filename})
    
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    split_docs = text_splitter.split_documents([doc])
    
    embeddings = OpenAIEmbeddings()
    
    if INDEX_PATH.exists():
        vector_store = FAISS.load_local(str(INDEX_PATH), embeddings, allow_dangerous_deserialization=True)
        vector_store.add_documents(split_docs)
    else:
        vector_store = FAISS.from_documents(split_docs, embeddings)
    
    INDEX_PATH.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(INDEX_PATH))
    print(f"Successfully processed {filename} - added {len(split_docs)} chunks to index")


def run_worker():
    """Main worker loop - listens for messages on Redis queue."""
    client = redis.from_url(REDIS_URL, decode_responses=True)
    print(f"Embedding worker started. Listening on queue: {EMBEDDING_QUEUE}")
    
    while True:
        try:
            result = client.blpop(EMBEDDING_QUEUE, timeout=0)
            if result:
                _, message = result
                data = json.loads(message)
                file_path = data["file_path"]
                filename = data["filename"]
                
                try:
                    process_file(file_path, filename)
                except Exception as e:
                    print(f"Error processing {filename}: {e}")
        except KeyboardInterrupt:
            print("\nWorker stopped")
            break
        except Exception as e:
            print(f"Worker error: {e}")


if __name__ == "__main__":
    run_worker()
