"use client";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

interface LatencyData {
  name: string;
  value: number;
  fill: string;
}

export function LatencyChart({
  avgStt,
  avgLlm,
  avgTts,
}: {
  avgStt: number;
  avgLlm: number;
  avgTts: number;
}) {
  const data: LatencyData[] = [
    { name: "STT (Deepgram)", value: avgStt, fill: "#fbbf24" },
    { name: "LLM (Claude)", value: avgLlm, fill: "#60a5fa" },
    { name: "TTS (Cartesia)", value: avgTts, fill: "#34d399" },
    { name: "Total", value: avgStt + avgLlm + avgTts, fill: "#8b5cf6" },
  ];

  return (
    <ResponsiveContainer width="100%" height={200}>
      <BarChart data={data} layout="vertical">
        <XAxis type="number" unit="ms" />
        <YAxis type="category" dataKey="name" width={120} />
        <Tooltip formatter={(v) => `${v}ms`} />
        <Bar dataKey="value" radius={[0, 4, 4, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}
