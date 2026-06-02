import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from app.db.models import Run
from app.db.session import get_db
from app.schemas import RunCreate, RunDecision, RunResponse
from app.core.tasks import spawn_resume_decision
from app.services.run_service import event_bus

router = APIRouter(prefix="/runs", tags=["runs"])


@router.post("", response_model=RunResponse)
async def start_run(payload: RunCreate, db: AsyncSession = Depends(get_db)):
    """Start a run if not already started via intake."""
    from sqlalchemy import select

    result = await db.execute(
        select(Run).where(Run.candidate_id == payload.candidate_id).order_by(Run.created_at.desc())
    )
    run = result.scalars().first()
    if not run:
        raise HTTPException(status_code=404, detail="No run found. Submit intake first.")
    return RunResponse(
        id=run.id,
        candidate_id=run.candidate_id,
        status=run.status,
        current_node=run.current_node,
        checkpoint_thread_id=run.checkpoint_thread_id,
        created_at=run.created_at.isoformat(),
        error_message=run.error_message,
    )


@router.get("/{run_id}", response_model=RunResponse)
async def get_run(run_id: str, db: AsyncSession = Depends(get_db)):
    run = await db.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunResponse(
        id=run.id,
        candidate_id=run.candidate_id,
        status=run.status,
        current_node=run.current_node,
        checkpoint_thread_id=run.checkpoint_thread_id,
        created_at=run.created_at.isoformat(),
        error_message=run.error_message,
    )


@router.get("/{run_id}/stream")
async def stream_run(run_id: str, db: AsyncSession = Depends(get_db)):
    run = await db.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    async def event_generator():
        queue = event_bus.subscribe(run_id)
        try:
            yield {
                "event": "status",
                "data": json.dumps(
                    {
                        "type": "connected",
                        "run_id": run_id,
                        "status": run.status,
                        "current_node": run.current_node,
                    }
                ),
            }
            # Replay events that fired before the client connected
            for past in event_bus.get_history(run_id):
                yield {"event": "progress", "data": json.dumps(past)}

            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=30.0)
                    yield {"event": "progress", "data": json.dumps(event)}
                    if event.get("type") in ("completed", "error"):
                        break
                except asyncio.TimeoutError:
                    yield {"event": "ping", "data": json.dumps({"type": "ping"})}
        finally:
            event_bus.unsubscribe(run_id, queue)

    return EventSourceResponse(event_generator())


@router.post("/{run_id}/decisions")
async def submit_decision(
    run_id: str,
    decision: RunDecision,
    db: AsyncSession = Depends(get_db),
):
    run = await db.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    expected_status = f"awaiting_gate{decision.gate}"
    if run.status not in (expected_status, "awaiting_decision"):
        # Allow resume if graph is waiting
        pass

    decision_payload = decision.model_dump(exclude={"gate"}, exclude_none=True)

    spawn_resume_decision(run_id, decision.gate, decision_payload)

    return {"run_id": run_id, "gate": decision.gate, "status": "decision_submitted"}
