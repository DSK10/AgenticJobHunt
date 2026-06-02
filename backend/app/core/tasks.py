"""Background run execution via asyncio.create_task (reliable for async coroutines)."""

import asyncio
import logging
from typing import Any

from app.db.models import Run
from app.db.session import AsyncSessionLocal
from app.services.job_search_service import execute_job_research
from app.services.run_service import execute_run_until_interrupt

logger = logging.getLogger(__name__)

# Prevent tasks from being garbage-collected before completion
_background_tasks: set[asyncio.Task] = set()


def spawn_profile_analysis(run_id: str, initial_state: dict[str, Any]) -> None:
    """Schedule the LangGraph pipeline on the running event loop."""

    async def _run() -> None:
        try:
            async with AsyncSessionLocal() as session:
                db_run = await session.get(Run, run_id)
                if not db_run:
                    logger.error("Run %s not found when starting pipeline", run_id)
                    return
                db_run.status = "running"
                db_run.current_node = "starting"
                await session.commit()

            async with AsyncSessionLocal() as session:
                db_run = await session.get(Run, run_id)
                if db_run:
                    await execute_run_until_interrupt(session, db_run, initial_state)
                    await session.commit()
        except Exception:
            logger.exception("Profile analysis failed for run_id=%s", run_id)
            try:
                async with AsyncSessionLocal() as session:
                    db_run = await session.get(Run, run_id)
                    if db_run and db_run.status in ("pending", "running", "starting"):
                        db_run.status = "failed"
                        db_run.error_message = (
                            "Agent pipeline failed. Check server logs and retry intake."
                        )
                        await session.commit()
            except Exception:
                logger.exception("Failed to mark run %s as failed", run_id)

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        logger.error("No running event loop; cannot start run %s", run_id)
        return

    task = loop.create_task(_run(), name=f"profile-analysis-{run_id}")
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)


def spawn_resume_decision(run_id: str, gate: int, decision: dict[str, Any]) -> None:
    """Resume graph after HITL gate decision."""

    async def _run() -> None:
        from app.services.run_service import resume_run_with_decision

        try:
            async with AsyncSessionLocal() as session:
                db_run = await session.get(Run, run_id)
                if db_run:
                    await resume_run_with_decision(session, db_run, gate, decision)
                    await session.commit()
        except Exception:
            logger.exception("Resume decision failed for run_id=%s gate=%s", run_id, gate)

    loop = asyncio.get_running_loop()
    task = loop.create_task(_run(), name=f"resume-decision-{run_id}")
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)


def spawn_job_research(
    run_id: str,
    *,
    keywords: str | None = None,
    location: str | None = None,
) -> None:
    """Re-run discover + match for an existing candidate."""

    async def _run() -> None:
        try:
            async with AsyncSessionLocal() as session:
                db_run = await session.get(Run, run_id)
                if not db_run:
                    logger.error("Run %s not found for job research", run_id)
                    return
                await execute_job_research(
                    session,
                    db_run,
                    keywords=keywords,
                    location=location,
                )
                await session.commit()
        except Exception:
            logger.exception("Job research failed for run_id=%s", run_id)

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        logger.error("No running event loop; cannot start job research %s", run_id)
        return

    task = loop.create_task(_run(), name=f"job-research-{run_id}")
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)
