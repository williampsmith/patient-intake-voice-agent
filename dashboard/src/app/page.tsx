"use client";

import { useEffect, useState } from "react";
import { MetricCard } from "../components/MetricCard";
import { CallList } from "../components/CallList";
import { LatencyChart } from "../components/LatencyChart";
import { api, type CallSummary, type CallMetrics } from "../lib/api";

export default function OverviewPage() {
  const [metrics, setMetrics] = useState<CallMetrics | null>(null);
  const [calls, setCalls] = useState<CallSummary[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getCallMetrics().then(setMetrics).catch(() => setError("API unavailable"));
    api.getCalls().then((c) => setCalls(c.slice(0, 10))).catch(() => {});
  }, []);

  if (error) {
    return (
      <div className="text-center py-20 text-slate-500">
        <p className="text-lg font-medium">Dashboard</p>
        <p className="text-sm mt-2">Connect the API at localhost:8002 to see live data.</p>
      </div>
    );
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Overview</h1>

      <div className="grid grid-cols-4 gap-4 mb-8">
        <MetricCard
          title="Total Calls"
          value={metrics?.total_calls?.toString() ?? "-"}
        />
        <MetricCard
          title="Completion Rate"
          value={metrics ? `${Math.round(metrics.completion_rate * 100)}%` : "-"}
          subtitle="Fully booked appointments"
        />
        <MetricCard
          title="Avg Duration"
          value={
            metrics?.avg_duration_seconds
              ? `${Math.floor(metrics.avg_duration_seconds / 60)}:${Math.round(metrics.avg_duration_seconds % 60).toString().padStart(2, "0")}`
              : "-"
          }
        />
        <MetricCard
          title="Transfer Rate"
          value={
            metrics && metrics.total_calls > 0
              ? `${Math.round((metrics.transferred_calls / metrics.total_calls) * 100)}%`
              : "-"
          }
        />
      </div>

      <div className="grid grid-cols-2 gap-6">
        <div className="bg-white rounded-lg p-4 shadow-sm border">
          <h2 className="font-bold mb-3">Recent Calls</h2>
          <CallList calls={calls} />
        </div>
        <div className="bg-white rounded-lg p-4 shadow-sm border">
          <h2 className="font-bold mb-3">Avg Latency</h2>
          <LatencyChart
            avgStt={180}
            avgLlm={320}
            avgTts={95}
          />
          <p className="text-xs text-slate-400 mt-2 text-center">
            Placeholder values — will update with real data from turn_metrics
          </p>
        </div>
      </div>
    </div>
  );
}
