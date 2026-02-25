"""
Celery application configuration.

Run worker with: celery -A src.workers.celery_app worker --loglevel=info
"""
import os

from celery import Celery
from celery.signals import after_setup_logger, task_prerun, task_postrun, task_failure

from src.logging_config import celery_task_id_ctx, get_logger, setup_logging

setup_logging()
logger = get_logger(__name__)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "finagentx",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["src.workers.tasks"],
)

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
)


@after_setup_logger.connect
def on_after_setup_logger(**kwargs):
    """Prevent Celery from overriding our structlog configuration."""
    setup_logging()


@task_prerun.connect
def on_task_prerun(task_id, task, args, kwargs, **rest):
    celery_task_id_ctx.set(task_id)
    logger.info("task_started", task_name=task.name, task_id=task_id)


@task_postrun.connect
def on_task_postrun(task_id, task, retval, state, **rest):
    logger.info("task_finished", task_name=task.name, task_id=task_id, state=state)
    celery_task_id_ctx.set(None)


@task_failure.connect
def on_task_failure(task_id, exception, traceback, sender, **rest):
    logger.error(
        "task_failed",
        task_name=sender.name,
        task_id=task_id,
        error=str(exception),
    )
