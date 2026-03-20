const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8002";

export interface CallSummary {
  id: string;
  phone_number: string;
  status: "active" | "completed" | "transferred" | "abandoned";
  started_at: string;
  ended_at: string | null;
  duration_seconds: number | null;
  transfer_reason: string | null;
}

export interface TranscriptEntry {
  id: string;
  role: "agent" | "patient";
  content: string;
  timestamp: string;
  metrics: TurnMetrics | null;
}

export interface TurnMetrics {
  stt_latency_ms: number | null;
  llm_latency_ms: number | null;
  tts_latency_ms: number | null;
  total_latency_ms: number | null;
  llm_tokens_used: number | null;
  tool_calls_made: number | null;
  estimated_cost_cents: number | null;
}

export interface CallMetrics {
  total_calls: number;
  completed_calls: number;
  transferred_calls: number;
  abandoned_calls: number;
  avg_duration_seconds: number | null;
  avg_total_latency_ms: number | null;
  completion_rate: number;
}

export interface KnowledgeDocument {
  id: string;
  filename: string;
  doc_type: string;
  chunk_count: number;
  indexed_at: string;
}

async function fetchApi<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, init);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export const api = {
  getCalls: (status?: string) =>
    fetchApi<CallSummary[]>(`/calls${status ? `?status=${status}` : ""}`),

  getCall: (id: string) => fetchApi<CallSummary>(`/calls/${id}`),

  getCallMetrics: () => fetchApi<CallMetrics>("/calls/metrics"),

  getTranscript: (callId: string) =>
    fetchApi<TranscriptEntry[]>(`/calls/${callId}/transcript`),

  getDocuments: () => fetchApi<KnowledgeDocument[]>("/knowledge/documents"),

  searchKnowledge: (query: string, docType?: string) =>
    fetchApi<any[]>("/knowledge/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, doc_type: docType }),
    }),
};
