# API Reference

Base URL: `http://localhost:8001` (or value of `NEXT_PUBLIC_API_URL`)

Interactive docs: `http://localhost:8001/docs` (Swagger UI)

## Health

### `GET /health`

```json
{
  "status": "ok",
  "service": "agentic-jobhunt",
  "agent_ready": true
}
```

| Field | Description |
|-------|-------------|
| `agent_ready` | `true` if LangGraph compiled successfully at startup |

---

## Candidates

### `POST /candidates`

Create a candidate.

**Body (JSON):**

```json
{
  "name": "Jane Doe",
  "email": "jane@example.com"
}
```

**Response:** `CandidateResponse`

```json
{
  "id": "uuid",
  "name": "Jane Doe",
  "email": "jane@example.com",
  "created_at": "2026-06-02T19:00:00+00:00"
}
```

---

### `GET /candidates`

List all candidates (newest first).

---

### `GET /candidates/{candidate_id}`

Get one candidate.

---

### `POST /candidates/{candidate_id}/intake`

Upload profile materials and **start the agent pipeline** (background).

**Content-Type:** `multipart/form-data`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `resume` | file | Yes | PDF or DOCX |
| `linkedin_url` | string | No | Profile URL (reference) |
| `linkedin_paste` | string | No | About + experience text |
| `github_url` | string | No | e.g. `https://github.com/user` |
| `portfolio_url` | string | No | Personal site URL |

**Response:**

```json
{
  "run_id": "uuid",
  "candidate_id": "uuid",
  "status": "started"
}
```

**Side effects:**

- Creates `Run` with `status=pending` → graph updates to `running` → …
- Saves resume under `backend/data/uploads/{candidate_id}/`

---

### `GET /candidates/{candidate_id}/profile-sources`

Returns what profile data is already stored (for the supplement form on the report page).

**Response:**

```json
{
  "has_resume": true,
  "linkedin_url": "",
  "has_linkedin_text": false,
  "github_url": "https://github.com/username",
  "has_github_data": true,
  "portfolio_url": "",
  "has_portfolio_text": false
}
```

---

### `POST /candidates/{candidate_id}/reanalyze`

Add or update LinkedIn / GitHub / portfolio details and **re-run analysis** (ingest → report → Gate 1). Reuses the last uploaded resume unless a new file is provided.

**Content-Type:** `multipart/form-data`

| Field | Required | Description |
|-------|----------|-------------|
| `linkedin_url` | No | LinkedIn profile URL |
| `linkedin_paste` | No | About + experience text (recommended if missing) |
| `github_url` | No | GitHub profile URL |
| `portfolio_url` | No | Portfolio site URL |
| `resume` | No | Optional replacement resume (PDF/DOCX) |

At least one new non-empty field is required (enforced in UI; server merges with stored profile).

**Response:** Same shape as intake — `{ "run_id", "candidate_id", "status": "reanalysis_started", "message" }`

---

### `GET /candidates/{candidate_id}/report`

Latest analysis report.

**404** if pipeline has not finished the `report` node yet.

**Response:**

```json
{
  "id": "uuid",
  "candidate_id": "uuid",
  "strengths": ["..."],
  "weaknesses": ["..."],
  "role_priorities": [
    {
      "role": "Software Engineer",
      "priority": 1,
      "seniority": "Mid-level",
      "rationale": "...",
      "fit_score": 82.0
    }
  ],
  "recommendations": ["..."],
  "raw_md": "# Candidate Profile Report\n...",
  "created_at": "..."
}
```

---

### `GET /candidates/{candidate_id}/resume-versions`

All resume versions ordered by `version_no`.

---

### `GET /candidates/{candidate_id}/jobs`

Job matches for candidate, sorted by `score` descending.

**Response:** array of `JobMatchResponse`

```json
[
  {
    "id": "uuid",
    "score": 78.5,
    "reasons": ["Skill overlap with Python", "..."],
    "job": {
      "source": "mock",
      "external_id": "mock-001",
      "title": "Senior Software Engineer",
      "company": "TechFlow Inc",
      "location": "Remote, US",
      "url": "https://...",
      "description": "..."
    },
    "computed_at": "..."
  }
]
```

---

### `GET /candidates/{candidate_id}/runs`

All runs for a candidate (newest first).

**Response:** array of `RunResponse`

```json
{
  "id": "uuid",
  "candidate_id": "uuid",
  "status": "awaiting_gate1",
  "current_node": "gate1",
  "checkpoint_thread_id": "uuid",
  "created_at": "..."
}
```

---

## Runs

### `POST /runs`

Returns the latest existing run for a candidate (intake already creates runs).

**Body:**

```json
{
  "candidate_id": "uuid"
}
```

---

### `GET /runs/{run_id}`

Current run status.

---

### `GET /runs/{run_id}/stream`

**Server-Sent Events** stream for live progress.

**Event types:**

| Event name | Payload `type` | Description |
|------------|----------------|-------------|
| `status` | `connected` | Initial connection + current status |
| `progress` | `started` | Run began |
| `progress` | `node_completed` | Node finished; includes `node` |
| `progress` | `awaiting_decision` | HITL gate; includes `gate` (1 or 2) |
| `progress` | `completed` | Pipeline finished |
| `progress` | `error` | Failure; includes `message` |
| `ping` | `ping` | Keepalive every 30s |

**Example (progress):**

```json
{
  "type": "node_completed",
  "node": "analyze",
  "status": "running"
}
```

**Client usage:** see `frontend/lib/api.ts` → `streamRunEvents()`.

---

### `POST /runs/{run_id}/decisions`

Resume graph after HITL interrupt.

**Body (JSON):**

```json
{
  "gate": 1,
  "approve_improve": true,
  "approve_hunt": false
}
```

Gate 2 example:

```json
{
  "gate": 2,
  "accept_version": true,
  "request_changes": false,
  "proceed_to_hunt": false,
  "feedback": ""
}
```

| Field | Gate | Description |
|-------|------|-------------|
| `gate` | 1 or 2 | Required |
| `approve_improve` | 1 | Run resume improver |
| `approve_hunt` | 1 | Run job discovery + matching |
| `accept_version` | 2 | Mark latest version accepted |
| `request_changes` | 2 | Loop back to improver |
| `proceed_to_hunt` | 2 | Run discover + match |
| `feedback` | 2 | Optional text for next improve pass |

**Response:**

```json
{
  "run_id": "uuid",
  "gate": 1,
  "status": "decision_submitted"
}
```

Processing happens in a **background task**; poll run status or use SSE.

---

## Error responses

Standard FastAPI format:

```json
{
  "detail": "Report not found"
}
```

| Code | Common causes |
|------|----------------|
| 404 | Candidate/run/report not found |
| 422 | Validation error on body/form |
| 500 | Unhandled server error |

---

## CORS

Allowed origins from `CORS_ORIGINS` (comma-separated). Default: `http://localhost:3000`.

---

## Environment variables

See [../.env.example](../.env.example):

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | LLM access |
| `DATABASE_URL` | SQLAlchemy async URL |
| `CHECKPOINT_DB_PATH` | LangGraph checkpoints |
| `UPLOAD_DIR` | Resume storage |
| `CORS_ORIGINS` | Frontend origin(s) |
| `GITHUB_TOKEN` | Optional; higher GitHub rate limits |
| `SERPAPI_KEY` / `JSEARCH_API_KEY` | Future job providers |
