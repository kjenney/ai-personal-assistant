"""Memories CRUD endpoints — GET/POST/PUT/DELETE /api/memories."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import AsyncSessionLocal
from models import Memory
from schemas import MemoryCreate, MemoryOut, MemoryUpdate

from fastapi import APIRouter

router = APIRouter()


@router.get("/memories", response_model=list[MemoryOut])
async def list_memories():
    """List all memories, sorted by most recent."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Memory)
            .order_by(Memory.created_at.desc())
        )
        memories = result.scalars().all()
        return memories


@router.post("/memories", response_model=MemoryOut)
async def create_memory(body: MemoryCreate):
    """Create a new memory."""
    async with AsyncSessionLocal() as session:
        memory = Memory(
            conversation_id=body.conversation_id,
            category=body.category,
            content=body.content,
            metadata=body.metadata or {},
        )
        session.add(memory)
        await session.commit()
        await session.refresh(memory)
        return memory


@router.put("/memories/{memory_id}", response_model=MemoryOut)
async def update_memory(memory_id: int, body: MemoryUpdate):
    """Update a memory."""
    async with AsyncSessionLocal() as session:
        memory = await session.get(Memory, memory_id)
        if not memory:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Memory not found")

        update_data = body.model_dump(exclude_unset=True)
        if "metadata" in update_data and update_data["metadata"] is not None:
            memory.metadata = update_data["metadata"]
        else:
            update_data.pop("metadata", None)

        for key, value in update_data.items():
            setattr(memory, key, value)

        memory.updated_at = datetime.utcnow()
        await session.commit()
        await session.refresh(memory)
        return memory


@router.delete("/memories/{memory_id}")
async def delete_memory(memory_id: int):
    """Delete a memory."""
    async with AsyncSessionLocal() as session:
        memory = await session.get(Memory, memory_id)
        if not memory:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Memory not found")

        await session.delete(memory)
        await session.commit()
        return {"message": "Memory deleted"}
