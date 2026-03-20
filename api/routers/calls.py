import uuid

from fastapi import APIRouter, HTTPException

from api.db.connection import get_pool
from api.models.schemas import CallDetail, CallMetricsAggregated, CallSummary

router = APIRouter()


@router.get("", response_model=list[CallSummary])
async def list_calls(status: str | None = None, limit: int = 50, offset: int = 0):
    pool = await get_pool()
    query = "SELECT * FROM calls"
    params: list = []
    if status:
        query += " WHERE status = $1"
        params.append(status)
    query += " ORDER BY started_at DESC LIMIT $%d OFFSET $%d" % (
        len(params) + 1,
        len(params) + 2,
    )
    params.extend([limit, offset])
    rows = await pool.fetch(query, *params)
    return [dict(r) for r in rows]


@router.get("/metrics", response_model=CallMetricsAggregated)
async def get_call_metrics():
    pool = await get_pool()
    row = await pool.fetchrow("""
        SELECT
            COUNT(*) as total_calls,
            COUNT(*) FILTER (WHERE status = 'completed') as completed_calls,
            COUNT(*) FILTER (WHERE status = 'transferred') as transferred_calls,
            COUNT(*) FILTER (WHERE status = 'abandoned') as abandoned_calls,
            AVG(duration_seconds)::float as avg_duration_seconds,
            (SELECT AVG(total_latency_ms)::float FROM turn_metrics) as avg_total_latency_ms
        FROM calls
    """)
    total = row["total_calls"] or 0
    completed = row["completed_calls"] or 0
    return {
        **dict(row),
        "completion_rate": completed / total if total > 0 else 0.0,
    }


@router.get("/{call_id}", response_model=CallDetail)
async def get_call(call_id: uuid.UUID):
    pool = await get_pool()
    row = await pool.fetchrow("SELECT * FROM calls WHERE id = $1", call_id)
    if not row:
        raise HTTPException(status_code=404, detail="Call not found")
    form = await pool.fetchrow(
        "SELECT * FROM intake_forms WHERE call_id = $1", call_id
    )
    result = dict(row)
    result["intake_form"] = dict(form) if form else None
    return result
