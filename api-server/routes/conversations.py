"""Conversations endpoints — GET /api/conversations, /api/conversations/:id, /api/conversations/:id/memories."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import AsyncSessionLocal
from models import Conversation, Message, Memory
from schemas import ConversationDetail, ConversationOut, MemoryOut, MessageOut

from fastapi import APIRouter

router = APIRouter()


@router.get("/conversations", response_model=list[ConversationOut])
async def list_conversations():
    """List all conversations, sorted by most recent."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Conversation)
            .order_by(Conversation.last_message_at.desc())
        )
        conversations = result.scalars().all()
        return conversations


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(conversation_id: int):
    """Get a conversation with its messages."""
    async with AsyncSessionLocal() as session:
        conv = await session.get(Conversation, conversation_id)
        if not conv:
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Conversation not found")

        result = await session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
        )
        messages = result.scalars().all()

        return ConversationDetail(
            id=conv.id,
            title=conv.title,
            messages=messages,
        )


@router.get("/conversations/{conversation_id}/memories", response_model=list[MemoryOut])
async def get_conversation_memories(conversation_id: int):
    """Get memories for a specific conversation."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Memory)
            .where(Memory.conversation_id == conversation_id)
            .order_by(Memory.created_at)
        )
        memories = result.scalars().all()
        return memories
