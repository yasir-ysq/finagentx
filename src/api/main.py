from fastapi import Depends, FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from api.auth import require_oauth2_token
from api.routes import documents, rag, tasks
from logging_config import get_logger

logger = get_logger(__name__)

app = FastAPI(
    title="FinAgentX API",
    description="API for FinAgentX financial agent",
    version="3.0.0",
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

# All /api/v1/* routes require a valid OAuth2 Bearer token
_auth_deps = [Depends(require_oauth2_token)]
app.include_router(
    documents.router,
    prefix="/api/v1/documents",
    tags=["documents"],
    dependencies=_auth_deps,
)
app.include_router(
    rag.router, prefix="/api/v1/rag", tags=["rag"], dependencies=_auth_deps
)
app.include_router(
    tasks.router, prefix="/api/v1", tags=["tasks"], dependencies=_auth_deps
)


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
