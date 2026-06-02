"""JSearch via RapidAPI — free tier on RapidAPI plan. https://rapidapi.com/letscrape-6bRBa3QguO5/api/jsearch"""

from app.core.config import get_settings
from app.schemas import JobListing
from app.services.job_providers._http import fetch_json
from app.services.job_providers._normalize import apply_filters, clip
from app.services.job_providers.base import JobSearchFilters


class JSearchProvider:
    name = "jsearch"
    _BASE = "https://jsearch.p.rapidapi.com/search"

    async def search(
        self, query: str, filters: JobSearchFilters | None = None
    ) -> list[JobListing]:
        settings = get_settings()
        if not settings.jsearch_api_key:
            return []

        filters = filters or JobSearchFilters()
        search_q = filters.combined_query(query)
        loc = filters.location.strip() or (
            "India" if (filters.country or "").lower() in ("in", "india") else ""
        )
        if loc and loc.lower() not in search_q.lower():
            search_q = f"{search_q} jobs in {loc}"
        params = {
            "query": search_q,
            "page": "1",
            "num_pages": "1",
            "country": "in" if (filters.country or "").lower() in ("in", "india") else "us",
        }
        if filters.remote:
            params["remote_jobs_only"] = "true"

        headers = {
            "X-RapidAPI-Key": settings.jsearch_api_key,
            "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
        }

        try:
            data = await fetch_json(self._BASE, params=params, headers=headers)
        except Exception:
            return []

        jobs: list[JobListing] = []
        for item in data.get("data", []):
            job_id = item.get("job_id") or item.get("job_link", "")
            if not job_id:
                continue
            jobs.append(
                JobListing(
                    source=self.name,
                    external_id=str(job_id)[:120],
                    title=item.get("job_title", "Untitled"),
                    company=item.get("employer_name", "Unknown"),
                    location=", ".join(
                        x
                        for x in (
                            item.get("job_city"),
                            item.get("job_state"),
                            item.get("job_country"),
                        )
                        if x
                    ),
                    url=item.get("job_apply_link") or item.get("job_google_link") or "",
                    description=clip(
                        f"{item.get('job_employment_type', '')} "
                        f"{item.get('job_salary', '')} "
                        f"{item.get('job_description', '')}"
                    ),
                )
            )
        return apply_filters(jobs, filters)
