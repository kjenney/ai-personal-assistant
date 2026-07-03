"""SSE (Server-Sent Events) middleware for real-time dashboard updates."""

import asyncio
import json
from typing import AsyncIterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from schemas import SSEEvent

router = APIRouter()

# In-memory event bus — in production, use Redis pub/sub
_events: dict[str, asyncio.Queue] = {}


async def publish_event(event: SSEEvent):
    """Publish an event to all connected SSE clients."""
    for queue in _events.values():
        await queue.put(event)


@router.get("/events")
async def sse_stream():
    """SSE endpoint for real-time updates."""
    queue: asyncio.Queue = asyncio.Queue()
    client_id = f"client-{id(queue)}"
    _events[client_id] = queue

    async def event_generator() -> AsyncIterator[str]:
        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=30)
                except asyncio.TimeoutError:
                    # Send keepalive to prevent connection timeout
                    yield ": keepalive\n\n"
                    continue

                # Format as SSE event
                yield f"data: {json.dumps(event.model_dump())}\n\n"
        finally:
            _events.pop(client_id, None)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
