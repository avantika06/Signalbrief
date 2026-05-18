from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from app.agents.nodes import (
    competitive_scan_node,
    direct_response_node,
    final_response_node,
    grounding_check_node,
    intake_node,
    planner_node,
    publish_node,
    research_answer_node,
    retrieve_node,
    synthesis_node,
)


def _route_after_planner(state: dict) -> str:
    if state.get("route_choice") in {"respond_directly", "out_of_scope"}:
        return "direct_response"
    return "retrieve"


def _route_after_retrieve(state: dict) -> str:
    if state.get("route_choice") in {"retrieve_and_scan", "research"}:
        return "competitive_scan"
    return "synthesis"


def _route_after_scan(state: dict) -> str:
    if state.get("route_choice") == "research":
        return "research_answer"
    return "synthesis"


def build_graph():
    graph = StateGraph(dict)

    graph.add_node("intake", intake_node)
    graph.add_node("planner", planner_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("competitive_scan", competitive_scan_node)
    graph.add_node("synthesis", synthesis_node)
    graph.add_node("grounding_check", grounding_check_node)
    graph.add_node("publish", publish_node)
    graph.add_node("final_response", final_response_node)
    graph.add_node("direct_response", direct_response_node)
    graph.add_node("research_answer", research_answer_node)

    graph.add_edge(START, "intake")
    graph.add_edge("intake", "planner")

    graph.add_conditional_edges("planner", _route_after_planner, {
        "direct_response": "direct_response",
        "retrieve": "retrieve",
    })

    graph.add_edge("direct_response", END)

    graph.add_conditional_edges("retrieve", _route_after_retrieve, {
        "competitive_scan": "competitive_scan",
        "synthesis": "synthesis",
    })

    graph.add_conditional_edges("competitive_scan", _route_after_scan, {
        "research_answer": "research_answer",
        "synthesis": "synthesis",
    })

    graph.add_edge("research_answer", END)
    graph.add_edge("synthesis", "grounding_check")
    graph.add_edge("grounding_check", "publish")
    graph.add_edge("publish", "final_response")
    graph.add_edge("final_response", END)

    return graph.compile()
