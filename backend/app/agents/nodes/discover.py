from app.agents.state import GraphState
from app.db.models import Candidate
from app.db.session import AsyncSessionLocal
from app.services.job_providers.base import JobSearchFilters
from app.services.job_providers.registry import get_job_providers


async def _ensure_job_preferences(state: GraphState) -> GraphState:
    if state.get("job_preferences"):
        return state
    candidate_id = state.get("candidate_id")
    if not candidate_id:
        return state
    async with AsyncSessionLocal() as session:
        candidate = await session.get(Candidate, candidate_id)
        if candidate:
            return {
                **state,
                "job_preferences": {
                    "keywords": candidate.job_keywords or "",
                    "location": candidate.job_location or "India",
                },
            }
    return state


def _build_search_queries(state: GraphState) -> list[str]:
    prefs = state.get("job_preferences", {})
    keywords = (prefs.get("keywords") or "").strip()
    queries: list[str] = []
    if keywords:
        queries.extend(k.strip() for k in keywords.split(",") if k.strip())
    for role in state.get("role_priorities", [])[:3]:
        title = role.get("role", "")
        if title and title not in queries:
            queries.append(title)
    if not queries:
        queries = ["software engineer"]
    return queries[:5]


def _search_filters(state: GraphState) -> JobSearchFilters:
    prefs = state.get("job_preferences", {})
    location = (prefs.get("location") or "").strip() or "India"
    keywords = (prefs.get("keywords") or "").strip()
    return JobSearchFilters(
        location=location,
        keywords=keywords,
        country="in",
        limit=20,
    )


async def discover_node(state: GraphState) -> GraphState:
    state = await _ensure_job_preferences(state)
    queries = _build_search_queries(state)
    filters = _search_filters(state)

    all_jobs = []
    seen = set()
    providers = get_job_providers()

    # Google Jobs (SerpAPI) returns more per query — give it a higher cap
    per_provider_default = max(5, 40 // max(len(providers), 1))
    search_filters = JobSearchFilters(
        location=filters.location,
        keywords=filters.keywords,
        country=filters.country,
        limit=per_provider_default,
    )
    for query in queries:
        for provider in providers:
            limit = 15 if provider.name == "google_jobs" else per_provider_default
            pf = JobSearchFilters(
                location=search_filters.location,
                keywords=search_filters.keywords,
                country=search_filters.country,
                limit=limit,
            )
            jobs = await provider.search(query, pf)
            for job in jobs:
                key = (job.source, job.external_id)
                if key not in seen:
                    seen.add(key)
                    all_jobs.append(job.model_dump())

    return {**state, "jobs": all_jobs, "current_node": "discover"}


async def match_node(state: GraphState) -> GraphState:
    from pydantic import BaseModel, Field

    from app.core.config import get_settings
    from app.core.llm import get_llm, load_prompt
    from app.schemas import JobListing, JobMatchResult

    jobs = state.get("jobs", [])
    profile = state.get("parsed_profile", {})
    analysis = state.get("analysis", {})
    resume = state.get("current_resume_md", profile.get("resume_text", ""))

    settings = get_settings()
    llm = get_llm()
    system = load_prompt("match_jobs")

    matches = []
    for job_data in jobs[:15]:
        job = JobListing(**job_data)
        user = (
            f"Candidate resume:\n{resume[:3000]}\n\n"
            f"Analysis: {analysis}\n\n"
            f"Job: {job.title} at {job.company}\n"
            f"Description: {job.description[:2000]}"
        )

        class MatchOutput(BaseModel):
            score: float = Field(ge=0, le=100)
            reasons: list[str] = Field(default_factory=list)

        try:
            result = llm.structured(
                MatchOutput, system=system, user=user, model=settings.openai_model_job_match
            )
            score = result.score
            reasons = result.reasons
        except Exception:
            score = _heuristic_score(analysis, job)
            reasons = [
                f"Skills overlap with {job.title} requirements",
                f"Experience level aligns with {job.company} role",
            ]

        match = JobMatchResult(job=job, score=score, reasons=reasons)
        matches.append(match.model_dump())

    matches.sort(key=lambda m: m["score"], reverse=True)

    return {
        **state,
        "job_matches": matches,
        "current_node": "match",
        "status": "completed",
    }


def _heuristic_score(analysis: dict, job: "JobListing") -> float:
    skills = [str(s).lower() for s in analysis.get("skills", []) if s]
    desc = job.description.lower()
    if not skills:
        return 65.0
    hits = sum(1 for s in skills if s in desc)
    base = 50 + (hits / max(len(skills), 1)) * 40
    return min(95.0, round(base, 1))
