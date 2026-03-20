"use client";

import { useEffect, useState, use } from "react";
import { TranscriptView } from "../../../components/TranscriptView";
import { api, type CallSummary, type TranscriptEntry } from "../../../lib/api";
import { Badge } from "../../../components/ui/badge";

export default function CallDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id: callId } = use(params);
  const [call, setCall] = useState<CallSummary | null>(null);
  const [transcript, setTranscript] = useState<TranscriptEntry[]>([]);

  useEffect(() => {
    api.getCall(callId).then(setCall).catch(() => {});
    api.getTranscript(callId).then(setTranscript).catch(() => {});
  }, [callId]);

  if (!call) return <div className="text-slate-500">Loading...</div>;

  return (
    <div>
      <div className="flex items-center gap-3 mb-6">
        <h1 className="text-2xl font-bold">{call.phone_number}</h1>
        <Badge>{call.status}</Badge>
        {call.duration_seconds && (
          <span className="text-sm text-slate-500">
            {Math.floor(call.duration_seconds / 60)}:
            {(call.duration_seconds % 60).toString().padStart(2, "0")}
          </span>
        )}
      </div>

      <div className="bg-white rounded-lg p-6 shadow-sm border">
        <h2 className="font-bold mb-4">Transcript</h2>
        {transcript.length > 0 ? (
          <TranscriptView entries={transcript} />
        ) : (
          <p className="text-slate-500 text-sm">No transcript available.</p>
        )}
      </div>
    </div>
  );
}
