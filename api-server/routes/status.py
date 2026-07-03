"""Status endpoint — GET /api/status."""

from datetime import datetime

from fastapi import APIRouter

from schemas import StatusResponse

router = APIRouter()


@router.get("/status", response_model=StatusResponse)
async def get_status():
    """Get the current status of the slack bot."""
    # TODO: Track bot status via the slack-bot service
    # For now, return a placeholder
    return StatusResponse(
        online=False,
        last_message_at=None,
        current_conversation_id=None,
    )
