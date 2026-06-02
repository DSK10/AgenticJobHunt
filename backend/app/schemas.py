import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class RolePriority(BaseModel):
    role: str
    priority: int = Field(ge=1, description="1 = highest priority")
    seniority: str
    rationale: str
    fit_score: float = Field(ge=0, le=100)


class ProfileAnalysis(BaseModel):
    skills: list[str] = Field(default_factory=list)
    years_of_experience: float = 0
    domains: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    signal_strength: str = "medium"
    summary: str = ""


class ReportData(BaseModel):
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    role_priorities: list[RolePriority] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    raw_md: str = ""


class ParsedProfile(BaseModel):
    resume_text: str = ""
    linkedin_text: str = ""
    github_data: dict[str, Any] = Field(default_factory=dict)
    portfolio_text: str = ""
    combined_summary: str = ""


class JobListing(BaseModel):
    source: str
    external_id: str
    title: str
    company: str
    location: str = ""
    url: str = ""
    description: str = ""


class JobMatchResult(BaseModel):
    job: JobListing
    score: float = Field(ge=0, le=100)
    reasons: list[str] = Field(default_factory=list)


class Gate1Decision(BaseModel):
    approve_improve: bool = False
    approve_hunt: bool = False


class Gate2Decision(BaseModel):
    accept_version: bool = False
    request_changes: bool = False
    proceed_to_hunt: bool = False
    feedback: str = ""


class CandidateCreate(BaseModel):
    name: str
    email: str | None = None


class JobSearchPreferences(BaseModel):
    keywords: str = ""
    location: str = ""


class CandidateResponse(BaseModel):
    id: str
    name: str
    email: str | None
    job_keywords: str = ""
    job_location: str = ""
    created_at: str


class JobResearchRequest(BaseModel):
    keywords: str | None = None
    location: str | None = None


class RunCreate(BaseModel):
    candidate_id: str


class RunResponse(BaseModel):
    id: str
    candidate_id: str
    status: str
    current_node: str | None
    checkpoint_thread_id: str
    created_at: str
    error_message: str | None = None


class RunDecision(BaseModel):
    gate: int = Field(ge=1, le=2)
    approve_improve: bool | None = None
    approve_hunt: bool | None = None
    accept_version: bool | None = None
    request_changes: bool | None = None
    proceed_to_hunt: bool | None = None
    feedback: str = ""


class ResumeVersionResponse(BaseModel):
    id: str
    version_no: int
    content_md: str
    diff_from_prev: str | None
    accepted: bool
    created_at: str


class JobMatchResponse(BaseModel):
    id: str
    score: float
    reasons: list[str]
    job: JobListing
    computed_at: str


def dumps_json(data: Any) -> str:
    return json.dumps(data, default=str)


def loads_json(text: str, default: Any = None) -> Any:
    if not text:
        return default if default is not None else {}
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return default if default is not None else {}


def save_upload(path: Path, content: bytes) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return str(path)
