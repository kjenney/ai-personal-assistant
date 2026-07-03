"""Slack bot entry point — Bolt app with message handler."""

import asyncio
import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime

from bolt.app import App
from config import settings
from database import AsyncSessionLocal, init_db
from llm import LLMClient
from memory import MemoryManager
from models import BaseModel
from tools import ToolRegistry

logger = logging.getLogger(__name__)

# --- Context: shared services ---

llm_client: LLMClient
memory_manager: MemoryManager
tool_registry: ToolRegistry
app: App


@asynccontextmanager
async def lifespan(_app: App):
    global llm_client, memory_manager, tool_registry

    # Startup
    await init_db()
    llm_client = LLMClient()
    memory_manager = MemoryManager()
    tool_registry = ToolRegistry()
    logger.info("Slack bot started")
    yield
    # Shutdown
    await llm_client.close()
    logger.info("Slack bot shutdown")


app = App(lifespan=lifespan)


# --- Message handler ---


@app.event("message")
async def handle_message(body: dict, context, say):
    """Handle incoming Slack messages (DMs and mentions)."""
    # Only respond to direct messages and @-mentions
    if "channel_type" in body and body["channel_type"] != "im":
        return

    channel = body["channel"]
    user = body["user"]
    text = body.get("text", "").strip()

    if not text:
        return

    logger.info("Received message from %s in %s: %s", user, channel, text[:100])

    # Get or create conversation
    async with AsyncSessionLocal() as session:
        conversation = await _get_or_create_conversation(session, user, channel)

        # Build context: short-term + long-term memory
        context_messages = await memory_manager.get_short_term_context(session, conversation.id)
        memories = await memory_manager.get_relevant_memories(session, text)

        # Build tool definitions for the LLM
        tool_defs = tool_registry.get_definitions()

        # Process the conversation (handles tool calls)
        response_task = asyncio.create_task(
            _process_conversation(
                session, conversation.id, text, user,
                context_messages, memories, tool_defs,
            )
        )

        # Extract memories from the exchange (runs in background)
        asyncio.create_task(
            _extract_memories(session, conversation.id, text, response_task)
        )

        # Record tool invocations from response (runs in background)
        asyncio.create_task(
            _record_tool_invocations(session, conversation.id, response_task)
        )


async def _get_or_create_conversation(session, user: str, channel: str):
    """Get existing or create new conversation for a user-channel pair."""
    from sqlalchemy import select
    from models import Conversation, User

    user_obj = await session.execute(select(User).where(User.slack_id == user))
    user_obj = user_obj.scalar_one_or_none()
    if not user_obj:
        user_obj = User(slack_id=user, email=user)
        session.add(user_obj)
        await session.commit()

    conv = await session.execute(
        select(Conversation)
        .where(Conversation.user_id == user_obj.id)
        .order_by(Conversation.created_at.desc())
        .limit(1)
    )
    conv = conv.scalar_one_or_none()
    if not conv:
        conv = Conversation(user_id=user_obj.id, title=f"Chat with {user}")
        session.add(conv)
        await session.commit()

    return conv


async def _process_conversation(
    session,
    conversation_id: int,
    text: str,
    user: str,
    context_messages: list,
    memories: list,
    tool_defs: list,
):
    """Process a conversation turn, handling tool calls if needed.

    Returns the final assistant response text.
    """
    # Build the system prompt
    system_prompt = _build_system_prompt(memories, tool_defs)

    # Build the full message list
    all_messages = [{"role": "system", "content": system_prompt}]

    # Add short-term context
    for role, content in context_messages:
        all_messages.append({"role": role, "content": content})

    # Record user message
    user_msg = Message(conversation_id=conversation_id, role="user", content=text)
    await _save_message(session, conversation_id, user_msg)

    # Add user's current message
    all_messages.append({"role": "user", "content": text})

    # Process with possible tool call loops
    assistant_content = await _run_chat_with_tools(
        session, conversation_id, all_messages, tool_defs
    )

    # Record assistant message
    assistant_msg = Message(conversation_id=conversation_id, role="assistant", content=assistant_content)
    await _save_message(session, conversation_id, assistant_msg)

    return assistant_content


