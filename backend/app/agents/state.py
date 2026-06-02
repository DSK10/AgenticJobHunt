from typing import Annotated, Any, TypedDict

from pydantic import BaseModel, Field


class GraphState(TypedDict, total=False):
    candidate_id: str
    run_id: str
    raw_inputs: dict[str, Any]
    parsed_profile: dict[str, Any]
    analysis: dict[str, Any]
    role_priorities: list[dict[str, Any]]
    report: dict[str, Any]
    approval_improve: bool
    approval_hunt: bool
    gate2_decision: dict[str, Any]
    resume_versions: list[dict[str, Any]]
    current_resume_md: str
    jobs: list[dict[str, Any]]
    job_matches: list[dict[str, Any]]
    status: str
    current_node: str
    error: str | None
    improvement_feedback: str


def merge_dicts(left: dict, right: dict) -> dict:
    return {**left, **right}


def append_list(left: list, right: list) -> list:
    return left + right
