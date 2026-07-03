# AI Personal Assistant — Implementation Plan

## Context

Building an AI personal assistant that communicates with the user over Slack DMs, with a Next.js dashboard for viewing status, memory entries, and chat history. Runs on Docker, connects to a remote OpenAI-compatible LLM API.

## Architecture

Four Docker services:

| Service | Purpose | Port |
|---------|---------|------|
| `slack-bot` | Core: Slack messages → LLM → memory → tools | 8000 (internal) |
| `api-server` | REST API for the Next.js dashboard | 3001 |
| `web-app` | Next.js dashboard frontend | 3000 |
| `postgres` | Shared database | 5432 |

The external LLM API is **not** part of this project's containers — it's a remote service.

## Technology Stack

- **Slack bot**: Python + Bolt + litellm (for OpenAI-compatible streaming API) + SQLAlchemy + asyncpg
- **API server**: Python + FastAPI + SQLAlchemy + asyncpg
- **Web app**: Next.js (App Router) + TypeScript + Tailwind CSS + shadcn/ui
- **Database**: PostgreSQL (pgvector extension reserved for future RAG)
- **Docker Compose** for orchestration

## Project Structure

```
ai-personal-assistant/
├── README.md
├── PLAN.md
├── docker-compose.yml
├── .env.example
├── .dockerignore
│
├── slack-bot/
│   ├── Dockerfile, requirements.txt, pyproject.toml, .dockerignore
│   ├── app.py              — Bolt app entry point, message handler
│   ├── config.py           — env var loading
│   ├── database.py         — PostgreSQL connection (asyncpg + SQLAlchemy)
│   ├── llm.py              — litellm client with streaming support
│   ├── memory.py           — Memory extraction, storage, retrieval
│   ├── tools/
│   │   ├── base.py         — Tool base class + registry
│   │   ├── __init__.py     — Auto-discovery & registration
│   │   └── weather.py      — Example tool
│
├── api-server/
│   ├── Dockerfile, requirements.txt
│   ├── app.py              — FastAPI app, route definitions
│   ├── config.py
│   ├── database.py
│   ├── models.py           — SQLAlchemy ORM models
│   ├── schemas.py          — Pydantic schemas
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── status.py       — GET /api/status
│   │   ├── conversations.py — GET /api/conversations, /api/conversations/:id
│   │   ├── memories.py     — CRUD /api/memories
│   │   └── tools.py        — GET /api/tool-invocations
│   └── middleware/
│       ├── __init__.py
│       └── sse.py          — Server-sent events for real-time dashboard updates
│
└── web-app/
    ├── Dockerfile, package.json, next.config.mjs, tsconfig.json
    ├── .env.local.example, .dockerignore
    ├── src/
        ├── app/
        │   ├── layout.tsx
        │   ├── page.tsx     — Dashboard home (status card)
        │   ├── conversations/
        │   │   ├── page.tsx — Conversation list
        │   │   └── [id]/
        │   │       └── page.tsx — Conversation detail (messages)
        │   ├── memories/
        │   │   └── page.tsx — Memories list + CRUD
        │   └── tool-invocations/
        │       └── page.tsx — Tool invocation log
        ├── components/
        │   ├── status-card.tsx
        │   ├── message-list.tsx
        │   ├── memory-card.tsx
        │   └── tool-card.tsx
        └── lib/
            ├── api-client.ts — HTTP client for api-server
            └── sse-client.ts — SSE event listener
```

## Database Schema

```sql
CREATE TABLE users (
    id          BIGSERIAL PRIMARY KEY,
    slack_id    VARCHAR(255) NOT NULL UNIQUE,
    name        VARCHAR(255),
    email       VARCHAR(255),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE conversations (
    id          BIGSERIAL PRIMARY KEY,
    user_id     BIGINT NOT NULL REFERENCES users(id),
    title       VARCHAR(500),
    last_message_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE messages (
    id              BIGSERIAL PRIMARY KEY,
    conversation_id BIGINT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role            VARCHAR(50) NOT NULL,       -- 'user' | 'assistant' | 'tool_call' | 'tool_result'
    content         TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE memories (
    id              BIGSERIAL PRIMARY KEY,
    conversation_id BIGINT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    category        VARCHAR(100) NOT NULL,      -- 'preference' | 'fact' | 'task' | 'context'
    content         TEXT NOT NULL,
    metadata        JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE tool_invocations (
    id              BIGSERIAL PRIMARY KEY,
    conversation_id BIGINT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    tool_name       VARCHAR(100) NOT NULL,
    input           JSONB DEFAULT '{}',
    output          JSONB DEFAULT '{}',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

Indexes: `idx_messages_conversation`, `idx_messages_role`, `idx_messages_created_at`, `idx_memories_category`, `idx_memories_conversation`, `idx_tool_invocations_conversation`

## Memory System Design

Two-layer memory:

**Layer 1 — Short-term context:** Last N messages from the conversation (configurable, default 20 messages / ~5-10 turns) are retrieved and injected into the LLM prompt for context.

**Layer 2 — Long-term memories:** After each conversation turn, the assistant evaluates whether new information should be persisted as a memory entry (category: preference/fact/task/context). Memories are retrieved via keyword search (ILIKE) on the `content` field and injected into the prompt. If RAG is needed later, pgvector can be added to PostgreSQL without changing the architecture.

## Tool Plugin System

Registry pattern with auto-discovery. Each tool implements:

```python
class Tool(ABC):
    name: str              # e.g., "weather"
    description: str       # Shown to the LLM in the tool definition
    async def execute(self, params: dict) -> ToolResult
```

Tools are registered in `tools/__init__.py`. The LLM uses tool calling (function calling) — when it decides a tool should be invoked, the bot looks up the tool, executes it, and sends the result back to the LLM. Every tool call is recorded in the `tool_invocations` table.

## API Endpoints (Dashboard)

```
GET    /api/status                          — { online, last_message_at, current_conversation_id }
GET    /api/conversations                   — [ { id, title, last_message_at } ]
GET    /api/conversations/:id               — { id, title, messages: [...] }
GET    /api/conversations/:id/memories      — [ { id, category, content, metadata, created_at } ]
GET    /api/memories                        — [ { id, category, content, metadata, created_at } ]
POST   /api/memories                        — create memory
PUT    /api/memories/:id                    — update memory
DELETE /api/memories/:id                    — delete memory
GET    /api/tool-invocations                — [ { id, tool_name, input, output, created_at } ]
GET    /api/events                          — SSE stream for real-time updates
```

## Implementation Order

1. **Docker Compose + PostgreSQL** — Set up the container orchestration and database schema
2. **Slack bot core** — Bolt app, message handler, LLM integration (litellm), conversation storage
3. **Memory system** — Memory extraction, storage, and retrieval
4. **Tool plugin system** — Base class, registry, example weather tool
5. **API server** — FastAPI endpoints for dashboard data
6. **Web dashboard** — Next.js pages and components for status, conversations, memories, tool invocations

## Verification

1. `docker compose up` — All four services start and connect
2. Send a DM to the bot on Slack — Bot responds via the LLM
3. Check the dashboard — Status page shows online, conversations page shows the chat
4. Verify memory extraction — After a conversation, memories appear on the dashboard
5. Test tool execution — Example weather tool returns results, tool invocations appear on dashboard
6. Verify streaming — Slack bot sends incremental updates as the LLM generates text
