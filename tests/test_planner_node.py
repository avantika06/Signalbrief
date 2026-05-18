from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

from app.agents.nodes import planner_node
from app.core.models import AgentState


def _mock_model(route: str, rationale: str = "test rationale") -> MagicMock:
    response = MagicMock()
    response.content = json.dumps({"route": route, "rationale": rationale})
    model = MagicMock()
    model.invoke.return_value = response
    return model


def _run(query: str, route: str = "retrieve_only") -> str:
    with patch("app.agents.nodes.get_chat_model", return_value=_mock_model(route)):
        result = planner_node(AgentState(user_query=query).model_dump())
    return result["route_choice"]


def test_routes_to_retrieve_and_scan():
    assert _run("Create a launch strategy with competitor signals", "retrieve_and_scan") == "retrieve_and_scan"


def test_routes_to_retrieve_only():
    assert _run("Write a strategy brief for a new skincare brand", "retrieve_only") == "retrieve_only"


def test_routes_to_respond_directly():
    assert _run("What can you do?", "respond_directly") == "respond_directly"


def test_planner_sets_rationale():
    with patch("app.agents.nodes.get_chat_model", return_value=_mock_model("retrieve_only", "KB is sufficient.")):
        result = planner_node(AgentState(user_query="build a brand brief").model_dump())
    assert result["planner_rationale"] == "KB is sufficient."


def test_fallback_on_llm_error():
    model = MagicMock()
    model.invoke.side_effect = RuntimeError("LLM unreachable")
    with patch("app.agents.nodes.get_chat_model", return_value=model):
        result = planner_node(AgentState(user_query="any query").model_dump())
    assert result["route_choice"] == "retrieve_only"
    assert "fallback" in result["planner_rationale"].lower()


def test_fallback_on_invalid_json():
    response = MagicMock()
    response.content = "not valid json"
    model = MagicMock()
    model.invoke.return_value = response
    with patch("app.agents.nodes.get_chat_model", return_value=model):
        result = planner_node(AgentState(user_query="any query").model_dump())
    assert result["route_choice"] == "retrieve_only"
    assert "fallback" in result["planner_rationale"].lower()


def test_fallback_on_unknown_route():
    with patch("app.agents.nodes.get_chat_model", return_value=_mock_model("nonexistent_route")):
        result = planner_node(AgentState(user_query="any query").model_dump())
    assert result["route_choice"] == "retrieve_only"
