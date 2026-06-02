"""Remotive public API — no API key. https://remotive.com/remote-jobs/api"""

from app.schemas import JobListing
from app.services.job_providers._http import fetch_json
from app.services.job_providers._normalize import apply_filters, clip
from app.services.job_providers.base import JobSearchFilters


class RemotiveProvider:
    name = "remotive"
    _BASE = "https://remotive.com/api/remote-jobs"

    async def search(
        self, query: str, filters: JobSearchFilters | None = None
    ) -> list[JobListing]:
        filters = filters or JobSearchFilters()
        params: dict[str, str | int] = {"limit": min(filters.limit, 50)}
        if query.strip():
            params["search"] = query.strip()
        if filters.remote is not False:
            params["category"] = "software-dev"

        try:
            data = await fetch_json(self._BASE, params=params)
        except Exception:
            return []

        jobs: list[JobListing] = []
        for item in data.get("jobs", []):
            job_id = str(item.get("id", ""))
            if not job_id:
                continue
            jobs.append(
                JobListing(
                    source=self.name,
                    external_id=job_id,
                    title=item.get("title", "Untitled"),
                    company=item.get("company_name", "Unknown"),
                    location=item.get("candidate_required_location") or "Remote",
                    url=item.get("url") or item.get("job_url") or "",
                    description=clip(
                        f"{item.get('job_type', '')} {item.get('salary', '')} "
                        f"{item.get('description', '')}"
                    ),
                )
            )
        return apply_filters(jobs, filters)
