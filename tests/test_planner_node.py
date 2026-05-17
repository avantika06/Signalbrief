from app.agents.nodes import planner_node
from app.core.models import AgentState


def _run(query: str) -> str:
    state = AgentState(user_query=query).model_dump()
    result = planner_node(state)
    return result["route_choice"]


def test_scan_keywords_route_to_retrieve_and_scan():
    assert _run("Create a launch strategy with competitor signals") == "retrieve_and_scan"
    assert _run("What is the competitive landscape for EVs?") == "retrieve_and_scan"
    assert _run("Show me market trends for premium beverages") == "retrieve_and_scan"


def test_plain_brief_request_routes_to_retrieve_only():
    assert _run("Write a strategy brief for a new skincare brand") == "retrieve_only"
    assert _run("Give me a campaign brief for a B2B SaaS product") == "retrieve_only"


def test_meta_questions_route_to_respond_directly():
    assert _run("What can you do?") == "respond_directly"
    assert _run("How does this work?") == "respond_directly"
    assert _run("What is SignalBrief?") == "respond_directly"


def test_planner_sets_rationale():
    state = AgentState(user_query="launch campaign with market signals").model_dump()
    result = planner_node(state)
    assert result["planner_rationale"]
