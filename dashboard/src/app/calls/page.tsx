"use client";

import { useEffect, useState } from "react";
import { CallList } from "../../components/CallList";
import { api, type CallSummary } from "../../lib/api";

export default function CallHistoryPage() {
  const [calls, setCalls] = useState<CallSummary[]>([]);
  const [filter, setFilter] = useState<string>("");

  useEffect(() => {
    api.getCalls(filter || undefined).then(setCalls).catch(() => {});
  }, [filter]);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Call History</h1>
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="border rounded-md px-3 py-1.5 text-sm"
        >
          <option value="">All statuses</option>
          <option value="completed">Completed</option>
          <option value="transferred">Transferred</option>
          <option value="abandoned">Abandoned</option>
          <option value="active">Active</option>
        </select>
      </div>
      <div className="bg-white rounded-lg p-4 shadow-sm border">
        <CallList calls={calls} />
      </div>
    </div>
  );
}
