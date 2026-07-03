"""Pydantic schemas for API requests/responses."""

from datetime import datetime

from pydantic import BaseModel


# --- Status ---

class StatusResponse(BaseModel):
    online: bool
    last_message_at: datetime | None = None
    current_conversation_id: int | None = None


# --- Conversations ---

class ConversationOut(BaseModel):
    id: int
    title: str | None = None
    last_message_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True


class ConversationDetail(BaseModel):
    id: int
    title: str | None = None
    messages: list["MessageOut"] = []

    class Config:
        from_attributes = True


class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


# --- Memories ---

class MemoryOut(BaseModel):
    id: int
    conversation_id: int
    category: str
    content: str
    metadata: dict = {}
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MemoryCreate(BaseModel):
    conversation_id: int
    category: str
    content: str
    metadata: dict = {}


class MemoryUpdate(BaseModel):
    category: str | None = None
    content: str | None = None
    metadata: dict | None = None


# --- Tool Invocations ---

class ToolInvocationOut(BaseModel):
    id: int
    conversation_id: int
    tool_name: str
    input: dict = {}
    output: dict = {}
    created_at: datetime

    class Config:
        from_attributes = True


# --- SSE ---

class SSEEvent(BaseModel):
    type: str  # "message", "memory", "tool_invocation"
    conversation_id: int
    data: dict = {}
