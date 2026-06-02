import asyncio
import json
from collections import defaultdict
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from langgraph.types import Command

from app.agents.graph import get_compiled_graph
from app.db.models import Job, JobMatch, Profile, Report, ResumeVersion, Run
from app.schemas import dumps_json, loads_json


class RunEventBus:
    """In-memory pub/sub for run progress events (SSE) with replay buffer."""

    def __init__(self, max_history: int = 100) -> None:
        self._subscribers: dict[str, list[asyncio.Queue]] = defaultdict(list)
        self._history: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self._max_history = max_history

    def subscribe(self, run_id: str) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue()
        self._subscribers[run_id].append(queue)
        return queue

    def unsubscribe(self, run_id: str, queue: asyncio.Queue) -> None:
        if run_id in self._subscribers:
            self._subscribers[run_id] = [q for q in self._subscribers[run_id] if q is not queue]

    def get_history(self, run_id: str) -> list[dict[str, Any]]:
        return list(self._history.get(run_id, []))

    async def publish(self, run_id: str, event: dict[str, Any]) -> None:
        history = self._history[run_id]
        history.append(event)
        if len(history) > self._max_history:
            del history[: len(history) - self._max_history]

        for queue in self._subscribers.get(run_id, []):
            await queue.put(event)


event_bus = RunEventBus()


def _iter_node_updates(event: Any):
    """Yield (node_name, state_patch) from LangGraph stream chunks; skip __interrupt__ etc."""
    if not isinstance(event, dict):
        return
    for node_name, node_output in event.items():
        if node_name.startswith("__"):
            continue
        if not isinstance(node_output, dict):
            continue
        yield node_name, node_output


async def _apply_node_update(
    db: AsyncSession,
    run: Run,
    node_name: str,
    node_output: dict[str, Any],
    final_state: dict[str, Any],
) -> dict[str, Any]:
    final_state = {**final_state, **node_output}
    await update_run_status(db, run, "running", current_node=node_name)
    await db.commit()
    await event_bus.publish(
        run.id,
        {
            "type": "node_completed",
            "node": node_name,
            "status": node_output.get("status", "running"),
        },
    )

    if node_output.get("parsed_profile"):
        await persist_profile(db, run.candidate_id, node_output["parsed_profile"])
    if node_output.get("report"):
        await persist_report(db, run.candidate_id, node_output["report"])
    if node_output.get("resume_versions"):
        await persist_resume_versions(db, run.candidate_id, node_output["resume_versions"])
    if node_output.get("job_matches"):
        await persist_job_matches(db, run.candidate_id, node_output["job_matches"])
    await db.commit()
    return final_state


async def _finalize_run_after_stream(
    db: AsyncSession,
    run: Run,
    graph,
    config: dict,
) -> None:
    snapshot = await graph.aget_state(config)
    if snapshot.next:
        next_nodes = list(snapshot.next)
        gate = 1 if "gate1" in next_nodes else 2 if "gate2" in next_nodes else 0
        status = f"awaiting_gate{gate}" if gate else "completed"
        await update_run_status(
            db, run, status, current_node=next_nodes[0] if next_nodes else "end"
        )
        await db.commit()
        await event_bus.publish(
            run.id,
            {"type": "awaiting_decision", "gate": gate, "next_nodes": next_nodes},
        )
    else:
        await update_run_status(db, run, "completed", current_node="end")
        await db.commit()
        await event_bus.publish(run.id, {"type": "completed", "run_id": run.id})


async def persist_profile(db: AsyncSession, candidate_id: str, parsed_profile: dict) -> None:
    result = await db.execute(select(Profile).where(Profile.candidate_id == candidate_id))
    profile = result.scalar_one_or_none()
    if profile:
        profile.parsed_json = dumps_json(parsed_profile)
    else:
        profile = Profile(candidate_id=candidate_id, parsed_json=dumps_json(parsed_profile))
        db.add(profile)
    await db.flush()


async def persist_report(db: AsyncSession, candidate_id: str, report: dict) -> None:
    db_report = Report(
        candidate_id=candidate_id,
        strengths=dumps_json(report.get("strengths", [])),
        weaknesses=dumps_json(report.get("weaknesses", [])),
        role_priorities_json=dumps_json(report.get("role_priorities", [])),
        recommendations=dumps_json(report.get("recommendations", [])),
        raw_md=report.get("raw_md", ""),
    )
    db.add(db_report)
    await db.flush()


