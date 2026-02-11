from fastapi import FastAPI
from src.api.routes import upload

app = FastAPI(
    title="FinAgentX API",
    description="API for FinAgentX financial agent",
    version="0.1.0",
)

app.include_router(upload.router, prefix="/api/v1", tags=["upload"])


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
