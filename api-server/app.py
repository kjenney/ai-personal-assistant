"""FastAPI app with route definitions."""

from fastapi import FastAPI
from middleware.sse import router as sse_router
from routes.conversations import router as conversations_router
from routes.memories import router as memories_router
from routes.status import router as status_router
from routes.tools import router as tools_router

app = FastAPI(title="AI Personal Assistant API", version="0.1.0")

# Register routes under /api prefix
app.include_router(status_router, prefix="/api")
app.include_router(conversations_router, prefix="/api")
app.include_router(memories_router, prefix="/api")
app.include_router(tools_router, prefix="/api")
app.include_router(sse_router, prefix="/api")


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}
