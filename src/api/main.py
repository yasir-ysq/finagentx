from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from logging_config import get_logger

logger = get_logger(__name__)

from api.routes import documents, rag, tasks

app = FastAPI(
    title="FinAgentX API",
    description="API for FinAgentX financial agent",
    version="0.1.0",
)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log errors during request handling."""

    async def dispatch(self, request: Request, call_next) -> Response:
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("request_failed: %s %s", request.method, request.url.path)
            raise
        return response


app.add_middleware(RequestLoggingMiddleware)

app.include_router(documents.router, prefix="/api/v1/documents", tags=["documents"])
app.include_router(rag.router, prefix="/api/v1/rag", tags=["rag"])
app.include_router(tasks.router, prefix="/api/v1", tags=["tasks"])


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
