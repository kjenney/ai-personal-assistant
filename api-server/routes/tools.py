"""Tool invocations endpoint — GET /api/tool-invocations."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import AsyncSessionLocal
from models import ToolInvocation
from schemas import ToolInvocationOut

from fastapi import APIRouter

router = APIRouter()


@router.get("/tool-invocations", response_model=list[ToolInvocationOut])
async def list_tool_invocations():
    """List all tool invocations, sorted by most recent."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(ToolInvocation)
            .order_by(ToolInvocation.created_at.desc())
        )
        invocations = result.scalars().all()
        return invocations
