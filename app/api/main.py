from __future__ import annotations

import logging
import os
import time

from fastapi import FastAPI
from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.conversation import handle_follow_up
from app.agents.graph import build_graph
from app.agents.prompts import SYSTEM_PROMPT, build_notion_title_prompt
from app.core.logging import configure_logging
from app.core.models import AgentState, ChatResponse, ConversationTurn
from app.core.config import get_settings
from app.services.ollama_client import get_chat_model
from app.services.session_store import create_session, get_session, save_session
from app.tools.adapters.notion_adapter import create_notion_page

configure_logging()
api_logger = logging.getLogger(__name__)

# Push LangSmith vars into os.environ so LangChain's tracer picks them up.
# pydantic-settings reads .env into the model but does not call os.putenv.
_settings = get_settings()
if _settings.langchain_tracing_v2:
    os.environ.setdefault("LANGCHAIN_TRACING_V2", _settings.langchain_tracing_v2)
if _settings.langchain_api_key:
    os.environ.setdefault("LANGCHAIN_API_KEY", _settings.langchain_api_key)
if _settings.langchain_project:
    os.environ.setdefault("LANGCHAIN_PROJECT", _settings.langchain_project)

app = FastAPI(title="SignalBrief API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


_FOLLOW_UP_SIGNALS = (
    "revise", "rewrite", "adapt", "change", "make this", "for a", "reframe", "update the brief",
    "evidence", "source", "what informed", "support", "reference", "show me", "where does", "based on",
    "why", "how did you", "explain", "reasoning", "what's the logic", "rationale", "justify",
)


def _is_follow_up_intent(message: str) -> bool:
    lower = message.lower()
    return any(s in lower for s in _FOLLOW_UP_SIGNALS)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/notion-publish")
def notion_publish(payload: dict) -> dict:
    settings = get_settings()
    if not settings.enable_notion or not settings.notion_api_key or not settings.notion_database_id:
        raise HTTPException(status_code=400, detail="Notion is not configured. Set ENABLE_NOTION, NOTION_API_KEY, and NOTION_DATABASE_ID in .env.")

    session_id = payload.get("session_id")
    if not session_id:
        raise HTTPException(status_code=422, detail="session_id is required.")

    session = get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")

    brief = session.agent_state.draft_brief
    if not brief:
        raise HTTPException(status_code=400, detail="No brief available to publish.")

    try:
        model = get_chat_model()
        title_response = model.invoke([
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=build_notion_title_prompt(brief)),
        ])
        title = (title_response.content if isinstance(title_response.content, str) else str(title_response.content)).strip()
    except Exception:
        api_logger.exception("Title generation failed — using fallback title.")
        title = "Strategy Brief"

    notion_url = create_notion_page(title=title, content=brief)
    api_logger.info("notion-publish title=%r url=%s", title, notion_url)
    return {"notion_url": notion_url, "title": title}


@app.post("/run")
def run_agent(payload: dict) -> dict:
    query = payload["query"]
    graph = build_graph()
    result = graph.invoke(AgentState(user_query=query).model_dump())
    return result


@app.post("/chat")
def chat(payload: dict) -> dict:
    query = payload["query"]
    session_id = payload.get("session_id")

    if session_id:
        session = get_session(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")

        # Only treat as a follow-up when there is an existing brief AND the message
        # clearly signals revision, evidence, or explanation intent.  Everything else
        # (research questions, new brief requests, ambiguous messages) runs the full
        # pipeline so the planner can route it correctly.
        is_follow_up = session.agent_state.draft_brief is not None and _is_follow_up_intent(query)
        if is_follow_up:
            t0 = time.perf_counter()
            response = handle_follow_up(session=session, user_message=query)
            save_session(session)
            api_logger.info("POST /chat follow-up total=%.3fs intent=%s", time.perf_counter() - t0, response.intent)
            return response.model_dump()

        t0 = time.perf_counter()
        graph = build_graph()
        result = graph.invoke(AgentState(user_query=query).model_dump())
        agent_state = AgentState.model_validate(result)
        api_logger.info("POST /chat pipeline (session) total=%.3fs", time.perf_counter() - t0)
        assistant_message = agent_state.draft_brief or agent_state.final_answer or "Brief generated."
        session.agent_state = agent_state
        session.conversation_history.append(ConversationTurn(role="user", content=query, intent="generate_brief"))
        session.conversation_history.append(ConversationTurn(role="assistant", content=assistant_message, intent="generate_brief"))
        save_session(session)
        return ChatResponse(
            session_id=session.session_id,
            intent="generate_brief",
            agent_state=session.agent_state,
            assistant_message=assistant_message,
            conversation_history=session.conversation_history,
        ).model_dump()

    t0 = time.perf_counter()
    graph = build_graph()
    result = graph.invoke(AgentState(user_query=query).model_dump())
    agent_state = AgentState.model_validate(result)
    api_logger.info("POST /chat generate total=%.3fs", time.perf_counter() - t0)
    assistant_message = agent_state.draft_brief or agent_state.final_answer or "Brief generated."
    session = create_session(agent_state=agent_state, user_message=query, assistant_message=assistant_message)
    return ChatResponse(
        session_id=session.session_id,
        intent="generate_brief",
        agent_state=session.agent_state,
        assistant_message=assistant_message,
        conversation_history=session.conversation_history,
    ).model_dump()
