"""LLM client using litellm for OpenAI-compatible streaming API."""

import asyncio
import json
import re
from typing import AsyncIterator

import litellm

from config import settings


class LLMClient:
    """Wrapper around litellm for chat completions with streaming."""

    def __init__(self):
        self.api_key = settings.llm_api_key
        self.api_base = settings.llm_api_base
        self.model = settings.llm_model

    async def completion(
        self,
        model: str | None = None,
        messages: list[dict] | None = None,
        api_key: str | None = None,
        api_base: str | None = None,
        stream: bool = True,
        temperature: float = 0.7,
        tools: list[dict] | None = None,
        tool_choice: str | None = None,
    ):
        """Get a completion from the LLM.

        Returns the raw litellm response object.
        """
        kwargs: dict = {
            "model": model or self.model,
            "messages": messages or [],
            "api_key": api_key or self.api_key,
            "api_base": api_base or self.api_base,
            "stream": stream,
            "temperature": temperature,
        }

        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = tool_choice or "auto"

        response = await litellm.acompletion(**kwargs)
        return response

    async def chat_stream(
        self,
        system: str,
        messages: list[dict],
        tools: list[dict] | None = None,
        context_messages: list | None = None,
    ) -> AsyncIterator[str]:
        """Stream chat completions from the LLM.

        Args:
            system: System prompt.
            messages: User messages (will be prepended after system).
            tools: Optional tool/function definitions for the LLM.
            context_messages: Short-term context messages to inject before the user message.

        Yields:
            Text chunks from the LLM stream.
        """
        # Build the full message list
        all_messages = [{"role": "system", "content": system}]

        # Add short-term context if available
        if context_messages:
            # context_messages come from the DB as [role, content] tuples
            for role, content in context_messages:
                all_messages.append({"role": role, "content": content})

        # Add the user's current message
        all_messages.extend(messages)

        # Get the completion
        response = await self.completion(
            messages=all_messages,
            tools=tools,
        )

        # Handle the initial chunk
        first_chunk = await response.__anext__()
        delta = first_chunk["choices"][0].delta
        content = delta.content or ""
        finish_reason = first_chunk["choices"][0].get("finish_reason")

        # Yield the first chunk
        if content:
            yield content

        # Stream remaining chunks
        async for chunk in response:
            delta = chunk["choices"][0].delta
            if delta.content:
                yield delta.content

    async def extract_tool_invocations(self, content: str) -> list[dict]:
        """Extract tool invocations from LLM response content.

        The LLM returns tool calls as structured data. We parse them to
        record in the tool_invocations table.
        """
        invocations = []
        # Parse tool calls from the response — litellm returns them in a specific format
        # This is a simplified parser; the actual format depends on the response structure
        return invocations

    async def close(self):
        """Cleanup resources."""
        pass
