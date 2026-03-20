import type { TranscriptEntry } from "../lib/api";

export function TranscriptView({
  entries,
}: {
  entries: TranscriptEntry[];
}) {
  return (
    <div className="space-y-3">
      {entries.map((entry) => (
        <div
          key={entry.id}
          className={`flex gap-3 ${entry.role === "agent" ? "" : "flex-row-reverse"}`}
        >
          <div
            className={`max-w-[70%] rounded-lg p-3 text-sm ${
              entry.role === "agent"
                ? "bg-blue-50 text-blue-900"
                : "bg-slate-100 text-slate-900"
            }`}
          >
            <div className="font-medium text-xs mb-1 opacity-60">
              {entry.role === "agent" ? "Agent" : "Patient"}
              {entry.metrics?.total_latency_ms && (
                <span className="ml-2 text-slate-400">
                  {entry.metrics.total_latency_ms}ms
                </span>
              )}
            </div>
            <div>{entry.content}</div>
          </div>
        </div>
      ))}
    </div>
  );
}
