# Build Index for RAG / Vectorization
from pathlib import Path

import pandas as pd
import PyPDF2
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from embeddings import INDEX_PATH, get_embeddings
from logging_config import get_logger
from storage import get_storage

logger = get_logger(__name__)


def load_text_from_pdf(file_or_path):
    """Accept a file path (str/Path) or a file-like object."""
    text = ""
    if isinstance(file_or_path, str | Path):
        with open(file_or_path, "rb") as fh:
            reader = PyPDF2.PdfReader(fh)
            for page in reader.pages:
                text += page.extract_text() + "\n"
    else:
        reader = PyPDF2.PdfReader(file_or_path)
        for page in reader.pages:
            text += page.extract_text() + "\n"
    return text


def load_text_from_csv(file_or_path):
    """Accept a file path (str/Path) or a file-like object."""
    df = pd.read_csv(file_or_path)
    return df.to_string()


def load_documents():
    """Load all documents from configured storage backend."""
    storage = get_storage()
    docs = []
    for filename in storage.list_files():
        try:
            data = storage.read(filename)
        except Exception:
            logger.warning("skipping unreadable file: %s", filename)
            continue

        text = ""
        lower = filename.lower()
        if lower.endswith(".pdf"):
            import io

            text = load_text_from_pdf(io.BytesIO(data))
        elif lower.endswith(".csv"):
            import io

            text = load_text_from_csv(io.BytesIO(data))
        else:
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                logger.warning("skipping non-text file: %s", filename)
                continue

        if text.strip():
            source = storage.get_path(filename)
            docs.append(Document(page_content=text, metadata={"source": source}))
    return docs


def build_faiss_index():
    documents = load_documents()
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
    split_docs = text_splitter.split_documents(documents)

    embeddings = get_embeddings()
    vector_store = FAISS.from_documents(split_docs, embeddings)

    INDEX_PATH.mkdir(parents=True, exist_ok=True)
    vector_store.save_local(str(INDEX_PATH))


if __name__ == "__main__":
    build_faiss_index()
