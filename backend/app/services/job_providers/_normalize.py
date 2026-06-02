from app.schemas import JobListing
from app.services.job_providers.base import JobSearchFilters


def clip(text: str, max_len: int = 4000) -> str:
    text = (text or "").strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def apply_filters(jobs: list[JobListing], filters: JobSearchFilters) -> list[JobListing]:
    results = jobs
    if filters.remote:
        results = [
            j
            for j in results
            if "remote" in j.location.lower() or "remote" in j.description.lower()[:200]
        ]
    if filters.location:
        tokens = [
            t.strip().lower()
            for t in filters.location.replace(",", " ").split()
            if len(t.strip()) > 2
        ]
        if tokens:

            def _location_match(job: JobListing) -> bool:
                haystack = f"{job.location} {job.description[:300]}".lower()
                return any(tok in haystack for tok in tokens)

            results = [j for j in results if _location_match(j)]
    return results[: filters.limit]
