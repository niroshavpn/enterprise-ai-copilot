const BASE = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";
const API_KEY = import.meta.env.VITE_API_KEY ?? "change-me";

export type Citation = {
  id: number;
  document: string;
  section: string | null;
  source_path: string;
  snippet: string;
};

export type AgentReply = {
  answer: string;
  citations: Citation[];
  tool_called: string | null;
  awaiting_confirmation: boolean;
};

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-API-Key": API_KEY },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`Request failed: ${res.status}`);
  return res.json() as Promise<T>;
}

export const sendMessage = (sessionId: string, message: string) =>
  post<AgentReply>("/agent/chat", { session_id: sessionId, message });

export const sendFeedback = (sessionId: string, message: string, rating: 1 | -1) =>
  post<{ status: string }>("/feedback", { session_id: sessionId, message, rating });