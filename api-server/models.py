"""SQLAlchemy ORM models — shared with slack-bot."""

from datetime import datetime
from typing import Any

from sqlalchemy import Column, DateTime, JSON, Text, ForeignKey, BigInteger, String, func
from sqlalchemy.dialects.postgresql import TIMESTAMPTZ
from sqlalchemy.orm import declarative_base

BaseModel = declarative_base()


class User(BaseModel):
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    slack_id = Column(String(255), unique=True, nullable=False)
    name = Column(String(255))
    email = Column(String(255))
    created_at = Column(TIMESTAMPTZ, nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMPTZ, nullable=False, server_default=func.now())


class Conversation(BaseModel):
    __tablename__ = "conversations"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    title = Column(String(500))
    last_message_at = Column(TIMESTAMPTZ, nullable=False, server_default=func.now())
    created_at = Column(TIMESTAMPTZ, nullable=False, server_default=func.now())


class Message(BaseModel):
    __tablename__ = "messages"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    conversation_id = Column(BigInteger, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(TIMESTAMPTZ, nullable=False, server_default=func.now())


class Memory(BaseModel):
    __tablename__ = "memories"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    conversation_id = Column(BigInteger, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    category = Column(String(100), nullable=False)
    content = Column(Text, nullable=False)
    metadata = Column(JSON, server_default="{}")
    created_at = Column(TIMESTAMPTZ, nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMPTZ, nullable=False, server_default=func.now())


class ToolInvocation(BaseModel):
    __tablename__ = "tool_invocations"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    conversation_id = Column(BigInteger, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    tool_name = Column(String(100), nullable=False)
    input = Column(JSON, server_default="{}")
    output = Column(JSON, server_default="{}")
    created_at = Column(TIMESTAMPTZ, nullable=False, server_default=func.now())
