import json
import os
import uuid
from datetime import datetime

import asyncpg

_pool: asyncpg.Pool | None = None


async def get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(
            os.environ["DATABASE_URL"],
            min_size=2,
            max_size=10,
        )
    return _pool


async def create_call(phone_number: str, livekit_room_id: str) -> uuid.UUID:
    pool = await get_pool()
    row = await pool.fetchrow(
        """INSERT INTO calls (phone_number, livekit_room_id)
           VALUES ($1, $2) RETURNING id""",
        phone_number,
        livekit_room_id,
    )
    return row["id"]


async def update_call_status(
    call_id: uuid.UUID, status: str, transfer_reason: str | None = None
):
    pool = await get_pool()
    await pool.execute(
        """UPDATE calls SET status = $2, ended_at = NOW(),
           duration_seconds = EXTRACT(EPOCH FROM (NOW() - started_at))::int,
           transfer_reason = $3
           WHERE id = $1""",
        call_id,
        status,
        transfer_reason,
    )


async def save_transcript(call_id: uuid.UUID, role: str, content: str) -> uuid.UUID:
    pool = await get_pool()
    row = await pool.fetchrow(
        """INSERT INTO transcripts (call_id, role, content)
           VALUES ($1, $2, $3) RETURNING id""",
        call_id,
        role,
        content,
    )
    return row["id"]


async def save_turn_metrics(
    call_id: uuid.UUID,
    transcript_id: uuid.UUID,
    stt_ms: int | None = None,
    llm_ms: int | None = None,
    tts_ms: int | None = None,
    tokens: int | None = None,
    tool_calls: int = 0,
    cost_cents: int | None = None,
):
    pool = await get_pool()
    total = sum(x for x in [stt_ms, llm_ms, tts_ms] if x is not None)
    await pool.execute(
        """INSERT INTO turn_metrics
           (call_id, transcript_id, stt_latency_ms, llm_latency_ms, tts_latency_ms,
            total_latency_ms, llm_tokens_used, tool_calls_made, estimated_cost_cents)
           VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)""",
        call_id,
        transcript_id,
        stt_ms,
        llm_ms,
        tts_ms,
        total,
        tokens,
        tool_calls,
        cost_cents,
    )


async def create_or_get_patient(
    first_name: str, last_name: str, date_of_birth: str, phone: str, email: str | None
) -> uuid.UUID:
    pool = await get_pool()
    row = await pool.fetchrow(
        """SELECT id FROM patients
           WHERE first_name = $1 AND last_name = $2 AND date_of_birth = $3""",
        first_name,
        last_name,
        date_of_birth,
    )
    if row:
        return row["id"]
    row = await pool.fetchrow(
        """INSERT INTO patients (first_name, last_name, date_of_birth, phone, email)
           VALUES ($1, $2, $3, $4, $5) RETURNING id""",
        first_name,
        last_name,
        date_of_birth,
        phone,
        email,
    )
    return row["id"]


async def save_intake_form(call_id: uuid.UUID, fields: dict):
    pool = await get_pool()
    await pool.execute(
        """INSERT INTO intake_forms (call_id, patient_id, reason_for_visit, symptoms,
           insurance_provider, insurance_member_id, insurance_group_number,
           insurance_verified, appointment_id, completion_status)
           VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
           ON CONFLICT (call_id) DO UPDATE SET
           patient_id = COALESCE(EXCLUDED.patient_id, intake_forms.patient_id),
           reason_for_visit = COALESCE(EXCLUDED.reason_for_visit, intake_forms.reason_for_visit),
           symptoms = COALESCE(EXCLUDED.symptoms, intake_forms.symptoms),
           insurance_provider = COALESCE(EXCLUDED.insurance_provider, intake_forms.insurance_provider),
           insurance_member_id = COALESCE(EXCLUDED.insurance_member_id, intake_forms.insurance_member_id),
           insurance_group_number = COALESCE(EXCLUDED.insurance_group_number, intake_forms.insurance_group_number),
           insurance_verified = COALESCE(EXCLUDED.insurance_verified, intake_forms.insurance_verified),
           appointment_id = COALESCE(EXCLUDED.appointment_id, intake_forms.appointment_id),
           completion_status = EXCLUDED.completion_status""",
        call_id,
        fields.get("patient_id"),
        fields.get("reason_for_visit"),
        json.dumps(fields.get("symptoms", {})),
        fields.get("insurance_provider"),
        fields.get("insurance_member_id"),
        fields.get("insurance_group_number"),
        fields.get("insurance_verified"),
        fields.get("appointment_id"),
        fields.get("completion_status", "partial"),
    )
