"""Re-run job discovery + matching without the full profile pipeline."""

import logging
import uuid
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.nodes.analyze import analyze_node
from app.agents.nodes.discover import discover_node
from app.agents.nodes.discover import match_node
from app.db.models import Candidate, JobMatch, Profile, Report, ResumeVersion, Run
from app.schemas import loads_json
from app.services.run_service import event_bus, persist_job_matches, update_run_status

logger = logging.getLogger(__name__)


async def load_candidate_job_context(
    db: AsyncSession,
    candidate_id: str,
    *,
    keywords: str | None = None,
    location: str | None = None,
) -> dict[str, Any]:
    candidate = await db.get(Candidate, candidate_id)
    profile_row = await db.execute(select(Profile).where(Profile.candidate_id == candidate_id))
    profile = profile_row.scalar_one_or_none()
    parsed_profile = loads_json(profile.parsed_json, {}) if profile else {}

    report_row = await db.execute(
        select(Report)
        .where(Report.candidate_id == candidate_id)
        .order_by(Report.created_at.desc())
    )
    report = report_row.scalars().first()
    role_priorities = loads_json(report.role_priorities_json, []) if report else []

    resume_row = await db.execute(
        select(ResumeVersion)
        .where(ResumeVersion.candidate_id == candidate_id)
        .order_by(ResumeVersion.version_no.desc())
    )
    latest_resume = resume_row.scalars().first()
    resume_md = (
        latest_resume.content_md
        if latest_resume
        else parsed_profile.get("resume_text", "")
    )

    kw = (keywords if keywords is not None else (candidate.job_keywords if candidate else "")) or ""
    loc = (location if location is not None else (candidate.job_location if candidate else "")) or ""

    return {
        "candidate_id": candidate_id,
        "parsed_profile": parsed_profile,
        "role_priorities": role_priorities,
        "current_resume_md": resume_md,
        "job_preferences": {
            "keywords": kw,
            "location": loc or "India",
        },
        "report": {
            "strengths": loads_json(report.strengths, []) if report else [],
            "weaknesses": loads_json(report.weaknesses, []) if report else [],
        }
        if report
        else {},
    }


async def execute_job_research(
    db: AsyncSession,
    run: Run,
    *,
    keywords: str | None = None,
    location: str | None = None,
) -> int:
    """
    Discover jobs from live providers, score matches, replace stored matches.
    Returns number of matches saved.
    """
    candidate_id = run.candidate_id
    await update_run_status(db, run, "running", current_node="discover")
    await db.commit()
    await event_bus.publish(
        run.id,
        {"type": "started", "node": "discover", "status": "job_search"},
    )

    try:
        if keywords is not None or location is not None:
            candidate = await db.get(Candidate, candidate_id)
            if candidate:
                if keywords is not None:
                    candidate.job_keywords = keywords
                if location is not None:
                    candidate.job_location = location
                await db.flush()

        state = await load_candidate_job_context(
            db, candidate_id, keywords=keywords, location=location
        )
        if not state["role_priorities"] and not state["parsed_profile"]:
            raise ValueError(
                "Complete profile intake and generate a report before searching for jobs."
            )

        state = await analyze_node(state)
        await event_bus.publish(
            run.id, {"type": "node_completed", "node": "analyze", "status": "running"}
        )

        state = await discover_node(state)
        job_count = len(state.get("jobs", []))
        await event_bus.publish(
            run.id,
            {
                "type": "node_completed",
                "node": "discover",
                "status": "running",
                "jobs_found": job_count,
            },
        )

        await update_run_status(db, run, "running", current_node="match")
        await db.commit()

        state = await match_node(state)
        matches = state.get("job_matches", [])

        await db.execute(delete(JobMatch).where(JobMatch.candidate_id == candidate_id))
        await persist_job_matches(db, candidate_id, matches)

        await update_run_status(db, run, "completed", current_node="match")
        await db.commit()
        await event_bus.publish(
            run.id,
            {"type": "completed", "status": "completed", "matches": len(matches)},
        )
        return len(matches)

    except Exception as exc:
        logger.exception("Job research failed for candidate %s", candidate_id)
        await update_run_status(db, run, "failed", error=str(exc))
        await db.commit()
        await event_bus.publish(run.id, {"type": "error", "message": str(exc)})
        raise


async def create_job_research_run(db: AsyncSession, candidate_id: str) -> Run:
    run = Run(
        candidate_id=candidate_id,
        status="pending",
        current_node="discover",
        checkpoint_thread_id=str(uuid.uuid4()),
    )
    db.add(run)
    await db.flush()
    return run
