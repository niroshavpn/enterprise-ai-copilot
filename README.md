# Enterprise Policy and Operations Copilot

An AI assistant for a fictional company ("Acme Corp"). Employees ask questions about HR, IT and finance policies and get **cited answers (RAG)**. The agent can also **take actions through tools**: check a leave balance in SQL, or open an IT ticket after an explicit confirmation step.

![Demo](docs/demo.gif)

## Features

- **RAG over 15 policy documents** with PostgreSQL + pgvector, section-aware chunking with overlap, and numbered citations.
- **LangGraph agent** that routes each message to policy search, a leave-balance tool, or a ticket tool.
- **Confirmation gate on writes**: the agent previews a ticket and writes nothing until the user confirms.
- **Typed tools** with Pydantic input validation.
- **Evaluation in CI**: retrieval hit rate and tool-selection accuracy gate every pull request.
- **Observability**: JSON logs with request IDs, and a `/metrics` endpoint (requests, errors, p50/p95 latency, tool-call counts).
- **React + TypeScript chat UI** with expandable citation cards, a tool badge, confirm/cancel buttons, and thumbs up/down feedback stored in Postgres.

## Architecture

```
React/TS chat UI
      |  HTTP (JSON)
FastAPI (API-key auth, request-ID middleware, /metrics)
      |
LangGraph agent
  load_session -> route -> { policy | leave | ticket | confirm | cancel } -> save_session
      |                         |          |            |
      |                    pgvector     SQL tool    ticket tool (confirmation gate)
      v
PostgreSQL: documents, chunks (vector 384), employees, leave_balances,
            tickets, chat_sessions, chat_messages, feedback
```

## Tech stack

| Area | Choice |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic, SQLAlchemy |
| Agent | LangGraph |
| Retrieval | PostgreSQL + pgvector, fastembed (all-MiniLM-L6-v2, 384 dims) |
| Frontend | React, TypeScript, Vite |
| Quality | pytest, ruff, pre-commit, eval suite |
| CI | GitHub Actions (backend tests + evals, frontend lint + build) |

## Quickstart

Requires Python 3.12, Node 20, and PostgreSQL 16 with the pgvector extension.

```bash
git clone https://github.com/niroshavpn/enterprise-ai-copilot.git
cd enterprise-ai-copilot
cp .env.example .env

# database (create user/db "copilot", then enable the extension)
psql -h localhost -c "CREATE USER copilot WITH PASSWORD 'copilot' SUPERUSER;"
psql -h localhost -c "CREATE DATABASE copilot OWNER copilot;"

# backend
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts_init_db.py && python scripts_seed.py && python scripts_ingest.py
uvicorn app.main:app --reload

# frontend (new terminal)
cd frontend && npm install && npm run dev
```

Open http://localhost:5173. The default API key is `change-me` (set `API_KEY` in `.env`).

## Evaluation

See [EVALUATION.md](EVALUATION.md). Run it with:

```bash
cd backend && PYTHONPATH=. python ../evals/run_evals.py dataset.json
```

On the standard set (46 questions) retrieval hit rate and tool-selection accuracy were both 1.00. On a harder paraphrased set (10 questions) they were 0.857 and 0.70, which shows where the keyword router and the small embedding model are weak.

## Design decisions and trade-offs

- **No LLM key required to run.** Answers are extractive (the best passages with citations) and the router is keyword-based. Both sit behind interfaces so an LLM router and generator can replace them. The hard-set misses are the measured case for doing so.
- **Embeddings run locally** (fastembed/ONNX) so the project works offline and on older Intel Macs.
- **Writes need confirmation.** The ticket tool returns a preview unless `confirmed=True`, and the agent only confirms after an explicit "yes".
- **Postgres for everything** (vectors, business data, sessions) to keep the system simple.
- **Known limitations:** `/ingest` re-embeds all documents on each call; `/metrics` has no auth and in-memory counters; session memory only holds the pending action, not full conversation context; the eval sets are small and written by the project author.

## Status

Infrastructure for AWS deployment is not included yet.