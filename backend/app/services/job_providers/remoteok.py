"""Remote OK public API — no API key. https://remoteok.com/api"""

from app.schemas import JobListing
from app.services.job_providers._http import fetch_json
from app.services.job_providers._normalize import apply_filters, clip
from app.services.job_providers.base import JobSearchFilters


class RemoteOKProvider:
    name = "remoteok"
    _BASE = "https://remoteok.com/api"

    async def search(
        self, query: str, filters: JobSearchFilters | None = None
    ) -> list[JobListing]:
        filters = filters or JobSearchFilters()
        headers = {"User-Agent": "AgenticJobHunt/0.1 (job discovery; +https://github.com)"}

        try:
            data = await fetch_json(self._BASE, headers=headers)
        except Exception:
            return []

        if not isinstance(data, list):
            return []

        query_lower = query.lower().strip()
        jobs: list[JobListing] = []
        for item in data:
            if not isinstance(item, dict) or "id" not in item:
                continue
            title = item.get("position") or item.get("title") or ""
            company = item.get("company") or "Unknown"
            desc = item.get("description") or ""
            haystack = f"{title} {company} {desc}".lower()
            if query_lower and not any(w in haystack for w in query_lower.split() if len(w) > 2):
                continue
            jobs.append(
                JobListing(
                    source=self.name,
                    external_id=str(item["id"]),
                    title=title,
                    company=company,
                    location=item.get("location") or "Remote",
                    url=item.get("url") or "",
                    description=clip(desc),
                )
            )
            if len(jobs) >= filters.limit * 2:
                break

        return apply_filters(jobs, filters)
