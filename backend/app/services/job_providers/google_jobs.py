"""Google Jobs via SerpAPI — primary India/global job search when SERPAPI_KEY is set."""

from app.core.config import get_settings
from app.schemas import JobListing
from app.services.job_providers._http import fetch_json
from app.services.job_providers._normalize import apply_filters, clip
from app.services.job_providers.base import JobSearchFilters


def _build_google_jobs_query(query: str, filters: JobSearchFilters) -> str:
    """Google Jobs works best with role + 'in {location}' in the q parameter."""
    base = filters.combined_query(query)
    loc = filters.location.strip()
    if loc and loc.lower() not in base.lower():
        return f"{base} in {loc}"
    return base


class GoogleJobsProvider:
    """SerpAPI engine=google_jobs — shown as source 'google_jobs' in the UI."""

    name = "google_jobs"
    _BASE = "https://serpapi.com/search.json"

    async def search(
        self, query: str, filters: JobSearchFilters | None = None
    ) -> list[JobListing]:
        settings = get_settings()
        if not settings.serpapi_key:
            return []

        filters = filters or JobSearchFilters()
        india = (filters.country or settings.job_market or "").lower() in ("in", "india")
        search_q = _build_google_jobs_query(query, filters)

        params: dict[str, str] = {
            "engine": "google_jobs",
            "q": search_q,
            "api_key": settings.serpapi_key,
            "hl": "en",
        }
        if india:
            params["google_domain"] = "google.co.in"
            params["gl"] = "in"
            loc = filters.location.strip() or "India"
            params["location"] = loc
        else:
            params["google_domain"] = "google.com"
            params["gl"] = "us"
            if filters.location.strip():
                params["location"] = filters.location.strip()

        try:
            data = await fetch_json(self._BASE, params=params)
        except Exception:
            return []

        if data.get("error"):
            return []

        jobs: list[JobListing] = []
        for item in data.get("jobs_results", []) or []:
            job_id = item.get("job_id") or item.get("share_link") or item.get("title", "")
            if not job_id:
                continue
            apply_link = ""
            for opt in item.get("apply_options") or []:
                if isinstance(opt, dict) and opt.get("link"):
                    apply_link = opt["link"]
                    break
            jobs.append(
                JobListing(
                    source=self.name,
                    external_id=str(job_id)[:120],
                    title=item.get("title", "Untitled"),
                    company=item.get("company_name", "Unknown"),
                    location=item.get("location", ""),
                    url=apply_link or item.get("share_link") or "",
                    description=clip(
                        " ".join(
                            x
                            for x in (
                                item.get("description"),
                                item.get("schedule_type"),
                                item.get("salary"),
                            )
                            if x
                        )
                    ),
                )
            )
        return apply_filters(jobs, filters)
