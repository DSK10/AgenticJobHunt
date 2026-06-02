"""Register job providers: Google Jobs (SerpAPI) default when key is set."""

from app.core.config import get_settings
from app.services.job_providers.adzuna import AdzunaProvider
from app.services.job_providers.arbeitnow import ArbeitnowProvider
from app.services.job_providers.base import JobProvider
from app.services.job_providers.google_jobs import GoogleJobsProvider
from app.services.job_providers.india import (
    IndiaAdzunaProvider,
    IndiaGoogleJobsProvider,
    IndiaJSearchProvider,
    IndiaMeetFrankProvider,
)
from app.services.job_providers.jobdatalake import JobDataLakeProvider
from app.services.job_providers.jsearch import JSearchProvider
from app.services.job_providers.meetfrank import MeetFrankProvider
from app.services.job_providers.mock import MockJobProvider
from app.services.job_providers.remoteok import RemoteOKProvider
from app.services.job_providers.remotive import RemotiveProvider


def _india_providers() -> list[JobProvider]:
    settings = get_settings()
    sources = (settings.job_search_sources or "google_jobs").lower()

    google: list[JobProvider] = []
    if settings.serpapi_key:
        google.append(IndiaGoogleJobsProvider())

    if sources == "google_jobs":
        return google or [IndiaMeetFrankProvider()]

    providers: list[JobProvider] = list(google)
    providers.append(IndiaMeetFrankProvider())
    if settings.adzuna_app_id and settings.adzuna_app_key:
        providers.append(IndiaAdzunaProvider())
    if settings.jsearch_api_key:
        providers.append(IndiaJSearchProvider())
    return providers


def _global_providers() -> list[JobProvider]:
    settings = get_settings()
    sources = (settings.job_search_sources or "all").lower()

    google: list[JobProvider] = []
    if settings.serpapi_key:
        google.append(GoogleJobsProvider())

    if sources == "google_jobs":
        return google or [
            RemotiveProvider(),
            RemoteOKProvider(),
            MeetFrankProvider(),
        ]

    providers: list[JobProvider] = list(google)
    providers.extend(
        [
            RemotiveProvider(),
            RemoteOKProvider(),
            ArbeitnowProvider(),
            MeetFrankProvider(),
        ]
    )
    if settings.adzuna_app_id and settings.adzuna_app_key:
        providers.append(AdzunaProvider())
    if settings.jobdatalake_api_key:
        providers.append(JobDataLakeProvider())
    if settings.jsearch_api_key:
        providers.append(JSearchProvider())
    return providers


def get_job_providers() -> list[JobProvider]:
    settings = get_settings()
    market = (settings.job_market or "india").lower()
    providers = _india_providers() if market in ("in", "india") else _global_providers()

    if settings.enable_mock_jobs:
        providers.append(MockJobProvider())

    return providers


def active_provider_names() -> list[str]:
    return [p.name for p in get_job_providers()]
