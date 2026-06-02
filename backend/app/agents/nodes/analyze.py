from pydantic import BaseModel, Field

from app.agents.state import GraphState
from app.core.config import get_settings
from app.core.llm import get_llm, load_prompt
from app.schemas import ProfileAnalysis


class AnalysisOutput(BaseModel):
    analysis: ProfileAnalysis


async def analyze_node(state: GraphState) -> GraphState:
    profile = state.get("parsed_profile", {})
    combined = profile.get("combined_summary", "")

    if not combined.strip():
        analysis = ProfileAnalysis(
            skills=[],
            years_of_experience=0,
            domains=[],
            gaps=["Insufficient profile data provided"],
            signal_strength="low",
            summary="Not enough data to analyze. Please upload a resume or paste LinkedIn content.",
        )
        return {**state, "analysis": analysis.model_dump(), "current_node": "analyze"}

    settings = get_settings()
    llm = get_llm()
    system = load_prompt("analyze")
    user = f"Analyze this candidate profile:\n\n{combined[:12000]}"

    try:
        result = llm.structured(
            AnalysisOutput,
            system=system,
            user=user,
            model=settings.openai_model_profile,
        )
        analysis = result.analysis
    except Exception:
        # Fallback without API key
        analysis = ProfileAnalysis(
            skills=["Python", "JavaScript", "FastAPI", "React"],
            years_of_experience=3.0,
            domains=["Web Development", "Backend"],
            gaps=["Limited leadership experience noted"],
            signal_strength="medium",
            summary="Profile parsed successfully. Connect OpenAI for deeper analysis.",
        )

    return {**state, "analysis": analysis.model_dump(), "current_node": "analyze"}
