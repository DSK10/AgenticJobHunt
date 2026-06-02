import json

from app.agents.state import GraphState
from app.services.github_fetcher import fetch_github_profile
from app.services.linkedin_fetcher import process_linkedin_input
from app.services.portfolio_fetcher import fetch_portfolio
from app.services.resume_parser import parse_resume


async def ingest_node(state: GraphState) -> GraphState:
    raw = state.get("raw_inputs", {})
    resume_bytes = raw.get("resume_bytes")
    resume_filename = raw.get("resume_filename", "resume.pdf")

    resume_text = ""
    if resume_bytes:
        try:
            resume_text = parse_resume(resume_bytes, resume_filename)
        except Exception:
            # Fallback: treat as plain text if PDF/DOCX parsing fails
            resume_text = resume_bytes.decode("utf-8", errors="ignore").strip()

    linkedin = process_linkedin_input(
        linkedin_url=raw.get("linkedin_url"),
        linkedin_paste=raw.get("linkedin_paste"),
    )

    github_data = {}
    if raw.get("github_url"):
        github_data = fetch_github_profile(raw["github_url"])

    portfolio_data = {"text": "", "title": "", "url": ""}
    if raw.get("portfolio_url"):
        portfolio_data = await fetch_portfolio(raw["portfolio_url"])

    combined_parts = [
        f"## Resume\n{resume_text}" if resume_text else "",
        f"## LinkedIn\n{linkedin.get('text', '')}" if linkedin.get("text") else "",
        f"## GitHub\nBio: {github_data.get('bio', '')}\nLanguages: {github_data.get('languages', {})}\nTop repos: {json.dumps(github_data.get('top_repos', [])[:5])}",
        f"## Portfolio ({portfolio_data.get('title', '')})\n{portfolio_data.get('text', '')}",
    ]
    combined_summary = "\n\n".join(p for p in combined_parts if p.strip())

    parsed_profile = {
        "resume_text": resume_text,
        "linkedin_text": linkedin.get("text", ""),
        "linkedin_url": linkedin.get("url", ""),
        "github_data": github_data,
        "portfolio_text": portfolio_data.get("text", ""),
        "portfolio_url": portfolio_data.get("url", ""),
        "combined_summary": combined_summary,
    }

    return {
        **state,
        "parsed_profile": parsed_profile,
        "current_resume_md": resume_text,
        "current_node": "ingest",
        "status": "running",
    }
