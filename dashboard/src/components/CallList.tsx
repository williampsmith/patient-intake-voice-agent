import Link from "next/link";
import { Badge } from "./ui/badge";
import type { CallSummary } from "../lib/api";

const STATUS_COLORS: Record<string, string> = {
  completed: "bg-green-100 text-green-700",
  transferred: "bg-yellow-100 text-yellow-700",
  abandoned: "bg-red-100 text-red-700",
  active: "bg-blue-100 text-blue-700",
};

function formatDuration(seconds: number | null): string {
  if (!seconds) return "-";
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export function CallList({ calls }: { calls: CallSummary[] }) {
  if (calls.length === 0) {
    return (
      <p className="text-slate-500 text-sm py-8 text-center">No calls yet.</p>
    );
  }

  return (
    <div className="divide-y">
      {calls.map((call) => (
        <Link
          key={call.id}
          href={`/calls/${call.id}`}
          className="flex items-center justify-between py-3 px-2 hover:bg-slate-50 rounded"
        >
          <div>
            <div className="font-medium text-sm">{call.phone_number}</div>
            <div className="text-xs text-slate-500">
              {new Date(call.started_at).toLocaleString()}
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Badge className={STATUS_COLORS[call.status] || ""}>
              {call.status}
            </Badge>
            <span className="text-sm text-slate-500 w-12 text-right">
              {formatDuration(call.duration_seconds)}
            </span>
          </div>
        </Link>
      ))}
    </div>
  );
}
