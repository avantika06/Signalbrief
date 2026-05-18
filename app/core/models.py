from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


RouteChoice = Literal["retrieve_only", "retrieve_and_scan", "respond_directly", "out_of_scope", "research"]
FollowUpIntent = Literal["generate_brief", "revise_brief", "show_evidence", "explain_reasoning"]


class ParsedRequest(BaseModel):
    brand_or_product: str | None = None
    audience: str | None = None
    objective: str | None = None
    region: str | None = None
    deliverable: str = "strategy brief"


class RetrievedChunk(BaseModel):
    source: str
    document_type: str
    content: str
    chunk_id: str | None = None
    score: float | None = None


class CompetitiveSignal(BaseModel):
    competitor: str
    theme: str
    channel_usage: list[str] = Field(default_factory=list)
    creative_angle: str
    timing: str | None = None
    takeaway: str


class OutputPaths(BaseModel):
    markdown_path: str | None = None
    json_path: str | None = None
    notion_url: str | None = None


class AgentState(BaseModel):
    user_query: str
    parsed_request: ParsedRequest | None = None
    route_choice: RouteChoice | None = None
    planner_rationale: str | None = None
    retrieved_context: list[RetrievedChunk] = Field(default_factory=list)
    competitive_signals: list[CompetitiveSignal] = Field(default_factory=list)
    draft_brief: str | None = None
    grounding_notes: list[str] = Field(default_factory=list)
    output_paths: OutputPaths | None = None
    final_answer: str | None = None
    step_timings: dict[str, float] = Field(default_factory=dict)


class ConversationTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    intent: FollowUpIntent | None = None


class FollowUpDecision(BaseModel):
    intent: FollowUpIntent
    rationale: str


class SessionData(BaseModel):
    session_id: str
    agent_state: AgentState
    conversation_history: list[ConversationTurn] = Field(default_factory=list)


class ChatResponse(BaseModel):
    session_id: str
    intent: FollowUpIntent
    agent_state: AgentState
    assistant_message: str
    conversation_history: list[ConversationTurn]
