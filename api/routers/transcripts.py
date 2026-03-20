import uuid

from fastapi import APIRouter

from api.db.connection import get_pool
from api.models.schemas import TranscriptEntry

router = APIRouter()


@router.get("/calls/{call_id}/transcript", response_model=list[TranscriptEntry])
async def get_transcript(call_id: uuid.UUID):
    pool = await get_pool()
    rows = await pool.fetch("""
        SELECT t.*, tm.stt_latency_ms, tm.llm_latency_ms, tm.tts_latency_ms,
               tm.total_latency_ms, tm.llm_tokens_used, tm.tool_calls_made,
               tm.estimated_cost_cents
        FROM transcripts t
        LEFT JOIN turn_metrics tm ON tm.transcript_id = t.id
        WHERE t.call_id = $1
        ORDER BY t.timestamp ASC
    """, call_id)
    results = []
    for r in rows:
        entry = {
            "id": r["id"],
            "role": r["role"],
            "content": r["content"],
            "timestamp": r["timestamp"],
            "metrics": None,
        }
        if r["total_latency_ms"] is not None:
            entry["metrics"] = {
                "stt_latency_ms": r["stt_latency_ms"],
                "llm_latency_ms": r["llm_latency_ms"],
                "tts_latency_ms": r["tts_latency_ms"],
                "total_latency_ms": r["total_latency_ms"],
                "llm_tokens_used": r["llm_tokens_used"],
                "tool_calls_made": r["tool_calls_made"],
                "estimated_cost_cents": r["estimated_cost_cents"],
            }
        results.append(entry)
    return results
