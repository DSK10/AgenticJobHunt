# AgenticJobHunt

AI-powered multi-agent system for candidate profile analysis, resume improvement, and job matching.

## Documentation

Detailed design docs live in [`docs/`](docs/):

- [Blueprint](docs/blueprint.md) — product vision, scope, roadmap
- [System Architecture](docs/system-architecture.md) — components and data flow
- [Agent Flow](docs/agent-flow.md) — LangGraph pipeline and HITL gates
- [Data Model](docs/data-model.md) — database schema
- [API Reference](docs/api-reference.md) — REST and SSE endpoints

## Architecture

- **Backend**: Python 3.11, FastAPI, LangGraph (multi-agent orchestration with HITL gates)
- **Frontend**: Next.js 14, Tailwind CSS, shadcn-style components
- **LLM**: OpenAI — **GPT-5.4** for profile/resume analysis (configurable via `OPENAI_MODEL_PROFILE`)
- **Database**: SQLite (local-first, Postgres-ready schema)

## Features

1. **Profile Intake** — Upload resume (PDF/DOCX) + LinkedIn, GitHub, portfolio URLs
2. **Multi-Agent Analysis** — Ingest → Analyze → Strategize → Report
3. **HITL Gate 1** — Approve auto-improve resume and/or proceed to job hunt
4. **Resume Improvement** — AI rewrites resume with version history and diff viewer
5. **HITL Gate 2** — Accept version, request changes, or proceed to job hunt
6. **Job Discovery** — Live APIs (Remotive, RemoteOK, Arbeitnow, MeetFrank) + optional Adzuna, SerpAPI, JSearch, JobDataLake
7. **Job Matching** — LLM-assisted match scoring with reasons

## Quick Start

### Prerequisites

- Conda (recommended) or Python 3.11+ venv
- Node.js 18+ and npm (included via conda setup below, or install separately)
- OpenAI API key (optional — fallbacks work for demo)

### 1. Environment

```bash
cp .env.example .env
# Edit .env and set OPENAI_API_KEY
```

### 2. Backend

**Option A — Conda (prefix env, recommended)**

```bash
# One-time setup (already created at ./.conda)
conda create --prefix ./.conda python=3.11 pip -y
conda install --prefix ./.conda nodejs -y   # provides npm for the frontend
conda activate ./.conda
pip install -e backend

# Run the API
cd backend
uvicorn app.main:app --reload --port 8000
```

**Option B — venv**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 3. Frontend

**Important:** activate the conda env first so `npm` is on your PATH.

```bash
conda activate ./.conda
cd frontend
npm install
npm run dev
```

App: http://localhost:3000

## Usage Flow

1. **Dashboard** → Create a new candidate
2. **Intake** → Upload resume + social profile links
3. Wait for analysis pipeline (SSE progress shown)
4. **Report** → Review strengths, weaknesses, role priorities
5. **Gate 1** → Toggle "Auto-improve resume" and/or "Proceed to job hunt"
6. **Resume** (if improved) → Review diffs, accept or request changes
7. **Gate 2** → Accept resume or proceed to job hunt
8. **Jobs** → Browse ranked job matches with filters

## Project Structure

```
AgenticJobApplication/
├── backend/
│   ├── app/
│   │   ├── agents/          # LangGraph nodes, prompts, graph
│   │   ├── api/             # FastAPI routes
│   │   ├── core/            # Config, LLM wrapper
│   │   ├── db/              # SQLAlchemy models
│   │   └── services/        # Resume parser, fetchers, job providers
│   └── pyproject.toml
├── frontend/
│   ├── app/                 # Next.js pages
│   ├── components/          # UI components
│   └── lib/                 # API client
├── .env.example
└── README.md
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/candidates` | Create candidate |
| GET | `/candidates` | List candidates |
| POST | `/candidates/{id}/intake` | Upload resume + profiles, start run |
| GET | `/candidates/{id}/report` | Get analysis report |
| GET | `/candidates/{id}/resume-versions` | Resume version history |
| GET | `/candidates/{id}/jobs` | Job matches |
| GET | `/runs/{id}/stream` | SSE progress stream |
| POST | `/runs/{id}/decisions` | Submit HITL gate decisions |

## Job providers

Real search is on by default (no API keys required for Remotive, Remote OK, Arbeitnow, MeetFrank). See **[docs/job-api-providers.md](docs/job-api-providers.md)** for the full list of free/freemium APIs and env vars.

```bash
# Optional keys in .env
ADZUNA_APP_ID=...
ADZUNA_APP_KEY=...
SERPAPI_KEY=...
JSEARCH_API_KEY=...   # RapidAPI
JOBDATALAKE_API_KEY=...

# Demo fake jobs (example.com) — off by default
ENABLE_MOCK_JOBS=false
```

Add new providers under `backend/app/services/job_providers/` and register in `registry.py`.

## License

MIT
