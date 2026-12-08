# SignalBrief

SignalBrief is an AI strategy agent that converts a campaign brief request into a grounded strategy document. It combines internal knowledge-base retrieval (RAG), optional live competitor intelligence (Tavily), multi-turn conversation, and one-click Notion publishing.

---
## 🎥 Demo

[![Watch SignalBrief Demo](https://img.youtube.com/vi/IVDRmxqmtHw/maxresdefault.jpg)](https://youtu.be/IVDRmxqmtHw)

1. A user submits a request — a campaign brief, a research question, or a meta question.
2. A heuristic planner classifies the request and routes it through a conditional graph:
   - **Research question** live web search → direct answer
   - **Brief with competitor context** → KB retrieval + live competitive scan → structured brief
   - **Brief without competitor context** → KB retrieval only → structured brief
   - **Meta question** ("What can you do?") → direct response, no retrieval
   - **Out of scope** → guardrail response, no model call
3. The agent synthesises a grounded strategy brief using a Chain-of-Thought step — it maps evidence to sources before writing each section.
4. The user can ask follow-up questions (revise, explain reasoning, show evidence) — classified by a heuristic-first intent classifier.
5. When the brief is ready, the user clicks **Write to Notion** — the agent generates a professional title and publishes.

---

## Architecture

### Agent Graph (LangGraph)

```
START → intake → planner
                   ├── respond_directly / out_of_scope → direct_response → END
                   └── retrieve
                            ├── (research)          → competitive_scan → research_answer → END
                            ├── (retrieve_and_scan) → competitive_scan → synthesis
                            └── (retrieve_only) ────────────────────→ synthesis
                                                                           ↓
                                                              grounding_check → publish → final_response → END
```

The graph uses `add_conditional_edges` throughout — routing is real branching, not a linear chain. Each exit point is distinct and only the nodes required for that route are executed.

### Planner (Heuristic Routing)

The planner uses lightweight keyword-based routing to choose one of the available graph paths. This keeps the first step fast and avoids paying for an extra model call before synthesis.
An earlier LLM-based planner was tested during development, but it added noticeable latency on the available hardware, so routing was moved to a deterministic planner while keeping the higher-value reasoning work in synthesis and follow-up generation.

- `research` — a marketing research question (brand positioning, market size, benchmarks, trends); runs Tavily with the raw query and returns a direct answer, not a brief
- `retrieve_and_scan` — a brief request that also needs live competitor or market context
- `retrieve_only` — a brief request that can be grounded from the internal KB alone
- `respond_directly` — a meta or conversational question about SignalBrief itself
- `out_of_scope` — anything outside marketing strategy, or a detected prompt injection attempt; returns a fixed guardrail message without calling the LLM

The chosen route is surfaced in the UI as an agent trace badge on every response.

### Chain-of-Thought Synthesis

Before writing each brief section the synthesis prompt requires an `## Evidence Summary` step — 3–5 bullets mapping each key insight to its KB source or competitive signal. This grounds every recommendation before it is written and makes the reasoning visible in the output. Claims unsupported by retrieved evidence are labelled `[Assumption]` inline.

### Guardrails

Two layers of protection:

- **Scope guardrail** — the planner routes anything outside marketing strategy to `out_of_scope`, which returns a fixed templated response without touching the LLM or KB.
- **Prompt injection protection** — the system prompt and planner prompt both explicitly instruct the model to ignore embedded instructions, role-change requests, or jailbreak attempts in user content or retrieved documents.

### Follow-up Classification

A heuristic classifier runs first on every follow-up message. Only if it finds no match does it fall back to an LLM classifier. In practice, ~90% of follow-ups are classified heuristically with no extra LLM call.

- `revise / rewrite / adapt / change` → `revise_brief`
- `evidence / source / reference / where does` → `show_evidence`
- `why / explain / reasoning / rationale` → `explain_reasoning`

### Knowledge Base

12 strategy documents, 42 chunks in Chroma, covering:
- Brand positioning and messaging frameworks
- Audience segmentation, budget allocation, creative principles
- Market entry framework
- Measurement and KPI framework
- 3 case studies: premium beverage launch, B2B SaaS rebrand, sustainable fashion UK launch

---

## Stack

| Layer | Technology |
|---|---|
| Agent orchestration | LangGraph (conditional edges) |
| LLM — default | Ollama `qwen2.5:3b-instruct` |
| LLM — cloud (optional) | Gemini 2.5 Flash Lite via `langchain-google-genai` |
| Embeddings | Ollama `nomic-embed-text` |
| Vector store | Chroma (local) |
| Backend | FastAPI + Uvicorn |
| Frontend | React + Vite + TypeScript |
| Competitor signals | Tavily (live web search, falls back to local JSON) |
| Publishing | Notion API (manual, user-triggered) |
| Observability | LangSmith (optional, env-var activated) |

---

## Stack Decisions

**LangGraph** was chosen for orchestration because it makes the agent's decision points explicit and testable. Each node is an isolated function, edges are typed, and the routing logic lives in one place rather than scattered across prompt chains. It also makes the graph inspectable — you can log every state transition.

**Chroma** was chosen for the vector store because it runs fully in-process with no Docker dependency, persists to disk, and integrates directly with LangChain embeddings. It removes significant setup friction for evaluators while keeping retrieval simple and inspectable.

**Ollama** is the default LLM runtime. It supports model swapping via a single env variable and allows the system to run end-to-end without an external API key.

**On local LLM latency:** The project was developed and tested on a CPU-only Mac (Apple Silicon, no GPU offload for these model sizes). Development started with `qwen2.5:7b-instruct`, but the system latency was too high for the available hardware, so the default was changed to `qwen2.5:3b-instruct`. Ollama remains the default runtime, while Gemini is available as an optional faster path for testing and demo recording.

We benchmarked both paths on the same brief to understand the tradeoff:

| | Ollama `qwen2.5:7b-instruct` | Gemini `2.0-flash` |
|---|---|---|
| Total latency | ~202s | ~8.6s |
| Brief structure | Complete, well-organised | Complete, well-organised |
| Competitor specificity | Broader category-level signals | Named specific brands (Ghia, Aplós, Lyre's) |
| Messaging depth | Solid strategic pillars | More occasion-specific framing |
| Speedup | — | 23x faster |

Both produce usable strategy briefs. Gemini's speed advantage makes it the better choice for faster testing and demos. The optional `GEMINI_API_KEY` override exists for this reason, while Ollama remains the default path for normal runs.

---

## Local Setup

### Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com) installed and running
- Node.js 18+ (for the frontend)

### 1. Pull the required Ollama models

```bash
ollama pull qwen2.5:3b-instruct
ollama pull nomic-embed-text
```

### 2. Install Python dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,remote]"
```

### 3. Configure environment

```bash
cp .env.example .env
```

Open `.env` and set the required values (see **Environment Variables** below).

### 4. Ingest the knowledge base

```bash
.venv/bin/python -c "from app.kb.ingest import ingest_kb; ingest_kb()"
```

### 5. Run the backend

```bash
.venv/bin/uvicorn app.api.main:app --reload
```

### 6. Run the frontend (new terminal)

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173).

---

## Environment Variables

For step-by-step instructions on getting optional keys and IDs, see [api-keys.md](api-keys.md).

```bash
# Ollama (required)
OLLAMA_CHAT_MODEL=qwen2.5:3b-instruct
OLLAMA_EMBED_MODEL=nomic-embed-text
OLLAMA_BASE_URL=http://localhost:11434

# Gemini (optional — replaces Ollama for chat when set)
GEMINI_API_KEY=AIza...
GEMINI_MODEL=gemini-2.0-flash

# Tavily (optional — live competitor signals, falls back to local JSON)
ENABLE_TAVILY=true
TAVILY_API_KEY=tvly-...

# Notion (optional — publish brief via UI button)
ENABLE_NOTION=true
NOTION_API_KEY=secret_...
NOTION_DATABASE_ID=<32-char page ID from your Notion page URL>

# LangSmith (optional — LLM observability)
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=ls__...
LANGCHAIN_PROJECT=signalbrief
```

All optional integrations degrade gracefully:
- No Tavily key → uses `data/signals/signals.json` (local fallback)
- No Notion key → "Write to Notion" button is hidden
- No Gemini key → uses Ollama (default)
- No LangSmith key → tracing is skipped; no impact on behaviour

---

## Running Tests

```bash
.venv/bin/python -m pytest tests/ -v
```

17 tests across 5 files covering: heuristic planner routing, grounding check, heuristic follow-up classifier, KB chunking, and filename slugification.

---

## Demo Prompts

**Full pipeline** (KB retrieval + live competitor scan):
> Create a launch strategy brief for a premium non-alcoholic aperitif brand entering the US market, targeting style-conscious millennial women in New York and Los Angeles. Include messaging pillars, channel mix, and competitor signals.

**KB only**:
> Write a brand strategy brief for a sustainable athleisure label launching in the UK, targeting Gen Z men aged 18–25. Focus on positioning, messaging pillars, and channel mix.

**Follow-up — revision**:
> Revise this for a Gen Z audience in college towns instead.

**Follow-up — evidence**:
> What evidence from the knowledge base supports the channel mix recommendation?

**Follow-up — reasoning**:
> Why did you prioritise those messaging pillars?

**Meta** (skips synthesis entirely):
> What can you do?

---

## Known Limitations

- **Ollama latency on CPU-only hardware**: The project started on `qwen2.5:7b-instruct`, but generation time was too high on the available machine, so the default was changed to `qwen2.5:3b-instruct`. Even after that change, synthesis remains the main latency bottleneck. Gemini is kept as an optional faster testing path, while Ollama remains the default runtime.
- **Session persistence**: Sessions are held in memory. Restarting the server loses sessions; the frontend handles this gracefully by retrying as a fresh request.
- **Intake parsing**: The intake node passes the raw query through without structured extraction. Brand, audience, and region are handled implicitly by the LLM during synthesis rather than explicitly parsed upstream.
