"""Build and merge candidate profile inputs for intake / re-analysis."""

from pathlib import Path

from app.core.config import get_settings
from app.schemas import loads_json
from app.services.resume_parser import parse_resume


def find_latest_resume_upload(candidate_id: str) -> tuple[bytes, str, str] | None:
    """Return (bytes, filename, path) for the most recently modified resume upload."""
    upload_dir = get_settings().upload_path / candidate_id
    if not upload_dir.exists():
        return None

    files = [f for f in upload_dir.iterdir() if f.is_file()]
    if not files:
        return None

    latest = max(files, key=lambda p: p.stat().st_mtime)
    return latest.read_bytes(), latest.name, str(latest)


def build_raw_inputs(
    candidate_id: str,
    *,
    linkedin_url: str = "",
    linkedin_paste: str = "",
    github_url: str = "",
    portfolio_url: str = "",
    resume_bytes: bytes | None = None,
    resume_filename: str | None = None,
    resume_path: str | None = None,
    stored_parsed: dict | None = None,
) -> dict:
    """
    Merge new form fields with stored profile data.
    New non-empty values override; resume falls back to last upload or stored text.
    """
    stored = stored_parsed or {}

    merged_linkedin_url = linkedin_url.strip() or stored.get("linkedin_url", "")
    merged_linkedin_paste = linkedin_paste.strip() or stored.get("linkedin_text", "")
    github_stored = stored.get("github_data") or {}
    merged_github = github_url.strip() or github_stored.get("profile_url", "")
    if not merged_github and github_stored.get("username"):
        merged_github = f"https://github.com/{github_stored['username']}"

    merged_portfolio = portfolio_url.strip() or stored.get("portfolio_url", "")

    if resume_bytes is None:
        found = find_latest_resume_upload(candidate_id)
        if found:
            resume_bytes, resume_filename, resume_path = found
        elif stored.get("resume_text"):
            resume_bytes = stored["resume_text"].encode("utf-8")
            resume_filename = "resume_from_profile.txt"
            resume_path = ""

    if not resume_bytes:
        raise ValueError(
            "No resume found. Upload a resume on the intake page or attach one when re-analyzing."
        )

    return {
        "resume_bytes": resume_bytes,
        "resume_filename": resume_filename or "resume.pdf",
        "resume_path": resume_path or "",
        "linkedin_url": merged_linkedin_url,
        "linkedin_paste": merged_linkedin_paste,
        "github_url": merged_github,
        "portfolio_url": merged_portfolio,
    }


def profile_sources_summary(stored_parsed: dict) -> dict:
    """Summary of what profile data is already on file (for the UI)."""
    github = stored_parsed.get("github_data") or {}
    return {
        "has_resume": bool(stored_parsed.get("resume_text")),
        "linkedin_url": stored_parsed.get("linkedin_url", ""),
        "has_linkedin_text": bool(stored_parsed.get("linkedin_text")),
        "github_url": github.get("profile_url") or (
            f"https://github.com/{github['username']}" if github.get("username") else ""
        ),
        "has_github_data": bool(github.get("top_repos") or github.get("bio")),
        "portfolio_url": stored_parsed.get("portfolio_url", ""),
        "has_portfolio_text": bool(stored_parsed.get("portfolio_text")),
    }
