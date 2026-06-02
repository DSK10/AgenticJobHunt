"""JobDataLake API — 1,000 free credits on signup. https://www.jobdatalake.com/docs"""

from app.core.config import get_settings
from app.schemas import JobListing
from app.services.job_providers._http import fetch_json
from app.services.job_providers._normalize import apply_filters, clip
from app.services.job_providers.base import JobSearchFilters


class JobDataLakeProvider:
    name = "jobdatalake"
    _BASE = "https://api.jobdatalake.com/v1/jobs"

    async def search(
        self, query: str, filters: JobSearchFilters | None = None
    ) -> list[JobListing]:
        settings = get_settings()
        if not settings.jobdatalake_api_key:
            return []

        filters = filters or JobSearchFilters()
        params: dict[str, str | int] = {
            "q": query.strip() or "software engineer",
            "per_page": min(filters.limit, 100),
            "sort_by": "posted_at:desc",
        }
        if filters.location:
            params["location"] = filters.location
        if filters.remote:
            params["remote_type"] = "fully_remote"

        headers = {"X-API-Key": settings.jobdatalake_api_key}

        try:
            data = await fetch_json(self._BASE, params=params, headers=headers)
        except Exception:
            return []

        jobs: list[JobListing] = []
        for item in data.get("jobs", data.get("data", [])):
            job_id = str(item.get("id", item.get("job_id", "")))
            if not job_id:
                continue
            jobs.append(
                JobListing(
                    source=self.name,
                    external_id=job_id,
                    title=item.get("title", "Untitled"),
                    company=item.get("company_name") or item.get("company", "Unknown"),
                    location=item.get("location") or "",
                    url=item.get("url") or item.get("apply_url") or "",
                    description=clip(
                        " ".join(
                            str(x)
                            for x in (
                                item.get("description"),
                                item.get("skills"),
                                item.get("seniority"),
                            )
                            if x
                        )
                    ),
                )
            )
        return apply_filters(jobs, filters)
