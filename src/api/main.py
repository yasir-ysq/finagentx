from fastapi import FastAPI
from src.api.routes import documents, tasks

app = FastAPI(
    title="FinAgentX API",
    description="API for FinAgentX financial agent",
    version="0.1.0",
)

app.include_router(documents.router, prefix="/api/v1/documents", tags=["documents"])
app.include_router(tasks.router, prefix="/api/v1", tags=["tasks"])


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
