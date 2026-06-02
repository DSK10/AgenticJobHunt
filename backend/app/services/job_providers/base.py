from typing import Protocol

from app.schemas import JobListing


class JobSearchFilters:
    def __init__(
        self,
        location: str = "",
        keywords: str = "",
        country: str = "in",
        remote: bool | None = None,
        limit: int = 20,
    ):
        self.location = location
        self.keywords = keywords
        self.country = country
        self.remote = remote
        self.limit = limit

    def combined_query(self, base_query: str) -> str:
        """Merge role/query with user keywords for provider search."""
        parts = []
        if self.keywords.strip():
            parts.extend(k.strip() for k in self.keywords.split(",") if k.strip())
        if base_query.strip() and base_query.strip() not in parts:
            parts.insert(0, base_query.strip())
        return " ".join(parts[:4]) if parts else base_query or "software engineer"


class JobProvider(Protocol):
    name: str

    async def search(self, query: str, filters: JobSearchFilters | None = None) -> list[JobListing]:
        ...
