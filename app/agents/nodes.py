from __future__ import annotations

import json
import logging
from pathlib import Path
import time

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.prompts import (
    SYSTEM_PROMPT,
    build_direct_response_prompt,
    build_planner_prompt,
    build_research_answer_prompt,
    build_synthesis_prompt,
)
from app.core.models import AgentState, CompetitiveSignal, OutputPaths, ParsedRequest
from app.kb.retriever import retrieve_context
from app.services.ollama_client import get_chat_model
from app.tools.competitive_scan import run_competitive_scan
from app.tools.publish_brief import publish_brief

logger = logging.getLogger(__name__)


def _t() -> float:
    return time.perf_counter()


def intake_node(state: dict) -> dict:
    t0 = _t()
    current = AgentState.model_validate(state)
    current.parsed_request = ParsedRequest(
        brand_or_product=current.user_query,
        objective="strategy brief generation",
    )
    current.step_timings["intake"] = round(_t() - t0, 3)
    return current.model_dump()


def planner_node(state: dict) -> dict:
    t0 = _t()
    current = AgentState.model_validate(state)
    prompt = build_planner_prompt(current.user_query)

    try:
        model = get_chat_model()
        llm_start = _t()
        response = model.invoke([HumanMessage(content=prompt)])
        llm_elapsed = round(_t() - llm_start, 3)
        current.step_timings["planner_llm"] = llm_elapsed

        content = response.content if isinstance(response.content, str) else str(response.content)
        content = content.strip()
        if content.startswith("```"):
            content = "\n".join(content.split("\n")[1:]).rstrip("` \n")

        parsed = json.loads(content)
        route = parsed.get("route", "retrieve_only")
        rationale = parsed.get("rationale", "")

        if route not in {"respond_directly", "retrieve_only", "retrieve_and_scan", "out_of_scope", "research"}:
            logger.warning("planner returned unknown route=%r — defaulting to retrieve_only", route)
            route = "retrieve_only"
            rationale = f"Unrecognised route in LLM response — defaulting to retrieve_only."

        current.route_choice = route
        current.planner_rationale = rationale

    except Exception:
        logger.exception("Planner LLM call failed — falling back to retrieve_only.")
        current.route_choice = "retrieve_only"
        current.planner_rationale = "Planner fallback: defaulted to retrieve_only after LLM error."

    current.step_timings["planner"] = round(_t() - t0, 3)
    logger.info("planner route=%s rationale=%r", current.route_choice, current.planner_rationale)
    return current.model_dump()


def retrieve_node(state: dict) -> dict:
    t0 = _t()
    current = AgentState.model_validate(state)
    if current.route_choice in {"retrieve_only", "retrieve_and_scan", "research"}:
        current.retrieved_context = retrieve_context(current.user_query)
    elapsed = round(_t() - t0, 3)
    current.step_timings["retrieve"] = elapsed
    logger.info("retrieve chunks=%s elapsed=%.3fs", len(current.retrieved_context), elapsed)
    return current.model_dump()


def competitive_scan_node(state: dict) -> dict:
    t0 = _t()
    current = AgentState.model_validate(state)
    current.competitive_signals = [
        CompetitiveSignal.model_validate(item)
        for item in run_competitive_scan(
            current.parsed_request,
            current.user_query,
            research_mode=(current.route_choice == "research"),
        )
    ]
    elapsed = round(_t() - t0, 3)
    current.step_timings["competitive_scan"] = elapsed
    logger.info("competitive_scan signals=%s elapsed=%.3fs", len(current.competitive_signals), elapsed)
    return current.model_dump()


def direct_response_node(state: dict) -> dict:
    t0 = _t()
    current = AgentState.model_validate(state)

    if current.route_choice == "out_of_scope":
        current.final_answer = (
            "SignalBrief only answers questions related to marketing strategy, brand positioning, "
            "campaign planning, audience segmentation, channel mix, and competitive intelligence. "
            "Please ask a question in one of those areas and I'll do my best to help."
        )
        current.step_timings["direct_response"] = round(_t() - t0, 3)
        return current.model_dump()

    prompt = build_direct_response_prompt(current.user_query)
    try:
        model = get_chat_model()
        llm_start = _t()
        response = model.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)])
        llm_elapsed = round(_t() - llm_start, 3)
        logger.info("direct_response llm=%.3fs", llm_elapsed)
        current.final_answer = response.content if isinstance(response.content, str) else str(response.content)
        current.step_timings["direct_response_llm"] = llm_elapsed
    except Exception:
        logger.exception("direct_response_node model call failed.")
        current.final_answer = (
            "SignalBrief is a strategy intelligence agent. Give it a campaign request and it will "
            "retrieve internal strategy knowledge, optionally scan competitor signals, and generate "
            "a grounded strategy brief you can revise through conversation."
        )
    current.step_timings["direct_response"] = round(_t() - t0, 3)
    return current.model_dump()


