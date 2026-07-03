"""Memory system — two-layer: short-term context + long-term memories."""

import logging
from dataclasses import dataclass

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from llm import LLMClient

logger = logging.getLogger(__name__)


@dataclass
class Memory:
    """A single memory entry."""
    conversation_id: int
    category: str  # preference | fact | task | context
    content: str
    metadata: dict = None  # JSONB metadata

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class MemoryManager:
    """Manages short-term and long-term memory retrieval and extraction."""

    def __init__(self):
        self.llm = LLMClient()

    async def get_short_term_context(
        self, session: AsyncSession, conversation_id: int
    ) -> list[tuple[str, str]]:
        """Get the last N messages from a conversation for short-term context.

        Returns a list of (role, content) tuples.
        """
        from models import Message

        result = await session.execute(
            select(Message.role, Message.content)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(settings.short_term_context_size)
        )

        # Messages come back in reverse order, reverse them
        messages = result.fetchall()
        return list(reversed([(row.role, row.content) for row in messages]))

    async def get_relevant_memories(
        self, session: AsyncSession, query: str
    ) -> list[Memory]:
        """Get relevant long-term memories using keyword search.

        Uses ILIKE (case-insensitive LIKE) on the content field.
        """
        from models import Memory as MemoryModel
        keywords = query.split()[:3]  # Limit to 3 keywords to avoid overly broad searches

        memories = []
        for keyword in keywords:
            result = await session.execute(
                select(MemoryModel).where(
                    text(f"content ILIKE :pattern")
                ).params(pattern=f"%{keyword}%")
            )
            memories.extend(result.scalars().all())

        # Deduplicate by id, keep the first occurrence
        seen = set()
        unique_memories = []
        for mem in memories:
            if mem.id not in seen:
                seen.add(mem.id)
                unique_memories.append(Memory(
                    conversation_id=mem.conversation_id,
                    category=mem.category,
                    content=mem.content,
                    metadata=mem.metadata or {},
                ))

        # Limit to configured retrieval limit
        return unique_memories[:settings.memory_retrieval_limit]

    async def extract_memories(
        self,
        session: AsyncSession,
        conversation_id: int,
        user_text: str,
        assistant_text: str,
    ) -> list[Memory]:
        """Extract memories from a conversation turn using the LLM.

        The LLM is prompted to identify new information worth remembering
        from the conversation.
        """
        from models import Memory as MemoryModel
        # Build the prompt — use string concatenation for the examples
        # (f-string can't handle bare curly braces in JSON examples)
        prompt = (
            "Analyze the following conversation and extract any new information worth remembering.\n\n"
            f"User: {user_text}\n\n"
            f"Assistant: {assistant_text}\n\n"
            "For each piece of information you extract, provide:\n"
            "1. category: one of \"preference\", \"fact\", \"task\", or \"context\"\n"
            "2. content: the information in a clear, concise statement\n"
            "3. metadata: any additional details (as JSON)\n\n"
            "Respond as a JSON array of objects with keys: category, content, metadata.\n"
            "If no new information is worth remembering, respond with an empty JSON array [].\n\n"
            "Examples:\n"
            '- "I prefer morning meetings" → {"category": "preference", "content": "User prefers morning meetings", "metadata": {}}\n'
            '- "My deadline is Friday" → {"category": "task", "content": "User has a deadline on Friday", "metadata": {"priority": "high"}}\n'
            '- "I work at Acme Corp" → {"category": "fact", "content": "User works at Acme Corp", "metadata": {}}\n'
            '- "Working on the new project" → {"category": "context", "content": "User is working on the new project", "metadata": {}}'
        )

        # Call the LLM to extract memories
        response = await self.llm.chat_stream(
            system="You are a memory extraction assistant. You analyze conversations to identify information worth remembering long-term.",
            messages=[{"role": "user", "content": prompt}],
        )

        # Collect the full response
        full_response = ""
        async for chunk in response:
            full_response += chunk

        # Parse JSON from the response
        try:
            # Find JSON array in the response
            json_start = full_response.find("[")
            json_end = full_response.rfind("]") + 1
            if json_start == -1 or json_end == 0:
                logger.warning("No JSON found in memory extraction response")
                return []

            json_str = full_response[json_start:json_end]
            memories_data = __import__("json").loads(json_str)

            if not isinstance(memories_data, list):
                return []

            memories = []
            for item in memories_data:
                if not isinstance(item, dict) or "category" not in item or "content" not in item:
                    continue
                if item["category"] not in ("preference", "fact", "task", "context"):
                    continue
                memories.append(MemoryModel(
                    conversation_id=conversation_id,
                    category=item["category"],
                    content=item["content"],
                    metadata=item.get("metadata", {}),
                ))

            return memories

        except Exception as e:
            logger.error("Failed to parse memory extraction response: %s", e, exc_info=True)
            return []
