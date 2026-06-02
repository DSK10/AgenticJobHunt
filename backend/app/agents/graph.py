from typing import Literal

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from app.agents.nodes.analyze import analyze_node
from app.agents.nodes.discover import discover_node, match_node
from app.agents.nodes.improve import improve_node
from app.agents.nodes.ingest import ingest_node
from app.agents.nodes.report import report_node
from app.agents.nodes.strategize import strategize_node
from app.agents.state import GraphState

_compiled_graph = None


def route_after_gate1(state: GraphState) -> list[str]:
    """Return list of next nodes after gate 1."""
    next_nodes = []
    if state.get("approval_improve"):
        next_nodes.append("improve")
    if state.get("approval_hunt"):
        next_nodes.append("discover")
    if not next_nodes:
        next_nodes.append("end_no_action")
    return next_nodes


def route_after_gate2(state: GraphState) -> Literal["improve", "discover", "end_no_action"]:
    decision = state.get("gate2_decision", {})
    if decision.get("request_changes"):
        return "improve"
    if decision.get("proceed_to_hunt"):
        return "discover"
    return "end_no_action"


async def gate1_node(state: GraphState) -> GraphState:
    decision = interrupt(
        {
            "gate": 1,
            "message": "Review the profile report. Approve resume improvement and/or job hunt.",
            "report": state.get("report"),
        }
    )
    return {
        **state,
        "approval_improve": decision.get("approve_improve", False),
        "approval_hunt": decision.get("approve_hunt", False),
        "current_node": "gate1",
        "status": "processing_decisions",
    }


async def gate2_node(state: GraphState) -> GraphState:
    latest = state.get("resume_versions", [])[-1] if state.get("resume_versions") else {}
    decision = interrupt(
        {
            "gate": 2,
            "message": "Review improved resume. Accept, request changes, or proceed to job hunt.",
            "latest_version": latest,
        }
    )
    return {
        **state,
        "gate2_decision": decision,
        "improvement_feedback": decision.get("feedback", ""),
        "current_node": "gate2",
        "status": "processing_decisions",
    }


async def end_no_action_node(state: GraphState) -> GraphState:
    return {**state, "status": "completed", "current_node": "end"}


def build_graph(checkpointer: AsyncSqliteSaver):
    graph = StateGraph(GraphState)

    graph.add_node("ingest", ingest_node)
    graph.add_node("analyze", analyze_node)
    graph.add_node("strategize", strategize_node)
    graph.add_node("report", report_node)
    graph.add_node("gate1", gate1_node)
    graph.add_node("improve", improve_node)
    graph.add_node("gate2", gate2_node)
    graph.add_node("discover", discover_node)
    graph.add_node("match", match_node)
    graph.add_node("end_no_action", end_no_action_node)

    graph.add_edge(START, "ingest")
    graph.add_edge("ingest", "analyze")
    graph.add_edge("analyze", "strategize")
    graph.add_edge("strategize", "report")
    graph.add_edge("report", "gate1")

    def after_gate1(state: GraphState):
        nodes = route_after_gate1(state)
        if len(nodes) == 1:
            return nodes[0]
        if "improve" in nodes:
            return "improve"
        return "discover"

    graph.add_conditional_edges(
        "gate1",
        after_gate1,
        {
            "improve": "improve",
            "discover": "discover",
            "end_no_action": "end_no_action",
        },
    )

    graph.add_edge("improve", "gate2")

    graph.add_conditional_edges(
        "gate2",
        route_after_gate2,
        {
            "improve": "improve",
            "discover": "discover",
            "end_no_action": "end_no_action",
        },
    )

    graph.add_edge("discover", "match")
    graph.add_edge("match", END)
    graph.add_edge("end_no_action", END)

    return graph.compile(checkpointer=checkpointer)


async def get_compiled_graph():
    if _compiled_graph is None:
        raise RuntimeError("LangGraph not initialized. Restart the API server.")
    return _compiled_graph


def set_compiled_graph(graph) -> None:
    global _compiled_graph
    _compiled_graph = graph