def _build_system_prompt(memories: list, tool_defs: list) -> str:
    """Build the system prompt with memories and tool definitions."""
    prompt = "You are a helpful personal assistant. You communicate over Slack DMs.\n\n"

    if memories:
        prompt += "Known information about the user:\n"
        for m in memories:
            prompt += f"- [{m.category}] {m.content}\n"
        prompt += "\n"

    if tool_defs:
        prompt += "Available tools:\n"
        for tool in tool_defs:
            prompt += f"- {tool['function']['name']}: {tool['function']['description']}\n"
        prompt += "\n"

    prompt += "Be concise, friendly, and helpful. Use markdown formatting in your responses."
    return prompt


async def _run_chat_with_tools(
    session,
    conversation_id: int,
    messages: list,
    tool_defs: list,
) -> str:
    """Run LLM chat with automatic tool call handling.

    If the LLM returns tool calls, executes them and sends results back,
    repeating until the LLM returns a final text response.

    Returns the final assistant response text.
    """
    assistant_content = ""

    while True:
        # Build completion kwargs
        kwargs: dict = {
            "model": settings.llm_model,
            "messages": messages,
            "api_key": settings.llm_api_key,
            "api_base": settings.llm_api_base,
            "stream": True,
            "temperature": 0.7,
        }

        if tool_defs:
            kwargs["tools"] = tool_defs
            kwargs["tool_choice"] = "auto"

        # Get the LLM response stream
        response = await llm_client.completion(**kwargs)

        # Process the response
        tool_calls = []
        content = ""

        # Get the first chunk
        first_chunk = await response.__anext__()
        delta = first_chunk["choices"][0].delta
        content = delta.content or ""
        finish_reason = first_chunk["choices"][0].get("finish_reason")

        if finish_reason == "tool_calls":
            tool_calls = delta.tool_calls or []

        # Stream remaining chunks
        async for chunk in response:
            delta = chunk["choices"][0].delta
            if delta.content:
                content += delta.content

        assistant_content = content

        if not tool_calls:
            # No tool calls — this is the final response
            break

        # Tool calls — execute them and send results back
        for tool_call in tool_calls:
            tool_name = tool_call.function.name
            tool_args = json.loads(tool_call.function.arguments)

            logger.info("Tool call: %s with args: %s", tool_name, tool_args)

            # Record tool invocation
            tool_inv = ToolInvocation(
                conversation_id=conversation_id,
                tool_name=tool_name,
                input=tool_args,
                output={},
            )
            await _save_message(session, conversation_id, tool_inv)

            # Execute the tool
            tool = tool_registry.get(tool_name)
            if tool:
                result = await tool.execute(tool_args)
                tool_inv.output = result.data if result.success else {"error": result.error}
                await session.commit()

                # Add tool result to messages
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result.data) if result.success else f"Error: {result.error}",
                })
            else:
                logger.warning("Unknown tool: %s", tool_name)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": f"Error: unknown tool '{tool_name}'",
                })

        # Continue the loop — send the messages back to the LLM
        # to get a response based on the tool results

    return assistant_content


async def _extract_memories(session, conversation_id: int, user_text: str,
                            response_task: asyncio.Task):
    """Extract new memories from the conversation and save them."""
    try:
        assistant_content = await response_task
        memories = await memory_manager.extract_memories(
            session, conversation_id, user_text, assistant_content
        )
        if memories:
            for mem in memories:
                session.add(mem)
            await session.commit()
            logger.info("Extracted %d memories for conversation %d", len(memories), conversation_id)
    except Exception as e:
        logger.error("Failed to extract memories: %s", e, exc_info=True)


async def _record_tool_invocations(session, conversation_id: int,
                                   response_task: asyncio.Task):
    """Record tool invocations that happened during the conversation."""
    try:
        assistant_content = await response_task
        invocations = await llm_client.extract_tool_invocations(assistant_content)
        for inv in invocations:
            from models import ToolInvocation
            tool_inv = ToolInvocation(
                conversation_id=conversation_id,
                tool_name=inv["tool_name"],
                input=inv["input"],
                output=inv["output"],
            )
            session.add(tool_inv)
        await session.commit()
    except Exception as e:
        logger.error("Failed to record tool invocations: %s", e, exc_info=True)


# --- Helper ---

async def _save_message(session, conversation_id: int, message) -> None:
    """Save a message/tool invocation to the database."""
    from sqlalchemy import update
    from models import Conversation

    message.conversation_id = conversation_id
    session.add(message)
    await session.commit()

    # Update conversation last_message_at
    await session.execute(
        update(Conversation)
        .where(Conversation.id == conversation_id)
        .values(last_message_at=datetime.utcnow())
    )
    await session.commit()
