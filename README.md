# AI Personal Assistant

An AI personal assistant SaaS platform with memory and tools, communicating over Slack DMs with a Next.js dashboard.

## Architecture

Four Docker services:

| Service | Purpose | Port |
|---------|---------|------|
| `slack-bot` | Core: Slack messages → LLM → memory → tools | 8000 (internal) |
| `api-server` | REST API for the Next.js dashboard | 3001 |
| `web-app` | Next.js dashboard frontend | 3000 |
| `postgres` | Shared database | 5432 |

## Quick Start

1. Copy `.env.example` to `.env` and fill in your credentials:
   - Slack bot tokens (from Slack API)
   - LLM API key (OpenAI-compatible)
   - Database credentials (defaults work locally)

2. Start with Docker Compose:
   ```bash
   docker compose up
   ```

3. Visit the dashboard at http://localhost:3000

## Technology Stack

- **Slack bot**: Python + Bolt + litellm + SQLAlchemy + asyncpg
- **API server**: Python + FastAPI + SQLAlchemy + asyncpg
- **Web app**: Next.js (App Router) + TypeScript + Tailwind CSS + shadcn/ui
- **Database**: PostgreSQL (pgvector extension for future RAG)

## Project Structure

See [PLAN.md](PLAN.md) for the full implementation plan.

## Development

### Running locally

Start all services:
```bash
docker compose up
```

### Running individual services

```bash
# Slack bot
cd slack-bot
pip install -r requirements.txt
uvicorn app:app --reload --port 8000

# API server
cd api-server
pip install -r requirements.txt
uvicorn app:app --reload --port 3001

# Web app
cd web-app
npm run dev
```

## Verification

1. `docker compose up` — All four services start and connect
2. Send a DM to the bot on Slack — Bot responds via the LLM
3. Check the dashboard — Status page shows online, conversations page shows the chat
4. Verify memory extraction — After a conversation, memories appear on the dashboard
5. Test tool execution — Example weather tool returns results, tool invocations appear on dashboard
6. Verify streaming — Slack bot sends incremental updates as the LLM generates text
