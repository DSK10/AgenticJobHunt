from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine.url import URL, make_url

# backend/app/core/config.py -> parents[2] == backend/
BACKEND_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_ROOT.parent
DATA_DIR = BACKEND_ROOT / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(BACKEND_ROOT / ".env"), str(PROJECT_ROOT / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = ""
    # Profile + resume analysis pipeline (analyze, strategize, improve)
    openai_model_profile: str = "gpt-5.4"
    openai_model_job_match: str = "gpt-4o-mini"
    database_url: str = f"sqlite+aiosqlite:///{(DATA_DIR / 'agentic_jobhunt.db').as_posix()}"
    checkpoint_db_path: str = str(DATA_DIR / "checkpoints.db")
    upload_dir: str = str(DATA_DIR / "uploads")
    cors_origins: str = "http://localhost:3000"
    github_token: str = ""
    # Job discovery (see docs/job-api-providers.md)
    job_market: str = "india"
    # google_jobs = SerpAPI only; all = google_jobs + meetfrank + adzuna + jsearch
    job_search_sources: str = "google_jobs"
    enable_mock_jobs: bool = False
    adzuna_country: str = "in"
    serpapi_key: str = ""
    jsearch_api_key: str = ""
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    jobdatalake_api_key: str = ""

    @field_validator("database_url", "checkpoint_db_path", "upload_dir", mode="before")
    @classmethod
    def resolve_relative_paths(cls, value: str) -> str:
        if not value:
            return value
        if value.startswith("sqlite"):
            return value
        path = Path(value)
        if not path.is_absolute():
            # ./data/foo -> backend/data/foo regardless of cwd
            cleaned = value.removeprefix("./")
            path = BACKEND_ROOT / cleaned
        return str(path)

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def ensure_directories(self) -> None:
        """Create all data directories before SQLite opens any files."""
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        Path(self.upload_dir).mkdir(parents=True, exist_ok=True)
        Path(self.checkpoint_db_path).parent.mkdir(parents=True, exist_ok=True)
        self.resolved_database_url  # also ensures DB parent dir exists

    @property
    def upload_path(self) -> Path:
        path = Path(self.upload_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def data_dir(self) -> Path:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        return DATA_DIR

    @property
    def resolved_database_url(self) -> str:
        url = make_url(self.database_url)
        if url.drivername.startswith("sqlite"):
            db_path = url.database
            if db_path and db_path != ":memory:":
                path = Path(db_path)
                if not path.is_absolute():
                    path = (BACKEND_ROOT / path).resolve()
                path.parent.mkdir(parents=True, exist_ok=True)
                return str(
                    URL.create(
                        drivername=url.drivername,
                        database=str(path),
                    )
                )
        return self.database_url

    @property
    def resolved_checkpoint_db_path(self) -> str:
        path = Path(self.checkpoint_db_path)
        if not path.is_absolute():
            path = (BACKEND_ROOT / path).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        return str(path)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
