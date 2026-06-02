"""MeetFrank AI Jobs API — free, agent-oriented. https://meetfrank.com/ai-api"""

from app.schemas import JobListing
from app.services.job_providers._http import fetch_json
from app.services.job_providers._normalize import apply_filters, clip
from app.services.job_providers.base import JobSearchFilters


class MeetFrankProvider:
    name = "meetfrank"
    _BASE = "https://api.meetfrank.com/ai/jobs"

    async def search(
        self, query: str, filters: JobSearchFilters | None = None
    ) -> list[JobListing]:
        filters = filters or JobSearchFilters()
        search_q = filters.combined_query(query)
        params: dict[str, str | int] = {
            "pageSize": min(filters.limit, 100),
            "q": search_q,
        }
        if filters.location:
            params["location"] = filters.location
        country = (filters.country or "").lower()
        if country in ("in", "india"):
            params["country"] = "india"
        if filters.remote:
            params["remote"] = "FULL_REMOTE"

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
                    company=item.get("companyName") or item.get("company", "Unknown"),
                    location=item.get("location") or item.get("city", "") or "",
                    url=item.get("url") or item.get("applyUrl") or "",
                    description=clip(item.get("description") or item.get("summary") or ""),
                )
            )
        return apply_filters(jobs, filters)
