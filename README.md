# SignalBrief

SignalBrief is a local-first AI strategy agent that converts a campaign brief request into a grounded strategy document. It combines internal knowledge-base retrieval (RAG), optional live competitor intelligence (Tavily), multi-turn conversation, and one-click Notion publishing.

Built for the 10kr AI Agent Engineer take-home assessment.

---

## What It Does

1. A user submits a campaign brief request (e.g. "Launch strategy for a premium non-alcoholic spirits brand entering the US market").
2. The agent classifies the request and routes it through a conditional graph:
   - If the request mentions competitors, market signals, or a launch — it runs **KB retrieval + live competitive scan**.
   - If it's a general strategy question — it runs **KB retrieval only**.
   - If it's a meta question ("what can you do?") — it **responds directly** without touching synthesis.
3. The agent synthesizes a grounded strategy brief using retrieved KB chunks and competitor signals as context.
4. The user can ask follow-up questions (revise, explain reasoning, show evidence) — classified by a heuristic-first intent classifier.
5. When the brief is ready, the user clicks **Write to Notion** — the agent generates a professional title and publishes.

---

## Architecture

### Agent Graph (LangGraph)

```
START → intake → planner
                   ├── respond_directly → direct_response → END
                   └── retrieve
                            ├── (retrieve_and_scan) → competitive_scan → synthesis
                            └── (retrieve_only) ──────────────────────→ synthesis
                                                                            ↓
                                                               grounding_check → publish → final_response → END
```

The graph uses `add_conditional_edges` — routing is real branching, not a linear chain. `respond_directly` exits before synthesis runs.

### Planner (Heuristic, Not LLM)

The planner uses keyword matching rather than an LLM call. This is a deliberate latency tradeoff: an LLM planner adds ~3–8s of overhead per request for a classification task that heuristics handle with near-identical accuracy on the expected input distribution.

- Contains `competitor / market / signals / launch / trend / landscape` → `retrieve_and_scan`
- Contains `what can you do / how does this work / what is signalbrief` → `respond_directly`
- Default → `retrieve_only`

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
| LLM — local | Ollama `qwen2.5:7b-instruct` |
| LLM — cloud (optional) | Gemini 2.0 Flash via `langchain-google-genai` |
| Embeddings | Ollama `nomic-embed-text` |
| Vector store | Chroma (local, no Docker) |
| Backend | FastAPI + Uvicorn |
| Frontend | React + Vite + TypeScript |
| Competitor signals | Tavily (live web search, falls back to local JSON) |
| Publishing | Notion API (manual, user-triggered) |

---

## Local Setup

### Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com) installed and running
- Node.js 18+ (for the frontend)

### 1. Pull the required Ollama models

```bash
ollama pull qwen2.5:7b-instruct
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

```bash
# Ollama (required)
OLLAMA_CHAT_MODEL=qwen2.5:7b-instruct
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
```

All optional integrations degrade gracefully:
- No Tavily key → uses `data/signals/signals.json` (local fallback)
- No Notion key → "Write to Notion" button is hidden
- No Gemini key → uses Ollama (default)

---

## Running Tests

```bash
.venv/bin/python -m pytest tests/ -v
```

14 tests across 5 files covering: planner routing, grounding check, heuristic follow-up classifier, KB chunking, and filename slugification.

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

- **Synthesis latency**: Local `qwen2.5:7b-instruct` takes ~40–45s per synthesis. The model is ~95% of total pipeline time — architecture overhead is ~2.5s. Switching to `llama3.2:3b` or enabling the Gemini integration reduces this significantly.
- **Session persistence**: Sessions are held in memory. Restarting the server loses sessions; the frontend handles this gracefully by retrying as a fresh request.
- **Intake parsing**: The intake node currently passes the raw query through. Brand, audience, and region are extracted implicitly by the LLM during synthesis rather than explicitly structured.
