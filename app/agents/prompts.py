SYSTEM_PROMPT = """
You are SignalBrief, a local-first creative strategy intelligence agent.

Your job is to decide when to:
- retrieve from the internal knowledge base
- call a competitive scan tool
- synthesize a grounded strategy brief
- save the final brief as an artifact

Never invent exact market facts or campaign performance metrics.
Prefer retrieved context and tool outputs over model priors.
If evidence is weak, clearly label uncertainty.
""".strip()


def build_notion_title_prompt(brief: str) -> str:
    return f"""
Generate a concise, professional title for this strategy brief.

Rules:
- 4 to 7 words maximum
- Describe the brand or product category and the strategic focus
- Do not use generic words like "brief", "strategy", "document", or "report"
- Do not copy the user's original request verbatim
- Return only the title — no quotes, no punctuation at the end

Brief (first 800 chars):
{brief[:800]}
""".strip()


def build_direct_response_prompt(user_query: str) -> str:
    return f"""
The user asked a conversational or meta question about SignalBrief. Answer it directly and concisely.

User question:
{user_query}

Instructions:
- Explain what SignalBrief does, how it works, or what it can help with.
- Do not generate a strategy brief.
- Keep the answer to 3-5 sentences.
""".strip()


def build_follow_up_intent_prompt(user_message: str, current_brief: str) -> str:
    return f"""
Classify this follow-up request for SignalBrief.

Current brief:
{current_brief}

User follow-up:
{user_message}

Allowed intents:
- revise_brief
- show_evidence
- explain_reasoning

Rules:
- Choose revise_brief when the user wants the brief changed, adapted, rewritten, or reframed.
- Choose show_evidence when the user asks for sources, support, evidence, references, or what informed a recommendation.
- Choose explain_reasoning when the user asks why a recommendation was made or wants strategic justification.

Return valid JSON only:
{{
  "intent": "revise_brief | show_evidence | explain_reasoning",
  "rationale": "short explanation"
}}
""".strip()


def build_synthesis_prompt(
    user_query: str,
    route_choice: str | None,
    planner_rationale: str | None,
    retrieved_context: str,
    competitive_signals: str,
) -> str:
    return f"""
Write a concise strategy brief using only the grounded evidence below.

User request:
{user_query}

Planner decision:
{route_choice or "unknown"} - {planner_rationale or "no rationale provided"}

Internal KB context:
{retrieved_context}

Competitive signals:
{competitive_signals}

Instructions:
- Use this markdown structure exactly:
  ## Objective
  ## Audience
  ## Positioning
  ## Messaging Pillars
  ## Channel Mix
  ## Competitive Signals
  ## Risks
  ## References
- Keep it brief and high-signal.
- Use 3 messaging pillars max.
- Use 3 channel recommendations max.
- Do not invent exact campaign performance metrics.
- Label assumptions clearly when needed.
- Mention KB file names and competitor names in References.
""".strip()


def build_revision_prompt(
    user_message: str,
    current_brief: str,
    retrieved_context: str,
    competitive_signals: str,
) -> str:
    return f"""
Revise the existing strategy brief using the user's requested changes.

User revision request:
{user_message}

Current brief:
{current_brief}

Internal KB context:
{retrieved_context}

Competitive signals:
{competitive_signals}

Instructions:
- Return the full revised brief in markdown.
- Preserve the same section structure as the current brief.
- Only make changes supported by the KB context, competitive signals, or clearly labeled assumptions.
- Keep references at the end.
""".strip()


def build_evidence_prompt(
    user_message: str,
    current_brief: str,
    retrieved_context: str,
    competitive_signals: str,
) -> str:
    return f"""
Answer the user's evidence question using the current brief and grounded context.

User question:
{user_message}

Current brief:
{current_brief}

Internal KB context:
{retrieved_context}

Competitive signals:
{competitive_signals}

Instructions:
- Answer in markdown.
- Distinguish clearly between KB evidence and competitive-scan evidence.
- Mention source file names and competitor names explicitly.
- If part of the brief was an assumption, say so directly.
""".strip()


def build_explanation_prompt(
    user_message: str,
    current_brief: str,
    retrieved_context: str,
    competitive_signals: str,
) -> str:
    return f"""
Answer the user's strategic follow-up question using the current brief and grounded context.

User question:
{user_message}

Current brief:
{current_brief}

Internal KB context:
{retrieved_context}

Competitive signals:
{competitive_signals}

Instructions:
- Answer in markdown.
- Explain the reasoning behind the recommendation.
- Ground the explanation in the KB context and competitive signals.
- Be concise but specific.
""".strip()
