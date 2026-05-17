from app.agents.nodes import grounding_check_node
from app.core.models import AgentState, CompetitiveSignal, RetrievedChunk


def _make_state(**overrides) -> dict:
    base = AgentState(user_query="test query").model_dump()
    base.update(overrides)
    return base


def test_no_notes_when_context_and_signals_present():
    state = _make_state(
        route_choice="retrieve_and_scan",
        retrieved_context=[
            RetrievedChunk(source="kb/brief.md", document_type="template", content="content").model_dump()
        ],
        competitive_signals=[
            CompetitiveSignal(
                competitor="BrandX", theme="sustainability", channel_usage=["social"],
                creative_angle="eco", takeaway="go green"
            ).model_dump()
        ],
        draft_brief="## Objective\nLaunch the product.",
    )
    result = grounding_check_node(state)
    assert result["grounding_notes"] == []


def test_note_added_when_no_retrieved_context():
    state = _make_state(route_choice="retrieve_only", retrieved_context=[], draft_brief="some brief")
    result = grounding_check_node(state)
    assert any("No retrieved KB context" in note for note in result["grounding_notes"])


def test_note_added_when_scan_expected_but_missing():
    state = _make_state(
        route_choice="retrieve_and_scan",
        retrieved_context=[
            RetrievedChunk(source="kb/brief.md", document_type="template", content="content").model_dump()
        ],
        competitive_signals=[],
        draft_brief="some brief",
    )
    result = grounding_check_node(state)
    assert any("Competitive scan was expected" in note for note in result["grounding_notes"])


def test_note_added_for_placeholder_text():
    state = _make_state(
        route_choice="retrieve_only",
        retrieved_context=[
            RetrievedChunk(source="kb/brief.md", document_type="template", content="content").model_dump()
        ],
        draft_brief="This is a placeholder synthesis of the brief.",
    )
    result = grounding_check_node(state)
    assert any("placeholder synthesis" in note for note in result["grounding_notes"])
