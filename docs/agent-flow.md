# Agent Flow

## Pipeline summary

AgenticJobHunt uses **one LangGraph `StateGraph`** per candidate run. The graph runs automatically from intake until the first **interrupt** (Gate 1). Further progress requires **HTTP decisions** that resume the graph with `Command(resume=...)`.

```mermaid
stateDiagram-v2
    [*] --> ingest
    ingest --> analyze
    analyze --> strategize
    strategize --> report
    report --> gate1

    gate1 --> improve: approve_improve
    gate1 --> discover: approve_hunt only
    gate1 --> end_no_action: neither

    improve --> gate2
    gate2 --> improve: request_changes
    gate2 --> discover: proceed_to_hunt
    gate2 --> end_no_action: accept only

    discover --> match
    match --> [*]
    end_no_action --> [*]

    note right of gate1
        interrupt() waits for
        POST /runs/{id}/decisions gate=1
    end note

    note right of gate2
        interrupt() waits for
        POST /runs/{id}/decisions gate=2
    end note
```

## Graph nodes

| Node | Type | LLM | Description |
|------|------|-----|-------------|
| `ingest` | Auto | No | Parse resume; fetch GitHub/portfolio; process LinkedIn paste |
| `analyze` | Auto | Yes (mini) | Structured profile analysis (skills, gaps, summary) |
| `strategize` | Auto | Yes (4o) | Ranked role recommendations with fit scores |
| `report` | Auto | No | Compose strengths, weaknesses, recommendations, markdown report |
| `gate1` | **HITL** | No | `interrupt()` — wait for improve/hunt approvals |
| `improve` | Auto | Yes (4o) | Rewrite resume in Markdown; append version + diff |
| `gate2` | **HITL** | No | `interrupt()` — accept, request changes, or proceed to hunt |
| `discover` | Auto | No | Query all `JobProvider` implementations, dedupe |
| `match` | Auto | Yes (mini) | Score each job 0–100 with reasons |
| `end_no_action` | Auto | No | Mark completed when user declines all actions |

**Source:** `backend/app/agents/graph.py`, `backend/app/agents/nodes/`

## Gate 1 routing

After Gate 1 resume payload:

```json
{
  "approve_improve": true,
  "approve_hunt": false
}
```

| approve_improve | approve_hunt | Next node(s) |
|-----------------|----------------|--------------|
| true | false | `improve` → `gate2` |
| false | true | `discover` → `match` |
| true | true | `improve` first (hunt after Gate 2 or via Gate 2 `proceed_to_hunt`) |
| false | false | `end_no_action` |

## Gate 2 routing

Resume payload:

```json
{
  "accept_version": true,
  "request_changes": false,
  "proceed_to_hunt": false,
  "feedback": ""
}
```

| Condition | Next node |
|-----------|-----------|
| `request_changes: true` | `improve` (loops; uses `feedback` in prompt) |
| `proceed_to_hunt: true` | `discover` → `match` |
| Otherwise | `end_no_action` |

## Graph state (`GraphState`)

Defined in `backend/app/agents/state.py`:

| Field | Set by | Purpose |
|-------|--------|---------|
| `candidate_id` | Intake | DB foreign key |
| `run_id` | Intake | Run tracking + SSE |
| `raw_inputs` | Intake | Resume bytes, URLs, paste |
| `parsed_profile` | ingest | Combined text + structured fetches |
| `analysis` | analyze | Skills, YoE, domains, gaps |
| `role_priorities` | strategize | Ranked roles list |
| `report` | report | Final report dict + `raw_md` |
| `approval_improve` / `approval_hunt` | gate1 | Routing flags |
| `gate2_decision` | gate2 | Second gate payload |
| `resume_versions` | improve | In-memory version list |
| `current_resume_md` | ingest/improve | Active resume text |
| `jobs` | discover | Raw job listings |
| `job_matches` | match | Scored results |
| `status` / `current_node` | All nodes | UI progress |
| `improvement_feedback` | gate2 | User notes for re-improve |

## Execution lifecycle

