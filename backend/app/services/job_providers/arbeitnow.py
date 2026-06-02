"""Arbeitnow job board API — no API key. https://arbeitnow.com/api/job-board-api"""

from app.schemas import JobListing
from app.services.job_providers._http import fetch_json
from app.services.job_providers._normalize import apply_filters, clip
from app.services.job_providers.base import JobSearchFilters


class ArbeitnowProvider:
    name = "arbeitnow"
    _BASE = "https://arbeitnow.com/api/job-board-api"

    async def search(
        self, query: str, filters: JobSearchFilters | None = None
    ) -> list[JobListing]:
        filters = filters or JobSearchFilters()
        try:
            data = await fetch_json(self._BASE)
        except Exception:
            return []

        query_lower = query.lower().strip()
        jobs: list[JobListing] = []
        for item in data.get("data", []):
            title = item.get("title", "")
            company = item.get("company_name", "Unknown")
            desc = item.get("description", "")
            tags = " ".join(item.get("tags", []) or [])
            haystack = f"{title} {company} {desc} {tags}".lower()
            if query_lower and not any(w in haystack for w in query_lower.split() if len(w) > 2):
                continue
            slug = item.get("slug") or str(item.get("id", len(jobs)))
            jobs.append(
                JobListing(
                    source=self.name,
                    external_id=str(slug),
                    title=title,
                    company=company,
                    location=item.get("location") or ("Remote" if item.get("remote") else ""),
                    url=item.get("url") or "",
                    description=clip(f"{tags}\n{desc}"),
                )
            )
            if len(jobs) >= filters.limit * 2:
                break

        return apply_filters(jobs, filters)
