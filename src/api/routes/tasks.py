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
    result = AsyncResult(task_id, app=celery_app)
    
    response = {
        "task_id": task_id,
        "status": result.status,
    }
    
    if result.ready():
        if result.successful():
            response["result"] = result.result
        else:
            response["error"] = str(result.result)
    
    return response
