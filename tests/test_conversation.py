from app.agents.conversation import _heuristic_classify


def test_revise_signals():
    assert _heuristic_classify("Revise this for a luxury audience").intent == "revise_brief"
    assert _heuristic_classify("Rewrite the brief for B2B").intent == "revise_brief"
    assert _heuristic_classify("Adapt it for the European market").intent == "revise_brief"
    assert _heuristic_classify("Change the messaging pillars").intent == "revise_brief"


def test_evidence_signals():
    assert _heuristic_classify("What evidence supports the channel mix?").intent == "show_evidence"
    assert _heuristic_classify("What are the sources for this?").intent == "show_evidence"
    assert _heuristic_classify("Show me the references").intent == "show_evidence"


def test_explain_signals():
    assert _heuristic_classify("Why did you prioritize creator partnerships?").intent == "explain_reasoning"
    assert _heuristic_classify("Explain the reasoning behind the positioning").intent == "explain_reasoning"
    assert _heuristic_classify("How did you arrive at this channel mix?").intent == "explain_reasoning"


def test_no_match_returns_none():
    assert _heuristic_classify("Tell me more about this") is None
    assert _heuristic_classify("Sounds good") is None