def synthesis_node(state: dict) -> dict:
    t0 = _t()
    current = AgentState.model_validate(state)

    retrieved_context = "\n\n".join(
        f"{chunk.source}: {chunk.content[:450]}" for chunk in current.retrieved_context
    ) or "No KB context available."

    competitive_signals = "\n\n".join(
        f"{s.competitor}: {s.theme}; channels={', '.join(s.channel_usage)}; angle={s.creative_angle}; takeaway={s.takeaway}"
        for s in current.competitive_signals
    ) or "No competitive signals available."

    prompt = build_synthesis_prompt(
        user_query=current.user_query,
        route_choice=current.route_choice,
        planner_rationale=current.planner_rationale,
        retrieved_context=retrieved_context,
        competitive_signals=competitive_signals,
    )
    prompt_chars = len(prompt)

    try:
        model = get_chat_model()
        llm_start = _t()
        response = model.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)])
        llm_elapsed = round(_t() - llm_start, 3)
        current.draft_brief = response.content if isinstance(response.content, str) else str(response.content)
        output_chars = len(current.draft_brief)
        current.step_timings["synthesis_llm"] = llm_elapsed
        logger.info(
            "synthesis llm=%.3fs prompt_chars=%d output_chars=%d",
            llm_elapsed, prompt_chars, output_chars,
        )
    except Exception as exc:
        logger.exception("Synthesis model call failed.")
        current.draft_brief = (
            "# Strategy Brief\n\n## Campaign Objective\n"
            f"{current.user_query}\n\n## Risks And Unknowns\n"
            f"Synthesis failed: {exc}\n\n## References\n"
            + "\n".join(f"- {chunk.source}" for chunk in current.retrieved_context)
        )

    current.step_timings["synthesis"] = round(_t() - t0, 3)
    return current.model_dump()


def grounding_check_node(state: dict) -> dict:
    t0 = _t()
    current = AgentState.model_validate(state)
    notes: list[str] = []

    if not current.retrieved_context:
        notes.append("No retrieved KB context was attached to the brief.")
    if current.route_choice == "retrieve_and_scan" and not current.competitive_signals:
        notes.append("Competitive scan was expected but returned no signals.")
    if current.draft_brief and "placeholder synthesis" in current.draft_brief.lower():
        notes.append("Draft still contains placeholder synthesis text.")

    current.grounding_notes = notes
    current.step_timings["grounding_check"] = round(_t() - t0, 3)
    return current.model_dump()


def publish_node(state: dict) -> dict:
    t0 = _t()
    current = AgentState.model_validate(state)
    if current.draft_brief is None:
        current.step_timings["publish"] = round(_t() - t0, 3)
        return current.model_dump()

    try:
        paths = publish_brief(current.user_query, current.draft_brief)
        current.output_paths = OutputPaths(
            markdown_path=str(Path(paths["markdown_path"])),
            json_path=str(Path(paths["json_path"])),
            notion_url=paths.get("notion_url"),
        )
        logger.info("publish markdown=%s", current.output_paths.markdown_path)
    except Exception:
        logger.exception("publish_node failed — brief could not be saved to disk.")
        current.grounding_notes = list(current.grounding_notes or []) + [
            "Brief could not be saved: publish tool failed."
        ]

    current.step_timings["publish"] = round(_t() - t0, 3)
    return current.model_dump()


def research_answer_node(state: dict) -> dict:
    t0 = _t()
    current = AgentState.model_validate(state)

    retrieved_context = "\n\n".join(
        f"{chunk.source}: {chunk.content[:450]}" for chunk in current.retrieved_context
    ) or "No KB context available."

    competitive_signals = "\n\n".join(
        f"{s.competitor}: {s.theme}; channels={', '.join(s.channel_usage)}; angle={s.creative_angle}; takeaway={s.takeaway}"
        for s in current.competitive_signals
    ) or "No competitive signals available."

    prompt = build_research_answer_prompt(
        user_query=current.user_query,
        retrieved_context=retrieved_context,
        competitive_signals=competitive_signals,
    )

    try:
        model = get_chat_model()
        llm_start = _t()
        response = model.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)])
        llm_elapsed = round(_t() - llm_start, 3)
        current.final_answer = response.content if isinstance(response.content, str) else str(response.content)
        current.step_timings["research_answer_llm"] = llm_elapsed
        logger.info("research_answer llm=%.3fs", llm_elapsed)
    except Exception:
        logger.exception("research_answer_node model call failed.")
        current.final_answer = "Research answer generation failed. Please try rephrasing your question."

    current.step_timings["research_answer"] = round(_t() - t0, 3)
    return current.model_dump()


def final_response_node(state: dict) -> dict:
    t0 = _t()
    current = AgentState.model_validate(state)

    summary_parts = [
        f"Route: {current.route_choice}",
        f"Retrieved chunks: {len(current.retrieved_context)}",
        f"Competitive signals: {len(current.competitive_signals)}",
    ]
    if current.output_paths:
        summary_parts.append(f"Markdown: {current.output_paths.markdown_path}")
    if current.grounding_notes:
        summary_parts.append(f"Grounding notes: {' | '.join(current.grounding_notes)}")
    current.final_answer = "\n".join(summary_parts)

    current.step_timings["final_response"] = round(_t() - t0, 3)

    # ── pipeline timing summary ──────────────────────────────────────────────
    timings = current.step_timings
    total = sum(v for k, v in timings.items() if "_llm" not in k)
    rows = "  ".join(f"{k}={v:.3f}s" for k, v in timings.items())
    logger.info("PIPELINE TRACE  %s  |  total=%.3fs", rows, total)

    return current.model_dump()
