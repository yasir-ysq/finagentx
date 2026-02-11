"""
Celery tasks for file processing and embedding generation.
"""
from pathlib import Path

from celery import shared_task
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
import PyPDF2
import pandas as pd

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


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_file_for_embedding(self, file_path: str, filename: str) -> dict:
    """
    Process a file and add it to the FAISS index.
    
    Args:
        file_path: Path to the uploaded file
        filename: Original filename
        
    Returns:
        dict with processing results
    """
    try:
        text = extract_text(file_path)
        if not text.strip():
            return {"status": "skipped", "filename": filename, "reason": "No text extracted"}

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

        return {
            "status": "success",
            "filename": filename,
            "chunks_added": len(split_docs),
        }

    except Exception as exc:
        self.retry(exc=exc)
