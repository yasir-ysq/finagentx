import time
import uuid

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from src.logging_config import get_logger, request_id_ctx, setup_logging

setup_logging()
logger = get_logger(__name__)

from src.api.routes import documents, tasks

app = FastAPI(
    title="FinAgentX API",
    description="API for FinAgentX financial agent",
    version="0.1.0",
)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Attach a unique request-ID and log every request/response cycle."""

    async def dispatch(self, request: Request, call_next) -> Response:
        rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request_id_ctx.set(rid)

        start = time.perf_counter()
        logger.info(
            "request_started",
            method=request.method,
            path=request.url.path,
            query=str(request.url.query) or None,
            client=request.client.host if request.client else None,
        )

        try:
            response = await call_next(request)
        except Exception:
            logger.exception("request_failed", method=request.method, path=request.url.path)
            raise

        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            "request_finished",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            elapsed_ms=elapsed_ms,
        )
        response.headers["X-Request-ID"] = rid
        return response


app.add_middleware(RequestLoggingMiddleware)

app.include_router(documents.router, prefix="/api/v1/documents", tags=["documents"])
app.include_router(tasks.router, prefix="/api/v1", tags=["tasks"])

logger.info("app_started", title="FinAgentX API", version="0.1.0")


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
