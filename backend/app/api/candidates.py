import asyncio
import json
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import Candidate, Job, JobMatch, Profile, Report, ResumeVersion, Run
from app.db.session import get_db
from app.schemas import (
    CandidateCreate,
    CandidateResponse,
    JobListing,
    JobMatchResponse,
    JobResearchRequest,
    JobSearchPreferences,
    ResumeVersionResponse,
    RunCreate,
    RunResponse,
    dumps_json,
    loads_json,
)
from app.core.tasks import spawn_job_research, spawn_profile_analysis
from app.services.candidate_delete import delete_candidate
from app.services.job_search_service import create_job_research_run
from app.services.profile_inputs import build_raw_inputs, profile_sources_summary
from app.services.resume_sanitize import sanitize_resume_markdown

router = APIRouter(prefix="/candidates", tags=["candidates"])


def _candidate_response(candidate: Candidate) -> CandidateResponse:
    return CandidateResponse(
        id=candidate.id,
        name=candidate.name,
        email=candidate.email,
        job_keywords=getattr(candidate, "job_keywords", "") or "",
        job_location=getattr(candidate, "job_location", "") or "",
        created_at=candidate.created_at.isoformat(),
    )


@router.post("", response_model=CandidateResponse)
async def create_candidate(payload: CandidateCreate, db: AsyncSession = Depends(get_db)):
    candidate = Candidate(name=payload.name, email=payload.email)
    db.add(candidate)
    await db.flush()
    return _candidate_response(candidate)


@router.get("", response_model=list[CandidateResponse])
async def list_candidates(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Candidate).order_by(Candidate.created_at.desc()))
    candidates = result.scalars().all()
    return [_candidate_response(c) for c in candidates]


@router.get("/{candidate_id}", response_model=CandidateResponse)
async def get_candidate(candidate_id: str, db: AsyncSession = Depends(get_db)):
    candidate = await db.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return _candidate_response(candidate)


@router.patch("/{candidate_id}/job-preferences", response_model=CandidateResponse)
async def update_job_preferences(
    candidate_id: str,
    prefs: JobSearchPreferences,
    db: AsyncSession = Depends(get_db),
):
    candidate = await db.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    candidate.job_keywords = prefs.keywords.strip()
    candidate.job_location = prefs.location.strip()
    await db.flush()
    return _candidate_response(candidate)


@router.delete("/{candidate_id}")
async def remove_candidate(candidate_id: str, db: AsyncSession = Depends(get_db)):
    """Delete candidate and all related records (reports, runs, matches, uploads)."""
    candidate = await db.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    await delete_candidate(db, candidate_id)
    return {"deleted": True, "candidate_id": candidate_id}


@router.post("/{candidate_id}/intake")
async def intake(
    candidate_id: str,
    resume: UploadFile = File(...),
    linkedin_url: str = Form(""),
    linkedin_paste: str = Form(""),
    github_url: str = Form(""),
    portfolio_url: str = Form(""),
    db: AsyncSession = Depends(get_db),
):
    candidate = await db.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    settings = get_settings()
    resume_bytes = await resume.read()
    upload_path = settings.upload_path / candidate_id / resume.filename
    upload_path.parent.mkdir(parents=True, exist_ok=True)
    upload_path.write_bytes(resume_bytes)

    run = Run(
        candidate_id=candidate_id,
        status="pending",
        checkpoint_thread_id=str(uuid.uuid4()),
    )
    db.add(run)
    await db.flush()

    initial_state = {
        "candidate_id": candidate_id,
        "run_id": run.id,
        "raw_inputs": {
            "resume_bytes": resume_bytes,
            "resume_filename": resume.filename,
            "resume_path": str(upload_path),
            "linkedin_url": linkedin_url,
            "linkedin_paste": linkedin_paste,
            "github_url": github_url,
            "portfolio_url": portfolio_url,
        },
        "resume_versions": [],
        "status": "pending",
    }

    # Commit run before spawning so the background task can load it immediately
    await db.commit()

    spawn_profile_analysis(run.id, initial_state)

    return {"run_id": run.id, "candidate_id": candidate_id, "status": "started"}


@router.get("/{candidate_id}/profile-sources")
async def get_profile_sources(candidate_id: str, db: AsyncSession = Depends(get_db)):
    """Return what profile data is already stored (for supplement / re-analyze UI)."""
    candidate = await db.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    result = await db.execute(select(Profile).where(Profile.candidate_id == candidate_id))
    profile = result.scalar_one_or_none()
    stored = loads_json(profile.parsed_json, {}) if profile else {}

    return profile_sources_summary(stored)


