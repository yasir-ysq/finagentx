"""Embedding utilities - provides a single factory for the configured provider."""

from pathlib import Path

from langchain_core.embeddings import Embeddings

from config import settings
from logging_config import get_logger

logger = get_logger(__name__)

INDEX_PATH = Path(settings.faiss_index_dir)

SUPPORTED_EMBEDDING_PROVIDERS = ("openai", "huggingface")
SUPPORTED_LLM_PROVIDERS = ("openai", "huggingface", "ollama")

_EMBEDDING_DEFAULTS: dict[str, str] = {
    "openai": "text-embedding-3-small",
    "huggingface": "all-MiniLM-L6-v2",
}

_LLM_DEFAULTS: dict[str, str] = {
    "openai": "gpt-4",
    "huggingface": "TinyLlama/TinyLlama-1.1B-Chat-v1.0",
    "ollama": "llama3",
}


def get_embeddings() -> Embeddings:
    """Return an embedding instance based on EMBEDDING_PROVIDER / EMBEDDING_MODEL.

    Set these in your .env:
        EMBEDDING_PROVIDER=openai        # paid - requires OPENAI_API_KEY
        EMBEDDING_PROVIDER=huggingface   # free - runs locally

        EMBEDDING_MODEL=<model_name>     # optional override; sensible default per provider
    """
    provider = settings.embedding_provider.lower()
    if provider not in SUPPORTED_EMBEDDING_PROVIDERS:
        raise ValueError(
            f"Unknown EMBEDDING_PROVIDER='{provider}'. "
            f"Supported values: {SUPPORTED_EMBEDDING_PROVIDERS}."
        )

    model = settings.embedding_model or _EMBEDDING_DEFAULTS[provider]

    if provider == "openai":
        from langchain_openai import OpenAIEmbeddings

        logger.debug("Using OpenAI embeddings (model=%s)", model)
        return OpenAIEmbeddings(model=model)

    # provider == "huggingface"
    from langchain_huggingface import HuggingFaceEmbeddings

    logger.debug("Using HuggingFace embeddings (model=%s)", model)
    return HuggingFaceEmbeddings(model_name=model)


def get_llm():
    """Return an LLM instance based on LLM_PROVIDER / LLM_MODEL.

    Set these in your .env:
        LLM_PROVIDER=openai        # paid - requires OPENAI_API_KEY
        LLM_PROVIDER=huggingface   # free - runs locally or via HF Inference API
        LLM_PROVIDER=ollama        # free - runs locally via Ollama server

        LLM_MODEL=<model_name>     # optional override; sensible default per provider
        LLM_TEMPERATURE=0.0        # optional; controls randomness (0-1)
        OLLAMA_BASE_URL=http://host.docker.internal:11434  # only for ollama provider
    """
    provider = settings.llm_provider.lower()
    if provider not in SUPPORTED_LLM_PROVIDERS:
        raise ValueError(
            f"Unknown LLM_PROVIDER='{provider}'. Supported values: {SUPPORTED_LLM_PROVIDERS}."
        )

    model = settings.llm_model or _LLM_DEFAULTS[provider]
    temperature = settings.llm_temperature

    if provider == "openai":
        from langchain_openai import ChatOpenAI

        logger.debug("Using OpenAI LLM (model=%s, temperature=%s)", model, temperature)
        return ChatOpenAI(model_name=model, temperature=temperature)

    if provider == "huggingface":
        from langchain_huggingface import HuggingFacePipeline

        logger.debug(
            "Using HuggingFace LLM (model=%s, temperature=%s)", model, temperature
        )
        return HuggingFacePipeline.from_model_id(
            model_id=model,
            task="text-generation",
            pipeline_kwargs={"temperature": temperature, "max_new_tokens": 512},
        )

    # provider == "ollama"
    from langchain_ollama import ChatOllama

    logger.debug(
        "Using Ollama LLM (model=%s, temperature=%s, base_url=%s)",
        model,
        temperature,
        settings.ollama_base_url,
    )
    return ChatOllama(
        model=model,
        temperature=temperature,
        base_url=settings.ollama_base_url,
    )
