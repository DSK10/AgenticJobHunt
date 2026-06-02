"""Delete a candidate and all related data."""

import shutil
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import Candidate, JobMatch, Profile, Report, ResumeVersion, Run


async def delete_candidate(db: AsyncSession, candidate_id: str) -> None:
    candidate = await db.get(Candidate, candidate_id)
    if not candidate:
        return

    await db.execute(delete(JobMatch).where(JobMatch.candidate_id == candidate_id))
    await db.execute(delete(Run).where(Run.candidate_id == candidate_id))
    await db.execute(delete(Report).where(Report.candidate_id == candidate_id))
    await db.execute(delete(ResumeVersion).where(ResumeVersion.candidate_id == candidate_id))
    await db.execute(delete(Profile).where(Profile.candidate_id == candidate_id))
    await db.delete(candidate)

    settings = get_settings()
    upload_dir = Path(settings.upload_path) / candidate_id
    if upload_dir.exists():
        shutil.rmtree(upload_dir, ignore_errors=True)

    await db.flush()
