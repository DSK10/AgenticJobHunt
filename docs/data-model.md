# Data Model

## Storage overview

AgenticJobHunt uses **two SQLite databases** plus **filesystem uploads**:

| Store | Path | Purpose |
|-------|------|---------|
| Application DB | `backend/data/agentic_jobhunt.db` | Candidates, reports, jobs, runs |
| Checkpoint DB | `backend/data/checkpoints.db` | LangGraph state snapshots |
| Uploads | `backend/data/uploads/{candidate_id}/` | Original resume files |

Configured via `DATABASE_URL`, `CHECKPOINT_DB_PATH`, `UPLOAD_DIR` in `.env` (paths resolved relative to `backend/`).

## Entity relationship diagram

```mermaid
erDiagram
    Candidate ||--o| Profile : has
    Candidate ||--o{ Report : has
    Candidate ||--o{ ResumeVersion : has
    Candidate ||--o{ Run : has
    Candidate ||--o{ JobMatch : has
    Job ||--o{ JobMatch : has

    Candidate {
        string id PK
        string name
        string email
        datetime created_at
    }

    Profile {
        string id PK
        string candidate_id FK
        text parsed_json
        text source_blob_paths
    }

    Report {
        string id PK
        string candidate_id FK
        text strengths
        text weaknesses
        text role_priorities_json
        text recommendations
        text raw_md
    }

    ResumeVersion {
        string id PK
        string candidate_id FK
        int version_no
        text content_md
        text diff_from_prev
        bool accepted
    }

    Run {
        string id PK
        string candidate_id FK
        string status
        string current_node
        string checkpoint_thread_id
        text error_message
    }

    Job {
        string id PK
        string source
        string external_id
        string title
        string company
    }

    JobMatch {
        string id PK
        string candidate_id FK
        string job_id FK
        float score
        text reasons_json
    }
```

## Tables

### `candidates`

Primary entity representing a job seeker.

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID string | Primary key |
| `name` | string | Required |
| `email` | string | Optional |
| `created_at` | datetime | UTC |

### `profiles`

One row per candidate (latest parsed profile JSON).

| Column | Type | Notes |
|--------|------|-------|
| `parsed_json` | JSON text | Resume + social combined structure |
| `source_blob_paths` | JSON text | File path metadata (extensible) |

### `reports`

Append-only per analysis run in v1 (multiple rows possible per candidate; UI reads latest).

| Column | Type | Notes |
|--------|------|-------|
| `strengths` | JSON array string | List of bullet strings |
| `weaknesses` | JSON array string | List of gap strings |
| `role_priorities_json` | JSON array | `RolePriority` objects |
| `recommendations` | JSON array string | Action items |
| `raw_md` | text | Full markdown report |

### `resume_versions`

Version history for AI-improved resumes.

| Column | Type | Notes |
|--------|------|-------|
| `version_no` | int | 1-based increment |
| `content_md` | text | Full resume markdown |
| `content_pdf_path` | string | Optional; not generated in v1 |
| `diff_from_prev` | text | Unified diff vs previous version |
| `accepted` | bool | Set when user accepts at Gate 2 |

### `runs`

Pipeline execution tracking.

| Column | Type | Notes |
|--------|------|-------|
| `status` | string | See agent-flow.md |
| `current_node` | string | Last LangGraph node name |
| `checkpoint_thread_id` | string | LangGraph `configurable.thread_id` |
| `error_message` | text | Set on failure |

### `jobs`

Deduplicated job catalog across candidates.

| Column | Type | Notes |
|--------|------|-------|
| `source` | string | e.g. `mock`, `serpapi` |
| `external_id` | string | Provider-native ID |
| Unique | (`source`, `external_id`) | Prevents duplicates |

### `job_matches`

Per-candidate scoring against a job.

| Column | Type | Notes |
|--------|------|-------|
| `score` | float | 0–100 |
| `reasons_json` | JSON array | Match rationale strings |

## JSON shapes (application layer)

### RolePriority

```json
{
  "role": "Software Engineer",
  "priority": 1,
  "seniority": "Mid-level",
  "rationale": "...",
  "fit_score": 82.0
}
```

### JobListing

```json
{
  "source": "mock",
  "external_id": "mock-001",
  "title": "Senior Software Engineer",
  "company": "TechFlow Inc",
  "location": "Remote, US",
  "url": "https://...",
  "description": "..."
}
```

### Parsed profile (excerpt)

```json
{
  "resume_text": "...",
  "linkedin_text": "...",
  "github_data": { "username": "...", "top_repos": [], "languages": {} },
  "portfolio_text": "...",
  "combined_summary": "## Resume\n..."
}
```

## LangGraph checkpoints

Separate from application tables. Managed by `langgraph-checkpoint-sqlite`:

- Stores graph state per `thread_id`
- Enables `interrupt()` / `Command(resume=...)`
- Not queried directly by the frontend

## Migrations

v1 uses `Base.metadata.create_all` on startup (`init_db()`). No Alembic yet. For production, introduce Alembic migrations before schema changes.

## Postgres migration notes

When moving off SQLite:

1. Change `DATABASE_URL` to `postgresql+asyncpg://...`
2. Replace `AsyncSqliteSaver` with Postgres checkpointer
3. Keep JSON-in-text columns or normalize to JSONB
4. Move uploads to object storage with signed URLs
