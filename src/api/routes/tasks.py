from fastapi import APIRouter, HTTPException
from celery.result import AsyncResult

from src.logging_config import get_logger
from src.workers.celery_app import celery_app

logger = get_logger(__name__)

router = APIRouter()


@router.get("/tasks/{task_id}")
async def get_task_status(task_id: str):
    """
    Get the status of a Celery task.
    
    Returns task state and result if completed.
    """
    log = logger.bind(task_id=task_id)
    result = AsyncResult(task_id, app=celery_app)
    
    response = {
        "task_id": task_id,
        "status": result.status,
    }
    
    if result.ready():
        if result.successful():
            response["result"] = result.result
            log.debug("task_status_success")
        else:
            response["error"] = str(result.result)
            log.warning("task_status_failed", error=str(result.result))
    else:
        log.debug("task_status_pending", status=result.status)
    
    return response
