from collections.abc import AsyncGenerator

from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.db.models import Base

settings = get_settings()

engine = create_async_engine(settings.resolved_database_url, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

_CANDIDATE_JOB_COLUMNS = (
    ("job_keywords", "VARCHAR(512) DEFAULT ''"),
    ("job_location", "VARCHAR(255) DEFAULT ''"),
)


def _migrate_candidate_job_columns(sync_conn) -> None:
    insp = inspect(sync_conn)
    if "candidates" not in insp.get_table_names():
        return
    existing = {col["name"] for col in insp.get_columns("candidates")}
    for name, col_type in _CANDIDATE_JOB_COLUMNS:
        if name not in existing:
            sync_conn.execute(text(f"ALTER TABLE candidates ADD COLUMN {name} {col_type}"))


async def init_db() -> None:
    settings.ensure_directories()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_migrate_candidate_job_columns)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
