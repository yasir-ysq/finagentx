from fastapi import FastAPI
from src.api.routes import upload, tasks

app = FastAPI(
    title="FinAgentX API",
    description="API for FinAgentX financial agent",
    version="0.1.0",
)

app.include_router(upload.router, prefix="/api/v1", tags=["upload"])
app.include_router(tasks.router, prefix="/api/v1", tags=["tasks"])


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
