import difflib

from app.agents.state import GraphState
from app.core.config import get_settings
from app.core.llm import get_llm, load_prompt
from app.services.resume_sanitize import sanitize_resume_markdown


async def improve_node(state: GraphState) -> GraphState:
    current_md = state.get("current_resume_md", "")
    feedback = state.get("improvement_feedback", "")
    analysis = state.get("analysis", {})
    report = state.get("report", {})

    settings = get_settings()
    llm = get_llm()
    system = load_prompt("improve_resume")
    user_parts = [
        f"Current resume (Markdown):\n{current_md[:8000]}",
        f"Profile analysis:\n{analysis}",
        f"Report weaknesses to address:\n{report.get('weaknesses', [])}",
    ]
    if feedback:
        user_parts.append(f"User feedback for this revision:\n{feedback}")
    user = "\n\n".join(user_parts)

    try:
        improved = llm.chat(
            system=system, user=user, model=settings.openai_model_profile, temperature=0.4
        )
        improved = sanitize_resume_markdown(improved)
    except Exception:
        improved = _fallback_improve(current_md)

    diff = ""
    if current_md:
        diff_lines = difflib.unified_diff(
            current_md.splitlines(),
            improved.splitlines(),
            fromfile="previous",
            tofile="improved",
            lineterm="",
        )
        diff = "\n".join(diff_lines)

    versions = list(state.get("resume_versions", []))
    version_no = len(versions) + 1
    new_version = {
        "version_no": version_no,
        "content_md": improved,
        "diff_from_prev": diff,
        "accepted": False,
    }
    versions.append(new_version)

    return {
        **state,
        "resume_versions": versions,
        "current_resume_md": improved,
        "current_node": "improve",
        "status": "awaiting_gate2",
        "improvement_feedback": "",
    }


def _fallback_improve(current_md: str) -> str:
    if not current_md:
        return "# Improved Resume\n\n## Summary\nExperienced software engineer with strong technical skills.\n"
    lines = current_md.splitlines()
    improved = ["# Improved Resume", ""]
    for line in lines:
        if line.strip() and not line.startswith("#"):
            improved.append(f"- **Achieved:** {line.strip()}")
        else:
            improved.append(line)
    return "\n".join(improved)
