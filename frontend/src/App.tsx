import { FormEvent, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";

import BriefPreview from "./components/BriefPreview";
import { runSignalBrief } from "./lib/api";
import type { AgentResult, ChatResponse, ConversationTurn } from "./types";

interface AgentTrace {
  route: string | null;
  chunks: number;
  signals: number;
  intent: string | null;
}

const SUGGESTIONS = [
  "Why did you prioritize those channels?",
  "What evidence supports the messaging pillars?",
  "Revise this for a luxury audience instead.",
];

const ROUTE_LABELS: Record<string, string> = {
  retrieve_and_scan: "KB + Scan",
  retrieve_only: "KB only",
  respond_directly: "Direct",
};

export default function App() {
  const [input, setInput] = useState("");
  const [result, setResult] = useState<AgentResult | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [conversation, setConversation] = useState<ConversationTurn[]>([]);
  const [traces, setTraces] = useState<AgentTrace[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const threadRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (threadRef.current) {
      threadRef.current.scrollTop = threadRef.current.scrollHeight;
    }
  }, [conversation, isLoading]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = input.trim();
    if (!trimmed) return;
    setIsLoading(true);
    setError(null);
    try {
      const response = await runSignalBrief(trimmed, sessionId);
      applyResponse(response);
      setInput("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed.");
    } finally {
      setIsLoading(false);
    }
  }

  function applyResponse(response: ChatResponse) {
    setSessionId(response.session_id);
    setResult(response.agent_state);
    setConversation(response.conversation_history);
    setTraces((prev) => [
      ...prev,
      {
        route: response.agent_state.route_choice ?? null,
        chunks: response.agent_state.retrieved_context.length,
        signals: response.agent_state.competitive_signals.length,
        intent: response.intent ?? null,
      },
    ]);
  }

  // pair up turns: assistant messages indexed separately so traces align
  let assistantIndex = 0;

  return (
    <div className="app-shell">
      {/* ── top bar ── */}
      <header className="top-bar">
        <div className="top-bar__brand">
          <span className="top-bar__logo">◆</span>
          <span className="top-bar__name">SignalBrief</span>
          <span className="top-bar__tag">Local-first strategy intelligence</span>
        </div>
        {sessionId && (
          <span className="top-bar__session">
            Session <code>{sessionId.slice(0, 8)}</code>
          </span>
        )}
      </header>

      {/* ── main workspace ── */}
      <div className="main-workspace">

        {/* ── left: chat ── */}
        <div className="chat-column">
          <div className="conversation-thread" ref={threadRef}>
            {conversation.length === 0 && !isLoading ? (
              <div className="thread-empty">
                <p className="thread-empty__title">Start with a campaign request.</p>
                <p className="thread-empty__sub">
                  Describe a product, audience, and region. SignalBrief will retrieve
                  internal strategy knowledge, scan competitor signals, and return a
                  grounded brief you can revise through conversation.
                </p>
                <div className="suggestion-row suggestion-row--empty">
                  {SUGGESTIONS.map((s) => (
                    <button
                      key={s}
                      type="button"
                      className="suggestion-chip"
                      onClick={() => setInput(s)}
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            ) : null}

            {conversation.map((turn, idx) => {
              const isAssistant = turn.role === "assistant";
              const trace = isAssistant ? traces[assistantIndex] : null;
              if (isAssistant) assistantIndex++;

              return (
                <div key={idx}>
                  {isAssistant && trace && (
                    <div className="agent-trace">
                      {trace.route && (
                        <span className="agent-trace__pill agent-trace__pill--route">
                          {ROUTE_LABELS[trace.route] ?? trace.route}
                        </span>
                      )}
                      {trace.chunks > 0 && (
                        <span className="agent-trace__pill">
                          {trace.chunks} KB {trace.chunks === 1 ? "chunk" : "chunks"}
                        </span>
                      )}
                      {trace.signals > 0 && (
                        <span className="agent-trace__pill">
                          {trace.signals} {trace.signals === 1 ? "signal" : "signals"}
                        </span>
                      )}
                      {trace.intent && turn.intent !== "generate_brief" && (
                        <span className="agent-trace__pill agent-trace__pill--intent">
                          {turn.intent?.replace(/_/g, " ")}
                        </span>
                      )}
                    </div>
                  )}
                  <article className={`message-bubble message-bubble--${turn.role}`}>
                    <p className="message-bubble__meta">
                      {turn.role === "user" ? "You" : "SignalBrief"}
                    </p>
                    <div className="message-bubble__body prose">
                      <ReactMarkdown>{turn.content}</ReactMarkdown>
                    </div>
                  </article>
                </div>
              );
            })}

            {isLoading && (
              <div className="typing-indicator">
                <span /><span /><span />
              </div>
            )}
          </div>

          {/* ── suggestions (after first response) ── */}
          {sessionId && !isLoading && (
            <div className="suggestion-row">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  type="button"
                  className="suggestion-chip"
                  onClick={() => setInput(s)}
                >
                  {s}
                </button>
              ))}
            </div>
          )}

          {/* ── unified input ── */}
          <form className="chat-input" onSubmit={handleSubmit}>
            {error && <div className="error-banner">{error}</div>}
            <div className="chat-input__row">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    e.currentTarget.form?.requestSubmit();
                  }
                }}
                rows={2}
                placeholder={
                  sessionId
                    ? "Ask a follow-up, request evidence, or revise the brief…"
                    : "Describe the product, audience, region, and what kind of brief you need…"
                }
                disabled={isLoading}
              />
              <button type="submit" disabled={isLoading || !input.trim()}>
                {isLoading ? "…" : sessionId ? "Send" : "Generate"}
              </button>
            </div>
            <p className="chat-input__hint">
              {sessionId ? "Shift+Enter for newline" : "POST /chat · localhost:8000"}
            </p>
          </form>
        </div>

        {/* ── right: brief ── */}
        <div className="brief-column">
          {result?.grounding_notes.length ? (
            <section className="grounding-alert">
              <p className="eyebrow">Grounding Notes</p>
              <ul className="plain-list">
                {result.grounding_notes.map((note) => (
                  <li key={note}>{note}</li>
                ))}
              </ul>
            </section>
          ) : null}

          {result?.draft_brief ? (
            <BriefPreview content={result.draft_brief} sessionId={sessionId} />
          ) : (
            <div className="brief-empty">
              <span className="brief-empty__icon">◆</span>
              <p className="brief-empty__title">Your brief will appear here.</p>
              <p className="brief-empty__sub">
                It stays pinned as you revise through conversation.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