@router.post("/{candidate_id}/reanalyze")
async def reanalyze_profile(
    candidate_id: str,
    linkedin_url: str = Form(""),
    linkedin_paste: str = Form(""),
    github_url: str = Form(""),
    portfolio_url: str = Form(""),
    resume: UploadFile | None = File(None),
    db: AsyncSession = Depends(get_db),
):
    """
    Supplement LinkedIn / GitHub / portfolio (and optional new resume) and re-run
    analysis from ingest through report (stops at HITL Gate 1).
    """
    candidate = await db.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    result = await db.execute(select(Profile).where(Profile.candidate_id == candidate_id))
    profile = result.scalar_one_or_none()
    stored = loads_json(profile.parsed_json, {}) if profile else {}

    resume_bytes = None
    resume_filename = None
    resume_path = None
    if resume and resume.filename:
        settings = get_settings()
        resume_bytes = await resume.read()
        resume_filename = resume.filename
        upload_path = settings.upload_path / candidate_id / resume.filename
        upload_path.parent.mkdir(parents=True, exist_ok=True)
        upload_path.write_bytes(resume_bytes)
        resume_path = str(upload_path)

    try:
        raw_inputs = build_raw_inputs(
            candidate_id,
            linkedin_url=linkedin_url,
            linkedin_paste=linkedin_paste,
            github_url=github_url,
            portfolio_url=portfolio_url,
            resume_bytes=resume_bytes,
            resume_filename=resume_filename,
            resume_path=resume_path,
            stored_parsed=stored,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    run = Run(
        candidate_id=candidate_id,
        status="pending",
        checkpoint_thread_id=str(uuid.uuid4()),
    )
    db.add(run)
    await db.flush()

    initial_state = {
        "candidate_id": candidate_id,
        "run_id": run.id,
        "raw_inputs": raw_inputs,
        "resume_versions": [],
        "status": "pending",
    }

    await db.commit()
    spawn_profile_analysis(run.id, initial_state)

    return {
        "run_id": run.id,
        "candidate_id": candidate_id,
        "status": "reanalysis_started",
        "message": "Profile re-analysis started. Refresh when the report updates.",
    }


@router.get("/{candidate_id}/report")
async def get_report(candidate_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Report).where(Report.candidate_id == candidate_id).order_by(Report.created_at.desc())
    )
    report = result.scalars().first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return {
        "id": report.id,
        "candidate_id": candidate_id,
        "strengths": loads_json(report.strengths, []),
        "weaknesses": loads_json(report.weaknesses, []),
        "role_priorities": loads_json(report.role_priorities_json, []),
        "recommendations": loads_json(report.recommendations, []),
        "raw_md": report.raw_md,
        "created_at": report.created_at.isoformat(),
    }


@router.get("/{candidate_id}/resume-versions", response_model=list[ResumeVersionResponse])
async def get_resume_versions(candidate_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ResumeVersion)
        .where(ResumeVersion.candidate_id == candidate_id)
        .order_by(ResumeVersion.version_no)
    )
    versions = result.scalars().all()
    return [
        ResumeVersionResponse(
            id=v.id,
            version_no=v.version_no,
            content_md=sanitize_resume_markdown(v.content_md),
            diff_from_prev=v.diff_from_prev,
            accepted=v.accepted,
            created_at=v.created_at.isoformat(),
        )
        for v in versions
    ]


@router.post("/{candidate_id}/research-jobs")
async def research_jobs(
    candidate_id: str,
    body: JobResearchRequest | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Re-run live job discovery and matching for this candidate."""
    candidate = await db.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    report_row = await db.execute(
        select(Report).where(Report.candidate_id == candidate_id).limit(1)
    )
    if not report_row.scalar_one_or_none():
        raise HTTPException(
            status_code=400,
            detail="Generate a profile report first (complete intake and analysis).",
        )

    active = await db.execute(
        select(Run)
        .where(Run.candidate_id == candidate_id, Run.status.in_(("pending", "running")))
        .order_by(Run.created_at.desc())
    )
    if active.scalars().first():
        raise HTTPException(
            status_code=409,
            detail="A run is already in progress. Wait for it to finish.",
        )

    if body:
        if body.keywords is not None:
            candidate.job_keywords = body.keywords.strip()
        if body.location is not None:
            candidate.job_location = body.location.strip()

    run = await create_job_research_run(db, candidate_id)
    await db.commit()
    spawn_job_research(
        run.id,
        keywords=body.keywords if body else None,
        location=body.location if body else None,
    )

    return {
        "run_id": run.id,
        "candidate_id": candidate_id,
        "status": "job_search_started",
        "message": "Job search started on Google Jobs. Refresh in a minute.",
        "keywords": candidate.job_keywords,
        "location": candidate.job_location or "India",
    }


@router.get("/{candidate_id}/jobs", response_model=list[JobMatchResponse])
async def get_jobs(candidate_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(JobMatch, Job)
        .join(Job, JobMatch.job_id == Job.id)
        .where(JobMatch.candidate_id == candidate_id)
        .order_by(JobMatch.score.desc())
    )
    rows = result.all()
    return [
        JobMatchResponse(
            id=match.id,
            score=match.score,
            reasons=loads_json(match.reasons_json, []),
            job=JobListing(
                source=job.source,
                external_id=job.external_id,
                title=job.title,
                company=job.company,
                location=job.location,
                url=job.url,
                description=job.description,
            ),
            computed_at=match.computed_at.isoformat(),
        )
        for match, job in rows
    ]


@router.get("/{candidate_id}/runs", response_model=list[RunResponse])
async def get_candidate_runs(candidate_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Run).where(Run.candidate_id == candidate_id).order_by(Run.created_at.desc())
    )
    runs = result.scalars().all()
    return [
        RunResponse(
            id=r.id,
            candidate_id=r.candidate_id,
            status=r.status,
            current_node=r.current_node,
            checkpoint_thread_id=r.checkpoint_thread_id,
            created_at=r.created_at.isoformat(),
            error_message=r.error_message,
        )
        for r in runs
    ]
