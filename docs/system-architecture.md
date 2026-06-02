# System Architecture

## Overview

AgenticJobHunt follows a **classic three-tier local architecture**: React/Next.js frontend, FastAPI API layer, and a LangGraph agent runtime sharing SQLite persistence.

```mermaid
flowchart TB
    subgraph client [Client Tier]
        Browser[Next.js 14 Browser App]
    end

    subgraph api [API Tier - FastAPI]
        Routes[candidates / runs routers]
        BG[Background Tasks]
        SSE[SSE Stream]
        RunSvc[run_service]
    end

    subgraph agent [Agent Tier - LangGraph]
        Graph[Compiled StateGraph]
        Nodes[Ingest Analyze Strategize Report Improve Discover Match]
        CP[AsyncSqliteSaver Checkpoints]
    end

    subgraph data [Data Tier]
        AppDB[(agentic_jobhunt.db)]
        CpDB[(checkpoints.db)]
        Files[uploads/]
    end

    subgraph external [External Services]
        OpenAI[OpenAI API]
        GitHub[GitHub API]
        Web[Portfolio HTTP]
    end

    Browser -->|REST JSON multipart| Routes
    Browser -->|EventSource| SSE
    Routes --> BG
    BG --> RunSvc
    RunSvc --> Graph
    Graph --> Nodes
    Graph <--> CP
    Nodes --> OpenAI
    Nodes --> GitHub
    Nodes --> Web
    RunSvc --> AppDB
    CP --> CpDB
    Routes --> Files
```

## Component responsibilities

### Frontend (`frontend/`)

| Area | Responsibility |
|------|----------------|
| `app/page.tsx` | Candidate dashboard, create flow |
| `app/candidates/[id]/intake` | Resume upload, URL form, run start, SSE progress |
| `app/candidates/[id]/report` | Report display, Gate 1 approvals |
| `app/candidates/[id]/resume` | Version timeline, diff viewer, Gate 2 |
| `app/candidates/[id]/jobs` | Job board, filters, match badges |
| `lib/api.ts` | Typed HTTP client + SSE helper |
| `components/RunProgress` | Pipeline stepper UI |

**Config:** `NEXT_PUBLIC_API_URL` in `frontend/.env.local` (must match uvicorn port).

### Backend API (`backend/app/api/`)

| Router | Prefix | Role |
|--------|--------|------|
| `candidates.py` | `/candidates` | CRUD, intake upload, read report/resume/jobs |
| `runs.py` | `/runs` | Run status, SSE stream, HITL decisions |

**Lifecycle:** On startup (`main.py` lifespan), initializes SQLAlchemy tables and compiles LangGraph with a live SQLite checkpointer.

### Agent runtime (`backend/app/agents/`)

- **`graph.py`** — Builds `StateGraph`, conditional routing after gates, compiles with checkpointer.
- **`nodes/`** — One async function per pipeline step.
- **`prompts/`** — Versioned system prompts (`.txt`).
- **`state.py`** — `GraphState` TypedDict shared across nodes.

### Services (`backend/app/services/`)

| Service | Purpose |
|---------|---------|
| `resume_parser.py` | PDF/DOCX text extraction |
| `github_fetcher.py` | Public GitHub profile via PyGithub |
| `portfolio_fetcher.py` | HTTP + readability extraction |
| `linkedin_fetcher.py` | URL + pasted text (no scrape) |
| `job_providers/` | `JobProvider` protocol; `mock` implemented |
| `run_service.py` | Execute/resume graph, persist entities, SSE event bus |

### Core (`backend/app/core/`)

| Module | Purpose |
|--------|---------|
| `config.py` | Settings, path resolution under `backend/data/` |
| `llm.py` | OpenAI + Instructor structured output |

## Deployment model (local-first)

```text
AgenticJobApplication/
├── .conda/                    # Optional conda prefix env
├── backend/
│   ├── app/                   # Application code
│   └── data/                  # Runtime data (gitignored)
│       ├── agentic_jobhunt.db
│       ├── checkpoints.db
│       └── uploads/{candidate_id}/
├── frontend/
│   └── .env.local
└── docs/
```

**Processes:**

1. `uvicorn app.main:app --reload --port 8001` (from `backend/`)
2. `npm run dev` (from `frontend/`, with conda env for npm)

No separate worker process: graph runs inside API background tasks on the same machine.

## Communication patterns

### Synchronous REST

- JSON for CRUD and decisions
- `multipart/form-data` for intake (resume file + form fields)

### Server-Sent Events (SSE)

- `GET /runs/{run_id}/stream`
- Events: `status` (connected), `progress` (node_completed, awaiting_decision, completed, error), `ping` (keepalive)

### In-memory event bus

`RunEventBus` bridges background graph execution to SSE subscribers (same process only; not suitable for multi-instance deployment without Redis).

## Security posture (v1)

- No authentication (single-user local)
- CORS restricted via `CORS_ORIGINS` (default `http://localhost:3000`)
- Uploaded files stored on disk under `backend/data/uploads/`
- API keys via environment (`.env` at project or backend root)

## Scalability path

| Concern | v1 | Future |
|---------|----|--------|
| Database | SQLite + aiosqlite | PostgreSQL |
| Checkpoints | Local SQLite file | Postgres checkpointer |
| Job queue | FastAPI BackgroundTasks | Celery / ARQ + Redis |
| SSE | In-memory bus | Redis pub/sub |
| File storage | Local disk | S3-compatible object store |

## Health check

`GET /health` returns:

```json
{
  "status": "ok",
  "service": "agentic-jobhunt",
  "agent_ready": true
}
```

`agent_ready: false` means LangGraph failed to initialize (check server logs on startup).

## Technology stack

| Layer | Technology |
|-------|------------|
| UI | Next.js 14, React 18, Tailwind, shadcn-style components |
| API | FastAPI, Uvicorn, SSE-Starlette |
| Agents | LangGraph, LangGraph Checkpoint SQLite |
| ORM | SQLAlchemy 2.x async |
| LLM | OpenAI (gpt-4o, gpt-4o-mini), Instructor |
| Parsing | pdfplumber, python-docx, PyGithub, httpx, readability-lxml |
