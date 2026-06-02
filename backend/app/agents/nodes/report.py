from app.agents.state import GraphState
from app.core.coerce import as_float, as_int
from app.schemas import ReportData


async def report_node(state: GraphState) -> GraphState:
    analysis = state.get("analysis", {})
    roles = state.get("role_priorities", [])

    strengths = []
    if analysis.get("skills"):
        strengths.append(f"Strong skill set: {', '.join(analysis['skills'][:8])}")
    years = as_float(analysis.get("years_of_experience"), 0)
    if years >= 3:
        strengths.append(f"{years:g} years of professional experience")
    if analysis.get("domains"):
        strengths.append(f"Domain expertise in: {', '.join(analysis['domains'])}")
    github = state.get("parsed_profile", {}).get("github_data", {})
    if github.get("top_repos"):
        public_repos = as_int(github.get("public_repos"), 0)
        strengths.append(f"Active GitHub presence with {public_repos} public repos")

    weaknesses = list(analysis.get("gaps", []))
    if analysis.get("signal_strength") == "low":
        weaknesses.append("Profile lacks sufficient detail for strong market positioning")
    if not state.get("parsed_profile", {}).get("linkedin_text"):
        weaknesses.append("LinkedIn profile content not provided — add for better analysis")

    recommendations = [
        "Tailor resume bullets with quantifiable impact metrics",
        "Highlight top 3 projects aligned with target roles",
        "Ensure GitHub READMEs describe problem, approach, and outcomes",
    ]
    if roles:
        top_role = roles[0].get("role", "target role")
        recommendations.insert(0, f"Prioritize applications for {top_role} positions")

    raw_md = _build_markdown_report(analysis, strengths, weaknesses, roles, recommendations)

    report = ReportData(
        strengths=strengths or ["Technical foundation present"],
        weaknesses=weaknesses or ["No major gaps identified"],
        role_priorities=roles,
        recommendations=recommendations,
        raw_md=raw_md,
    )

    return {**state, "report": report.model_dump(), "current_node": "report", "status": "awaiting_gate1"}


def _build_markdown_report(analysis, strengths, weaknesses, roles, recommendations) -> str:
    lines = ["# Candidate Profile Report", ""]
    lines.append(f"**Summary:** {analysis.get('summary', 'N/A')}")
    lines.append("")
    lines.append("## Strengths")
    for s in strengths:
        lines.append(f"- {s}")
    lines.append("")
    lines.append("## Weaknesses")
    for w in weaknesses:
        lines.append(f"- {w}")
    lines.append("")
    lines.append("## Recommended Roles (Priority Order)")
    for r in roles:
        priority = as_int(r.get("priority"), 0)
        fit = as_float(r.get("fit_score"), 0)
        lines.append(
            f"### {priority}. {r.get('role')} ({r.get('seniority')}) — "
            f"Fit: {fit:g}%"
        )
        lines.append(f"{r.get('rationale', '')}")
        lines.append("")
    lines.append("## Recommendations")
    for rec in recommendations:
        lines.append(f"- {rec}")
    return "\n".join(lines)
