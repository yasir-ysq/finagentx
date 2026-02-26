"""
Celery application configuration.

Run worker with: celery -A src.workers.celery_app worker --loglevel=info
"""
import sys

from celery import Celery
from celery.signals import after_setup_logger, task_failure

from config import settings
from src.logging_config import get_logger, setup_logging

logger = get_logger(__name__)

celery_app = Celery(
    "finagentx",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["src.workers.tasks"],
)

_worker_pool = "threads" if sys.platform == "darwin" else "prefork"

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    worker_hijack_root_logger=False,
    worker_pool=_worker_pool,
)


@after_setup_logger.connect
def on_after_setup_logger(**kwargs):
    """Prevent Celery from overriding our logging configuration."""
    setup_logging()


@task_failure.connect
def on_task_failure(task_id, exception, traceback, sender, **rest):
    logger.error(
        "task_failed: %s task_id=%s error=%s",
        sender.name,
        task_id,
        exception,
        exc_info=(type(exception), exception, traceback),
    )
