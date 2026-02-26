"""Simple logging configuration for FinAgentX.

Usage in any module:
    from src.logging_config import get_logger
    logger = get_logger(__name__)
    logger.error("something failed: %s", error)
"""

import logging
import sys

from config import settings

_configured = False


def setup_logging() -> None:
    """Initialise stdlib logging. Safe to call more than once."""
    global _configured
    if _configured:
        return
    _configured = True

    log_level = settings.log_level.upper()

    logging.basicConfig(
        level=getattr(logging, log_level, logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,
    )

    for name in ("uvicorn.access", "httpcore", "httpx", "openai", "faiss"):
        logging.getLogger(name).setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Return a stdlib logger. Configures logging on first call."""
    if not _configured:
        setup_logging()
    return logging.getLogger(name)