async def persist_resume_versions(
    db: AsyncSession, candidate_id: str, versions: list[dict]
) -> None:
    result = await db.execute(
        select(ResumeVersion).where(ResumeVersion.candidate_id == candidate_id)
    )
    existing = {v.version_no: v for v in result.scalars().all()}

    for v in versions:
        if v["version_no"] not in existing:
            db.add(
                ResumeVersion(
                    candidate_id=candidate_id,
                    version_no=v["version_no"],
                    content_md=v.get("content_md", ""),
                    diff_from_prev=v.get("diff_from_prev"),
                    accepted=v.get("accepted", False),
                )
            )
        else:
            row = existing[v["version_no"]]
            row.content_md = v.get("content_md", row.content_md)
            row.diff_from_prev = v.get("diff_from_prev", row.diff_from_prev)
            row.accepted = v.get("accepted", row.accepted)
    await db.flush()


async def persist_job_matches(
    db: AsyncSession, candidate_id: str, matches: list[dict]
) -> None:
    for m in matches:
        job_data = m.get("job", {})
        result = await db.execute(
            select(Job).where(
                Job.source == job_data.get("source"),
                Job.external_id == job_data.get("external_id"),
            )
        )
        job = result.scalar_one_or_none()
        if not job:
            job = Job(
                source=job_data.get("source", "unknown"),
                external_id=job_data.get("external_id", ""),
                title=job_data.get("title", ""),
                company=job_data.get("company", ""),
                location=job_data.get("location", ""),
                url=job_data.get("url", ""),
                description=job_data.get("description", ""),
            )
            db.add(job)
            await db.flush()

        db.add(
            JobMatch(
                candidate_id=candidate_id,
                job_id=job.id,
                score=m.get("score", 0),
                reasons_json=dumps_json(m.get("reasons", [])),
            )
        )
    await db.flush()


async def update_run_status(
    db: AsyncSession,
    run: Run,
    status: str,
    current_node: str | None = None,
    error: str | None = None,
) -> None:
    run.status = status
    if current_node is not None:
        run.current_node = current_node
    if error is not None:
        run.error_message = error
    await db.flush()


async def execute_run_until_interrupt(
    db: AsyncSession,
    run: Run,
    initial_state: dict[str, Any],
) -> dict[str, Any]:
    graph = await get_compiled_graph()
    config = {"configurable": {"thread_id": run.checkpoint_thread_id}}

    await update_run_status(db, run, "running", current_node="pipeline")
    await db.commit()
    await event_bus.publish(
        run.id,
        {"type": "started", "run_id": run.id, "status": "running", "node": "pipeline"},
    )

    final_state = initial_state
    try:
        async for event in graph.astream(initial_state, config=config, stream_mode="updates"):
            if isinstance(event, dict) and "__interrupt__" in event:
                await event_bus.publish(
                    run.id,
                    {"type": "interrupted", "status": "awaiting_decision"},
                )
            for node_name, node_output in _iter_node_updates(event):
                final_state = await _apply_node_update(
                    db, run, node_name, node_output, final_state
                )

        await _finalize_run_after_stream(db, run, graph, config)
        return final_state

    except Exception as exc:
        await update_run_status(db, run, "failed", error=str(exc))
        await db.commit()
        await event_bus.publish(run.id, {"type": "error", "message": str(exc)})
        raise


async def resume_run_with_decision(
    db: AsyncSession,
    run: Run,
    gate: int,
    decision: dict[str, Any],
) -> dict[str, Any]:
    graph = await get_compiled_graph()
    config = {"configurable": {"thread_id": run.checkpoint_thread_id}}

    resume_value = decision
    if gate == 1:
        resume_value = {
            "approve_improve": decision.get("approve_improve", False),
            "approve_hunt": decision.get("approve_hunt", False),
        }
    elif gate == 2:
        resume_value = {
            "accept_version": decision.get("accept_version", False),
            "request_changes": decision.get("request_changes", False),
            "proceed_to_hunt": decision.get("proceed_to_hunt", False),
            "feedback": decision.get("feedback", ""),
        }
        if decision.get("accept_version"):
            snapshot = await graph.aget_state(config)
            versions = snapshot.values.get("resume_versions", [])
            if versions:
                versions[-1]["accepted"] = True
                await persist_resume_versions(db, run.candidate_id, versions)

    await event_bus.publish(run.id, {"type": "decision_received", "gate": gate})

    final_state: dict[str, Any] = {}
    async for event in graph.astream(Command(resume=resume_value), config=config, stream_mode="updates"):
        if isinstance(event, dict) and "__interrupt__" in event:
            await event_bus.publish(
                run.id,
                {"type": "interrupted", "status": "awaiting_decision"},
            )
        for node_name, node_output in _iter_node_updates(event):
            final_state = await _apply_node_update(
                db, run, node_name, node_output, final_state
            )

    await _finalize_run_after_stream(db, run, graph, config)
    return final_state
