from celery.result import AsyncResult
from fastapi import APIRouter, HTTPException

from logging_config import get_logger
from workers.celery_app import celery_app

logger = get_logger(__name__)

router = APIRouter()


@router.get("/tasks/{task_id}")
async def get_task_status(task_id: str):
    """
    Get the status of a Celery task.

    Returns task state and result if completed.
    """
    result = AsyncResult(task_id, app=celery_app)

    # Check if task exists in Redis backend
    # For Redis backend, check if the result key exists
    backend = celery_app.backend
    task_key = backend.get_key_for_task(task_id)
    task_exists = backend.client.exists(task_key)

    if not task_exists and result.status == "PENDING":
        raise HTTPException(
            status_code=404, detail=f"Task with ID '{task_id}' does not exist"
        )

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
