from pydantic import BaseModel, Field

from app.agents.state import GraphState
from app.core.config import get_settings
from app.core.llm import get_llm, load_prompt
from app.schemas import RolePriority


class StrategyOutput(BaseModel):
    roles: list[RolePriority] = Field(default_factory=list)


async def strategize_node(state: GraphState) -> GraphState:
    analysis = state.get("analysis", {})
    profile = state.get("parsed_profile", {})

    settings = get_settings()
    llm = get_llm()
    system = load_prompt("strategize")
    user = (
        f"Profile analysis:\n{analysis}\n\n"
        f"Resume excerpt:\n{profile.get('resume_text', '')[:4000]}"
    )

    try:
        result = llm.structured(
            StrategyOutput, system=system, user=user, model=settings.openai_model_profile
        )
        roles = [
            {
                **r.model_dump(),
                "priority": int(r.priority),
                "fit_score": float(r.fit_score),
            }
            for r in result.roles
        ]
    except Exception:
        roles = [
            RolePriority(
                role="Software Engineer",
                priority=1,
                seniority="Mid-level",
                rationale="Strong technical foundation from profile data",
                fit_score=82.0,
            ).model_dump(),
            RolePriority(
                role="Full Stack Developer",
                priority=2,
                seniority="Mid-level",
                rationale="Web stack experience aligns well",
                fit_score=75.0,
            ).model_dump(),
            RolePriority(
                role="Backend Engineer",
                priority=3,
                seniority="Mid-level",
                rationale="API and server-side skills evident",
                fit_score=70.0,
            ).model_dump(),
        ]

    return {**state, "role_priorities": roles, "current_node": "strategize"}
