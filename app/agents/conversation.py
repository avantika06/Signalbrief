from __future__ import annotations

import json
import logging
import time

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.prompts import (
    SYSTEM_PROMPT,
    build_evidence_prompt,
    build_explanation_prompt,
    build_follow_up_intent_prompt,
    build_revision_prompt,
)
from app.core.logging import log_timing
from app.core.models import (
    AgentState,
    ChatResponse,
    ConversationTurn,
    FollowUpDecision,
    OutputPaths,
    SessionData,
)
from app.services.ollama_client import get_chat_model
from app.tools.publish_brief import publish_brief

logger = logging.getLogger(__name__)


def _format_context(agent_state: AgentState) -> tuple[str, str]:
    retrieved_context = "\n\n".join(
        [
            f"Source: {chunk.source}\nType: {chunk.document_type}\nContent:\n{chunk.content}"
            for chunk in agent_state.retrieved_context
        ]
    ) or "No KB context available."
    competitive_signals = "\n\n".join(
        [
            (
                f"Competitor: {signal.competitor}\n"
                f"Theme: {signal.theme}\n"
                f"Channels: {', '.join(signal.channel_usage)}\n"
                f"Creative angle: {signal.creative_angle}\n"
                f"Timing: {signal.timing or 'unknown'}\n"
                f"Takeaway: {signal.takeaway}"
            )
            for signal in agent_state.competitive_signals
        ]
    ) or "No competitive signals available."
    return retrieved_context, competitive_signals


def _heuristic_classify(user_message: str) -> FollowUpDecision | None:
    lower = user_message.lower()
    revise_signals = ("revise", "rewrite", "adapt", "change", "make this", "for a", "reframe", "update the brief")
    evidence_signals = ("evidence", "source", "what informed", "support", "reference", "show me", "where does", "based on")
    explain_signals = ("why", "how did you", "explain", "reasoning", "what's the logic", "rationale", "justify")

    if any(s in lower for s in revise_signals):
        return FollowUpDecision(intent="revise_brief", rationale="Heuristic matched revision language.")
    if any(s in lower for s in evidence_signals):
        return FollowUpDecision(intent="show_evidence", rationale="Heuristic matched evidence language.")
    if any(s in lower for s in explain_signals):
        return FollowUpDecision(intent="explain_reasoning", rationale="Heuristic matched explanation language.")
    return None


def classify_follow_up(user_message: str, session: SessionData) -> FollowUpDecision:
    with log_timing(logger, "classify_follow_up"):
        heuristic = _heuristic_classify(user_message)
        if heuristic is not None:
            logger.info("classify_follow_up heuristic intent=%s", heuristic.intent)
            return heuristic

        prompt = build_follow_up_intent_prompt(user_message=user_message, current_brief=session.agent_state.draft_brief or "")
        try:
            model = get_chat_model()
            llm_start = time.perf_counter()
            response = model.invoke(
                [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)]
            )
            logger.info("classify_follow_up llm_invoke finished in %.2fs", time.perf_counter() - llm_start)
            text = response.content if isinstance(response.content, str) else str(response.content)
            decision = FollowUpDecision.model_validate(json.loads(text))
            logger.info("classify_follow_up llm intent=%s", decision.intent)
            return decision
        except Exception:
            logger.exception("Follow-up LLM classifier failed. Defaulting to explain_reasoning.")
            return FollowUpDecision(intent="explain_reasoning", rationale="LLM classifier failed; defaulted to explanation mode.")


def handle_follow_up(session: SessionData, user_message: str) -> ChatResponse:
    with log_timing(logger, "handle_follow_up"):
        decision = classify_follow_up(user_message=user_message, session=session)
        retrieved_context, competitive_signals = _format_context(session.agent_state)

        if decision.intent == "revise_brief":
            assistant_message = _revise_brief(session.agent_state, user_message, retrieved_context, competitive_signals)
            session.agent_state.draft_brief = assistant_message
            paths = publish_brief(f"revision-{session.agent_state.user_query}", assistant_message)
            session.agent_state.output_paths = (
                session.agent_state.output_paths.model_copy(
                    update={"markdown_path": paths["markdown_path"], "json_path": paths["json_path"]}
                )
                if session.agent_state.output_paths
                else OutputPaths(markdown_path=paths["markdown_path"], json_path=paths["json_path"])
            )
            session.agent_state.final_answer = "Brief revised using carried KB and competitive context."
        elif decision.intent == "show_evidence":
            assistant_message = _show_evidence(session.agent_state, user_message, retrieved_context, competitive_signals)
            session.agent_state.final_answer = assistant_message
        else:
            assistant_message = _explain_reasoning(session.agent_state, user_message, retrieved_context, competitive_signals)
            session.agent_state.final_answer = assistant_message

        session.conversation_history.append(ConversationTurn(role="user", content=user_message, intent=decision.intent))
        session.conversation_history.append(
            ConversationTurn(role="assistant", content=assistant_message, intent=decision.intent)
        )

        logger.info("handle_follow_up intent=%s history_turns=%s", decision.intent, len(session.conversation_history))
        return ChatResponse(
            session_id=session.session_id,
            intent=decision.intent,
            agent_state=session.agent_state,
            assistant_message=assistant_message,
            conversation_history=session.conversation_history,
        )


def _revise_brief(agent_state: AgentState, user_message: str, retrieved_context: str, competitive_signals: str) -> str:
    with log_timing(logger, "_revise_brief"):
        prompt = build_revision_prompt(
            user_message=user_message,
            current_brief=agent_state.draft_brief or "",
            retrieved_context=retrieved_context,
            competitive_signals=competitive_signals,
        )
        try:
            model = get_chat_model()
            llm_start = time.perf_counter()
            response = model.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)])
            logger.info("_revise_brief llm_invoke finished in %.2fs", time.perf_counter() - llm_start)
            return response.content if isinstance(response.content, str) else str(response.content)
        except Exception:
            logger.exception("_revise_brief model call failed.")
            return "Brief revision failed. The model is temporarily unavailable — please try again shortly."


def _show_evidence(agent_state: AgentState, user_message: str, retrieved_context: str, competitive_signals: str) -> str:
    with log_timing(logger, "_show_evidence"):
        prompt = build_evidence_prompt(
            user_message=user_message,
            current_brief=agent_state.draft_brief or "",
            retrieved_context=retrieved_context,
            competitive_signals=competitive_signals,
        )
        try:
            model = get_chat_model()
            llm_start = time.perf_counter()
            response = model.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)])
            logger.info("_show_evidence llm_invoke finished in %.2fs", time.perf_counter() - llm_start)
            return response.content if isinstance(response.content, str) else str(response.content)
        except Exception:
            logger.exception("_show_evidence model call failed.")
            return "Evidence lookup failed. The model is temporarily unavailable — please try again shortly."


def _explain_reasoning(
    agent_state: AgentState,
    user_message: str,
    retrieved_context: str,
    competitive_signals: str,
) -> str:
    with log_timing(logger, "_explain_reasoning"):
        prompt = build_explanation_prompt(
            user_message=user_message,
            current_brief=agent_state.draft_brief or "",
            retrieved_context=retrieved_context,
            competitive_signals=competitive_signals,
        )
        try:
            model = get_chat_model()
            llm_start = time.perf_counter()
            response = model.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)])
            logger.info("_explain_reasoning llm_invoke finished in %.2fs", time.perf_counter() - llm_start)
            return response.content if isinstance(response.content, str) else str(response.content)
        except Exception:
            logger.exception("_explain_reasoning model call failed.")
            return "Reasoning explanation failed. The model is temporarily unavailable — please try again shortly."
