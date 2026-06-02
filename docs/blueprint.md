# AgenticJobHunt Blueprint

## Vision

AgenticJobHunt is an AI-assisted career platform that ingests a candidate’s professional footprint (resume, LinkedIn, GitHub, portfolio), produces an evidence-based profile report, optionally improves the resume with human approval, and discovers ranked job opportunities—without auto-applying on the candidate’s behalf.

## Problem statement

Job seekers struggle to:

- Objectively assess profile strengths and gaps across multiple sources
- Prioritize which roles to target
- Tailor resumes while keeping version history
- Discover and compare jobs across platforms in one place

Manual copy-paste into ChatGPT lacks structure, audit trails, and gated human control over high-impact actions.

## Solution (v1)

A **single orchestrated LangGraph pipeline** with **two human-in-the-loop (HITL) approval gates**, exposed through a **Next.js UI** and **FastAPI backend**.

```mermaid
flowchart TB
    subgraph input [Candidate Input]
        Resume[Resume PDF/DOCX]
        LinkedIn[LinkedIn paste or URL]
        GitHub[GitHub URL]
        Portfolio[Portfolio URL]
    end

    subgraph analysis [Automated Analysis]
        Report[Profile Report]
        Roles[Role Priorities]
    end

    subgraph hitl1 [HITL Gate 1]
        ImproveQ[Approve resume improve?]
        HuntQ[Approve job hunt?]
    end

    subgraph optional [Optional Paths]
        ResumeV[Resume versions + diff]
        Jobs[Job discovery + match scores]
    end

    input --> analysis --> hitl1
    hitl1 -->|improve| ResumeV
    hitl1 -->|hunt| Jobs
    ResumeV --> hitl2[HITL Gate 2] --> Jobs
```

## Design principles

1. **Human-in-the-loop by default** — No silent resume rewrite or job application; explicit approvals at gates.
2. **Truthful augmentation** — Resume improver must not invent credentials; prompts enforce fact preservation.
3. **Pluggable job providers** — Mock data in v1; real APIs (SerpAPI, JSearch, Adzuna) plug in behind a protocol.
4. **Local-first** — SQLite + file uploads; schema and paths ready for Postgres/multi-tenant later.
5. **Observable runs** — Every pipeline execution is a `Run` with status, current node, and SSE progress.
6. **Provider-agnostic LLM** — OpenAI via a thin wrapper; fallbacks when API key is absent (demo mode).

## Scope matrix

| Capability | v1 | Planned |
|------------|----|---------|
| Resume upload (PDF/DOCX) | Yes | — |
| LinkedIn full scrape | No | Optional with user consent |
| LinkedIn paste + URL reference | Yes | — |
| GitHub public profile fetch | Yes | — |
| Portfolio text extraction | Yes | — |
| Profile analysis report | Yes | — |
| Role priority ranking | Yes | — |
| Resume auto-improve | Yes | — |
| LinkedIn/GitHub/portfolio auto-edit | No | v2+ |
| Job discovery (mock) | Yes | — |
| Job discovery (Google/LinkedIn APIs) | No | v2 |
| Match scoring with reasons | Yes | — |
| Auto-apply to jobs | No | Out of scope |
| Multi-user auth | No | v2 |
| Tailored cover letter per job | No | v2 |

## User journey

1. **Dashboard** — Create candidate profile.
2. **Intake** — Upload resume + social URLs; start analysis run.
3. **Report** — Review strengths, weaknesses, recommended roles (priority order).
4. **Gate 1** — Choose: auto-improve resume, proceed to job hunt, both, or neither.
5. **Resume** (if improved) — Compare versions (diff); accept, request another pass, or proceed to hunt.
6. **Gate 2** — Final resume decision before job phase.
7. **Jobs** — Browse ranked matches with filters and match rationale.

## Success metrics (product)

- Time from intake to report &lt; 2 minutes (with OpenAI)
- User completes Gate 1 without confusion (clear status in UI)
- Resume version history retained for every improvement pass
- Job board shows score + ≥3 reasons per listing

## Technical north star

- One `StateGraph` with checkpointing (resume after browser close)
- Background execution via FastAPI `BackgroundTasks`
- Real-time UI via SSE (`/runs/{id}/stream`)
- Separation: **agents** (graph), **services** (I/O), **api** (HTTP), **db** (persistence)

## Roadmap phases

### Phase 1 (current) — MVP

- LangGraph pipeline with HITL gates
- Mock job provider
- Local SQLite
- Next.js UI (dashboard, intake, report, resume, jobs)

### Phase 2 — Real job data

- SerpAPI (Google Jobs), JSearch, Adzuna providers
- Rate limiting and provider health checks
- Deduping and caching of job listings

### Phase 3 — Profile expansion

- LinkedIn/GitHub/portfolio improvement suggestions (copy-paste workflow)
- Optional portfolio section generator
- Export improved resume as PDF

### Phase 4 — Platform

- Auth (OAuth), multi-tenant Postgres
- Per-candidate API keys / billing for LLM usage
- Webhooks or email when run completes

## Risks and mitigations

| Risk | Mitigation |
|------|------------|
| LinkedIn ToS on scraping | Paste-only in v1; document limits |
| LLM cost / latency | GPT-4o-mini for extraction; GPT-4o for strategy/improve |
| Stale run status | SSE + polling; failed runs marked in DB |
| Checkpoint / DB path issues | Absolute paths from `backend/data/` |

## Glossary

- **Run** — One execution of the LangGraph pipeline for a candidate intake or resumed decision.
- **Gate** — LangGraph `interrupt()` pause waiting for human decision via API.
- **Job provider** — Pluggable adapter implementing `search(query, filters) -> list[JobListing]`.
- **Match score** — 0–100 fit score with textual reasons (LLM or heuristic).
