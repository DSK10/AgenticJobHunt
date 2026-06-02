"""Adzuna job search API — free tier ~5k requests/month. https://developer.adzuna.com"""

from app.core.config import get_settings
from app.schemas import JobListing
from app.services.job_providers._http import fetch_json
from app.services.job_providers._normalize import apply_filters, clip
from app.services.job_providers.base import JobSearchFilters


class AdzunaProvider:
    name = "adzuna"

    async def search(
        self, query: str, filters: JobSearchFilters | None = None
    ) -> list[JobListing]:
        settings = get_settings()
        if not settings.adzuna_app_id or not settings.adzuna_app_key:
            return []

        filters = filters or JobSearchFilters()
        country = (filters.country or settings.adzuna_country or "in").lower()[:2]
        url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/1"
        search_what = filters.combined_query(query)
        params = {
            "app_id": settings.adzuna_app_id,
            "app_key": settings.adzuna_app_key,
            "results_per_page": min(filters.limit, 50),
            "what": search_what,
        }
        where = filters.location.strip() or (
            "India" if country == "in" else ""
        )
        if where:
            params["where"] = where

        try:
            data = await fetch_json(url, params=params)
        except Exception:
            return []

        jobs: list[JobListing] = []
        for item in data.get("results", []):
            job_id = str(item.get("id", ""))
            if not job_id:
                continue
            company = item.get("company", {}) or {}
            jobs.append(
                JobListing(
                    source=self.name,
                    external_id=job_id,
                    title=item.get("title", "Untitled"),
                    company=company.get("display_name", "Unknown"),
                    location=item.get("location", {}).get("display_name", ""),
                    url=item.get("redirect_url") or "",
                    description=clip(item.get("description", "")),
                )
            )
        return apply_filters(jobs, filters)
