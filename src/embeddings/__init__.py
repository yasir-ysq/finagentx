"""Embedding utilities – provides a single factory for the configured provider."""

from pathlib import Path
from typing import Literal

from langchain_core.embeddings import Embeddings

from config import settings
from src.logging_config import get_logger

logger = get_logger(__name__)

INDEX_PATH = Path(__file__).resolve().parent / "faiss_index"

SUPPORTED_PROVIDERS = ("openai", "huggingface")

_PROVIDER_DEFAULTS: dict[str, str] = {
    "openai": "text-embedding-3-small",
    "huggingface": "all-MiniLM-L6-v2",
}


def get_embeddings() -> Embeddings:
    """Return an embedding instance based on EMBEDDING_PROVIDER / EMBEDDING_MODEL.

    Set these in your .env:
        EMBEDDING_PROVIDER=openai        # paid – requires OPENAI_API_KEY
        EMBEDDING_PROVIDER=huggingface   # free – runs locally

        EMBEDDING_MODEL=<model_name>     # optional override; sensible default per provider
    """
    provider = settings.embedding_provider.lower()
    if provider not in SUPPORTED_PROVIDERS:
        raise ValueError(
            f"Unknown EMBEDDING_PROVIDER='{provider}'. "
            f"Supported values: {SUPPORTED_PROVIDERS}."
        )

    model = settings.embedding_model or _PROVIDER_DEFAULTS[provider]

    if provider == "openai":
        from langchain_openai import OpenAIEmbeddings

        logger.debug("Using OpenAI embeddings (model=%s)", model)
        return OpenAIEmbeddings(model=model)

    # provider == "huggingface"
    from langchain_huggingface import HuggingFaceEmbeddings

    logger.debug("Using HuggingFace embeddings (model=%s)", model)
    return HuggingFaceEmbeddings(model_name=model)
