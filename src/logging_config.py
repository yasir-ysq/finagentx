"""
Centralized logging configuration for FinAgentX.

Usage in any module:
    from src.logging_config import get_logger
    logger = get_logger(__name__)
    logger.info("something happened", filename="doc.pdf", chunks=5)

Environment behaviour (driven by FINAGENTX_ENV):
    developer  → coloured, human-readable console output (default)
    staging    → JSON lines to stdout (for log aggregators)
    production → JSON lines to stdout (for log aggregators)

Key env vars:
    FINAGENTX_ENV   – "developer" | "staging" | "production"  (default: "developer")
    LOG_LEVEL       – Python log-level name                    (default: "INFO")
"""
from __future__ import annotations

import logging
import os
import sys
from contextvars import ContextVar
from typing import Any

import structlog

# ---------------------------------------------------------------------------
# Context variables – set per-request or per-task, automatically included
# in every log line via the _bind_contextvars processor.
# ---------------------------------------------------------------------------
request_id_ctx: ContextVar[str | None] = ContextVar("request_id", default=None)
celery_task_id_ctx: ContextVar[str | None] = ContextVar("celery_task_id", default=None)

_configured = False


def _add_app_context(
    logger: Any, method_name: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    """Inject request / task IDs from contextvars into every log entry."""
    rid = request_id_ctx.get(None)
    if rid is not None:
        event_dict.setdefault("request_id", rid)

    tid = celery_task_id_ctx.get(None)
    if tid is not None:
        event_dict.setdefault("celery_task_id", tid)

    return event_dict


def setup_logging(
    env: str | None = None,
    log_level: str | None = None,
) -> None:
    """
    Initialise structlog + stdlib logging.  Safe to call more than once
    (subsequent calls are no-ops).

    Parameters
    ----------
    env : str, optional
        Override for FINAGENTX_ENV.
    log_level : str, optional
        Override for LOG_LEVEL.
    """
    global _configured
    if _configured:
        return
    _configured = True

    env = (env or os.getenv("FINAGENTX_ENV", "developer")).lower().strip()
    log_level = (log_level or os.getenv("LOG_LEVEL", "INFO")).upper().strip()

    is_dev = env in ("developer", "dev", "local")

    # ── shared processors (run in every environment) ──────────────────
    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        _add_app_context,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
    ]

    if is_dev:
        # Pretty, coloured output for local development
        renderer: structlog.types.Processor = structlog.dev.ConsoleRenderer(
            colors=sys.stderr.isatty(),
        )
    else:
        # Machine-readable JSON for staging / production
        shared_processors.append(structlog.processors.format_exc_info)
        renderer = structlog.processors.JSONRenderer()

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    # ── stdlib root handler (uvicorn, celery, SQLAlchemy, etc.) ───────
    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(getattr(logging, log_level, logging.INFO))

    # Quieten noisy third-party loggers
    for noisy in ("uvicorn.access", "httpcore", "httpx", "openai", "faiss"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    # Keep uvicorn.error at the app-level so startup messages show
    logging.getLogger("uvicorn.error").setLevel(
        getattr(logging, log_level, logging.INFO)
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """
    Return a structlog logger.  Call ``setup_logging()`` first (e.g. at app
    startup); if it hasn't been called yet, a sensible default is applied
    automatically so that ad-hoc scripts still produce output.
    """
    if not _configured:
        setup_logging()
    return structlog.get_logger(name)
