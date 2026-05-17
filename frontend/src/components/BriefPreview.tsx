import { useState } from "react";
import ReactMarkdown from "react-markdown";

import { publishToNotion } from "../lib/api";

interface BriefPreviewProps {
  content: string;
  sessionId: string | null;
}

export default function BriefPreview({ content, sessionId }: BriefPreviewProps) {
  const [copied, setCopied] = useState(false);
  const [notionState, setNotionState] = useState<
    { status: "idle" } | { status: "loading" } | { status: "done"; url: string; title: string } | { status: "error"; message: string }
  >({ status: "idle" });

  function handleCopy() {
    navigator.clipboard.writeText(content).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    });
  }

  async function handleNotionPublish() {
    if (!sessionId) return;
    setNotionState({ status: "loading" });
    try {
      const result = await publishToNotion(sessionId);
      setNotionState({ status: "done", url: result.notion_url, title: result.title });
    } catch (err) {
      setNotionState({
        status: "error",
        message: err instanceof Error ? err.message : "Notion publish failed.",
      });
    }
  }

  return (
    <div className="brief-preview">
      <div className="brief-preview__header">
        <div>
          <p className="eyebrow">Current Brief</p>
          <h2>Strategy Brief</h2>
        </div>
        <div className="brief-preview__actions">
          <button type="button" className="brief-copy-btn" onClick={handleCopy}>
            {copied ? "Copied" : "Copy"}
          </button>
          {notionState.status === "done" ? (
            <a
              href={notionState.url}
              target="_blank"
              rel="noreferrer"
              className="brief-notion-btn brief-notion-btn--done"
              title={notionState.title}
            >
              View in Notion ↗
            </a>
          ) : (
            <button
              type="button"
              className="brief-notion-btn"
              onClick={handleNotionPublish}
              disabled={!sessionId || notionState.status === "loading"}
            >
              {notionState.status === "loading" ? "Publishing…" : "Write to Notion"}
            </button>
          )}
        </div>
      </div>

      {notionState.status === "error" && (
        <p className="brief-notion-error">{notionState.message}</p>
      )}

      {notionState.status === "done" && (
        <p className="brief-notion-success">
          Published as <em>"{notionState.title}"</em>
        </p>
      )}

      <div className="brief-preview__body prose">
        <ReactMarkdown>{content}</ReactMarkdown>
      </div>
    </div>
  );
}
