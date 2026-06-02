from app.schemas import JobListing
from app.services.job_providers.base import JobProvider, JobSearchFilters


class MockJobProvider:
    name = "mock"

    _SEED_JOBS: list[JobListing] = [
        JobListing(
            source="mock",
            external_id="mock-001",
            title="Senior Software Engineer",
            company="TechFlow Inc",
            location="Remote, US",
            url="https://example.com/jobs/senior-swe-techflow",
            description=(
                "Build scalable backend services with Python and FastAPI. "
                "Experience with distributed systems, LLM integrations, and cloud (AWS/GCP) required. "
                "5+ years experience."
            ),
        ),
        JobListing(
            source="mock",
            external_id="mock-002",
            title="Full Stack Developer",
            company="StartupHub",
            location="San Francisco, CA",
            url="https://example.com/jobs/fullstack-startuphub",
            description=(
                "React/Next.js frontend, Python backend. Early-stage startup. "
                "Ship features fast, work with AI/ML team on product integrations."
            ),
        ),
        JobListing(
            source="mock",
            external_id="mock-003",
            title="Machine Learning Engineer",
            company="AI Labs",
            location="Remote",
            url="https://example.com/jobs/ml-engineer-ailabs",
            description=(
                "Design and deploy ML pipelines. LangChain, OpenAI APIs, vector databases. "
                "Strong Python, PyTorch/TensorFlow background."
            ),
        ),
        JobListing(
            source="mock",
            external_id="mock-004",
            title="Backend Engineer - Python",
            company="DataCorp",
            location="New York, NY",
            url="https://example.com/jobs/backend-datacorp",
            description=(
                "Microservices architecture, PostgreSQL, Redis, Kafka. "
                "3-5 years Python experience. FinTech domain a plus."
            ),
        ),
        JobListing(
            source="mock",
            external_id="mock-005",
            title="DevOps / Platform Engineer",
            company="CloudScale",
            location="Austin, TX",
            url="https://example.com/jobs/devops-cloudscale",
            description=(
                "Kubernetes, Terraform, CI/CD pipelines. Support ML and web app deployments. "
                "AWS certified preferred."
            ),
        ),
        JobListing(
            source="mock",
            external_id="mock-006",
            title="Software Engineer II",
            company="Enterprise Solutions",
            location="Chicago, IL",
            url="https://example.com/jobs/se2-enterprise",
            description=(
                "Java and Python services. REST APIs, event-driven architecture. "
                "Collaborate with product and QA teams."
            ),
        ),
        JobListing(
            source="mock",
            external_id="mock-007",
            title="AI Product Engineer",
            company="InnovateAI",
            location="Remote, US",
            url="https://example.com/jobs/ai-product-innovate",
            description=(
                "Build AI-powered features using LLMs and agent frameworks. "
                "LangGraph, FastAPI, React. Product-minded engineer."
            ),
        ),
        JobListing(
            source="mock",
            external_id="mock-008",
            title="Junior Software Developer",
            company="LearnTech",
            location="Remote",
            url="https://example.com/jobs/junior-learntech",
            description=(
                "Entry-level role. Python, JavaScript basics. Mentorship provided. "
                "Great for recent grads or career switchers."
            ),
        ),
    ]

    async def search(
        self, query: str, filters: JobSearchFilters | None = None
    ) -> list[JobListing]:
        filters = filters or JobSearchFilters()
        query_lower = query.lower()
        results = []
        for job in self._SEED_JOBS:
            haystack = f"{job.title} {job.company} {job.description} {job.location}".lower()
            if not query_lower or any(word in haystack for word in query_lower.split()):
                results.append(job)
        if filters.remote:
            results = [j for j in results if "remote" in j.location.lower()]
        if filters.location:
            loc = filters.location.lower()
            results = [j for j in results if loc in j.location.lower()]
        return results[: filters.limit]


# Provider registration lives in registry.py
