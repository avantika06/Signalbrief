from __future__ import annotations

from uuid import uuid4

from app.core.models import AgentState, ConversationTurn, SessionData

_SESSIONS: dict[str, SessionData] = {}


def create_session(agent_state: AgentState, user_message: str, assistant_message: str) -> SessionData:
    session_id = str(uuid4())
    session = SessionData(
        session_id=session_id,
        agent_state=agent_state,
        conversation_history=[
            ConversationTurn(role="user", content=user_message, intent="generate_brief"),
            ConversationTurn(role="assistant", content=assistant_message, intent="generate_brief"),
        ],
    )
    _SESSIONS[session_id] = session
    return session


def get_session(session_id: str) -> SessionData | None:
    return _SESSIONS.get(session_id)


def save_session(session: SessionData) -> SessionData:
    _SESSIONS[session.session_id] = session
    return session
