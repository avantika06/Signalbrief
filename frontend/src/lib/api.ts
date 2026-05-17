import type { ChatResponse, NotionPublishResponse } from "../types";

const API_BASE_URL = "http://127.0.0.1:8000";

export async function runSignalBrief(query: string, sessionId?: string | null): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, session_id: sessionId }),
  });

  // Session expired (server restarted) — retry as a fresh request
  if (response.status === 404 && sessionId) {
    const retry = await fetch(`${API_BASE_URL}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
    });
    if (!retry.ok) throw new Error(`Request failed with status ${retry.status}`);
    return (await retry.json()) as ChatResponse;
  }

  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`);
  }

  return (await response.json()) as ChatResponse;
}

export async function publishToNotion(sessionId: string): Promise<NotionPublishResponse> {
  const response = await fetch(`${API_BASE_URL}/notion-publish`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId }),
  });

  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error((body as { detail?: string }).detail ?? `Request failed with status ${response.status}`);
  }

  return (await response.json()) as NotionPublishResponse;
}
