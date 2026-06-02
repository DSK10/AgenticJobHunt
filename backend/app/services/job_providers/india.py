"""India-focused job discovery (Adzuna IN, JSearch, SerpAPI, MeetFrank + location filter)."""

from app.core.config import get_settings
from app.schemas import JobListing
from app.services.job_providers.adzuna import AdzunaProvider
from app.services.job_providers.base import JobSearchFilters
from app.services.job_providers.jsearch import JSearchProvider
from app.services.job_providers.meetfrank import MeetFrankProvider
from app.services.job_providers.google_jobs import GoogleJobsProvider

_INDIA_LOCATION_MARKERS = (
    "india",
    "indian",
    "bangalore",
    "bengaluru",
    "mumbai",
    "delhi",
    "ncr",
    "gurgaon",
    "gurugram",
    "noida",
    "hyderabad",
    "chennai",
    "pune",
    "kolkata",
    "ahmedabad",
    "lucknow",
    "jaipur",
    "kochi",
    "indore",
    "chandigarh",
    " remote india",
)


def is_india_relevant(job: JobListing, filters: JobSearchFilters) -> bool:
    loc = f"{job.location} {job.description[:300]}".lower()
    if any(m in loc for m in _INDIA_LOCATION_MARKERS):
        return True
    user_loc = filters.location.lower()
    if user_loc and user_loc in loc:
        return True
    return False


class IndiaMeetFrankProvider:
    """MeetFrank with India country filter."""

    name = "meetfrank_india"

    async def search(
        self, query: str, filters: JobSearchFilters | None = None
    ) -> list[JobListing]:
        filters = filters or JobSearchFilters(country="in")
        filters.country = "in"
        jobs = await MeetFrankProvider().search(query, filters)
        return [j for j in jobs if is_india_relevant(j, filters)] or jobs


class IndiaAdzunaProvider:
    name = "adzuna_india"

    async def search(
        self, query: str, filters: JobSearchFilters | None = None
    ) -> list[JobListing]:
        settings = get_settings()
        if not settings.adzuna_app_id or not settings.adzuna_app_key:
            return []
        return await AdzunaProvider().search(query, filters)


class IndiaJSearchProvider:
    name = "jsearch_india"

    async def search(
        self, query: str, filters: JobSearchFilters | None = None
    ) -> list[JobListing]:
        settings = get_settings()
        if not settings.jsearch_api_key:
            return []
        filters = filters or JobSearchFilters(country="in")
        return await JSearchProvider().search(query, filters)


class IndiaGoogleJobsProvider:
    name = "google_jobs"

    async def search(
        self, query: str, filters: JobSearchFilters | None = None
    ) -> list[JobListing]:
        settings = get_settings()
        if not settings.serpapi_key:
            return []
        return await GoogleJobsProvider().search(query, filters)
