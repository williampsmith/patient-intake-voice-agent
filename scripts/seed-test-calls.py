"""Seed test call data for dashboard development."""
import asyncio
import os
import uuid
from datetime import datetime, timedelta

import asyncpg

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://intake:intake@localhost:5432/patient_intake"
)


async def main():
    pool = await asyncpg.create_pool(DATABASE_URL)

    calls = [
        ("completed", 151, "+15551234567", None),
        ("completed", 198, "+15559876543", None),
        ("transferred", 192, "+15551112222", "Patient requested human for insurance question"),
        ("abandoned", 104, "+15553334444", None),
        ("completed", 167, "+15555556666", None),
    ]

    for status, duration, phone, reason in calls:
        started = datetime.now() - timedelta(hours=len(calls))
        call_id = await pool.fetchval(
            """INSERT INTO calls (phone_number, status, started_at, ended_at, duration_seconds, transfer_reason)
               VALUES ($1, $2, $3, $4, $5, $6) RETURNING id""",
            phone,
            status,
            started,
            started + timedelta(seconds=duration),
            duration,
            reason,
        )

        for role, content in [
            ("agent", "Hi, thank you for calling Springfield Spine Institute! I'm an AI assistant and I can help you get scheduled right away."),
            ("patient", "Hi, I'd like to schedule an appointment for lower back pain."),
            ("agent", "I'd be happy to help with that. Let me look into available appointments for you."),
        ]:
            t_id = await pool.fetchval(
                "INSERT INTO transcripts (call_id, role, content) VALUES ($1, $2, $3) RETURNING id",
                call_id,
                role,
                content,
            )
            if role == "agent":
                await pool.execute(
                    """INSERT INTO turn_metrics (call_id, transcript_id, stt_latency_ms, llm_latency_ms,
                       tts_latency_ms, total_latency_ms, llm_tokens_used, tool_calls_made, estimated_cost_cents)
                       VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)""",
                    call_id, t_id, 180, 320, 95, 595, 250, 1, 2,
                )

        print(f"Created call {call_id} ({status})")

    await pool.close()
    print("Done seeding test data.")


if __name__ == "__main__":
    asyncio.run(main())