```mermaid
sequenceDiagram
    participant UI as Next.js UI
    participant API as FastAPI
    participant BG as Background Task
    participant Graph as LangGraph
    participant DB as SQLite

    UI->>API: POST /candidates/{id}/intake
    API->>DB: Create Run status=pending
    API->>BG: execute_run_until_interrupt()
    API-->>UI: run_id

    UI->>API: GET /runs/{id}/stream SSE
    BG->>Graph: astream(initial_state)
    loop Each node
        Graph-->>BG: node output
        BG->>DB: Update run status current_node
        BG->>DB: Persist profile report versions matches
        BG-->>UI: SSE node_completed
    end
    Graph-->>BG: interrupt at gate1
    BG->>DB: status=awaiting_gate1
    BG-->>UI: SSE awaiting_decision

    UI->>API: POST /runs/{id}/decisions gate=1
    API->>BG: resume_run_with_decision()
    BG->>Graph: astream(Command(resume=...))
```

## Persistence during run

`run_service.py` writes to the app database after relevant nodes:

| Node output key | DB table |
|-----------------|----------|
| `parsed_profile` | `profiles` |
| `report` | `reports` |
| `resume_versions` | `resume_versions` |
| `job_matches` | `jobs` + `job_matches` |

Run metadata (`runs.status`, `runs.current_node`, `runs.error_message`) updated on every node transition.

## Checkpointing

- **Checkpointer:** `AsyncSqliteSaver` → `backend/data/checkpoints.db`
- **Thread ID:** `runs.checkpoint_thread_id` (UUID per run)
- **Initialized:** FastAPI app lifespan (must stay open for app lifetime)
- **Resume:** `Command(resume={...})` with gate-specific payload

Allows closing the browser and resuming approvals later (same `run_id`).

## Run status values

| Status | Meaning |
|--------|---------|
| `pending` | Run created; graph not started or failed before first node |
| `running` | Graph executing a node |
| `awaiting_gate1` | Paused at Gate 1; report should exist in DB |
| `awaiting_gate2` | Paused at Gate 2; resume version(s) exist |
| `completed` | Terminal success |
| `failed` | Exception; see `error_message` and server logs |

## Prompts

| File | Used by | Model (default) |
|------|---------|-----------------|
| `prompts/analyze.txt` | analyze | `gpt-5.4` (`OPENAI_MODEL_PROFILE`) |
| `prompts/strategize.txt` | strategize | `gpt-5.4` |
| `prompts/improve_resume.txt` | improve | `gpt-5.4` |
| `prompts/match_jobs.txt` | match | `gpt-4o-mini` (`OPENAI_MODEL_JOB_MATCH`) |

## Demo mode (no OpenAI key)

Nodes catch LLM errors and return **heuristic fallback** data so the pipeline completes for UI testing. Production use should set `OPENAI_API_KEY` in `.env`.

## Ingestion details

```mermaid
flowchart LR
    Resume[PDF/DOCX] --> Parser[pdfplumber / python-docx]
    GH[GitHub URL] --> PyGithub[Public repos langs bio]
    LI[LinkedIn paste] --> Text[Plain text block]
    PF[Portfolio URL] --> HTTP[httpx + readability]

    Parser --> Combined[combined_summary]
    PyGithub --> Combined
    Text --> Combined
    HTTP --> Combined
    Combined --> analyze
```

**LinkedIn URL without paste:** URL stored; analysis note recommends pasting About/Experience for richer results.

## Job discovery (v1)

- Provider: `MockJobProvider` (`backend/app/services/job_providers/mock.py`)
- Stubs: `serpapi.py`, `jsearch.py` for future wiring
- Registration: `get_job_providers()` in `mock.py`

## Observability

1. **UI:** `RunProgress` component — step chips + status badge
2. **API:** `GET /runs/{id}`, `GET /candidates/{id}/runs`
3. **SSE:** Real-time `node_completed` / `awaiting_decision` events
4. **Logs:** Uvicorn stdout; background exceptions logged with `run_id`

## Known routing nuance

If Gate 1 approves **both** improve and hunt, the graph routes to **`improve` first** (not parallel). Job hunt proceeds after Gate 2 (`proceed_to_hunt`) or if only hunt was selected at Gate 1.
