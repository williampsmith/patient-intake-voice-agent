# Patient Intake Voice Agent — Design Spec

**Date:** 2026-03-18
**Status:** Draft
**Scope:** Voice-first MVP prototype for automated patient intake

## Overview

An AI-powered voice agent that conducts new patient intake for medical clinics (e.g., a spine surgery institute) over the phone. The agent collects patient information, verifies insurance, searches clinic knowledge bases, and books appointments — all through natural conversation. Patients can request a human at any point via warm transfer.

This is a **prototype** to validate the concept. It uses synthetic data, defers HIPAA compliance infrastructure, and targets a single clinic workflow.

## Goals

- Validate that AI voice intake can feel natural and complete the job in under 3 minutes
- Demonstrate real-time tool calling (insurance verification, scheduling, knowledge search) during conversation
- Provide a monitoring dashboard for reviewing agent performance
- Build with swappable components to iterate on STT/LLM/TTS choices

## Non-Goals (Deferred)

- Multi-tenancy / multi-clinic support
- HIPAA compliance infrastructure (BAAs, audit logs, encryption at rest)
- Real EHR integration (using mock APIs)
- Web-based intake channel (voice-first MVP only)
- Production deployment and scaling

## Architecture

### Stack

| Component | Technology | Role |
|-----------|-----------|------|
| Telephony | Telnyx | PSTN to SIP trunk |
| Media server | LiveKit (Cloud for prototype) | WebRTC SFU + SIP bridge |
| Voice agent | LiveKit Agents (Python) | Orchestrates STT → LLM → TTS |
| STT | Deepgram Nova-3 | Real-time streaming transcription |
| LLM | Claude Sonnet (Anthropic API) | Conversation logic + tool calling |
| TTS | Cartesia Sonic | Natural speech synthesis (~90ms TTFA) |
| Backend API | FastAPI (Python) | Business logic, state, data access |
| Knowledge | Chroma + embeddings | RAG over clinic documents |
| EHR integration | Mock API (FastAPI) | Simulated scheduling, insurance, providers |
| Dashboard | Next.js (TypeScript) | Call review, transcripts, metrics |
| Observability | Langfuse | LLM tracing, cost tracking, latency |
| Database | PostgreSQL | Persistent storage for all data |

### System Flow

1. Patient calls Telnyx phone number
2. Telnyx routes via SIP trunk to LiveKit Server
3. LiveKit creates a room and dispatches the intake agent
4. Agent joins the room as a participant, receives audio via WebRTC
5. Audio flows through the VoicePipelineAgent: Deepgram (STT) → Claude (LLM) → Cartesia (TTS)
6. Claude makes tool calls to backend services as needed (scheduling, insurance, knowledge search)
7. On warm transfer: agent adds human participant to the LiveKit room, briefs them, then drops
8. Call data (transcript, form data, metrics) persisted to PostgreSQL throughout

### Why LiveKit Agents

- **Built-in transformer-based turn detection** — handles pauses and interruptions better than VAD silence thresholds, important for medical intake where patients pause to recall information
- **Less boilerplate** — VoicePipelineAgent bundles the STT → LLM → TTS chain; ~40-60 lines vs ~100-150 for equivalent Pipecat setup
- **Built-in scaling** — agent dispatching and room management handled by framework
- **SIP bridge** — native support for inbound SIP from Telnyx
- **Plugin system** — swap Deepgram/Claude/Cartesia via plugin configuration
- **`before_llm_cb` callback** — intercept transcripts before LLM processing (for future PII handling if needed)

## Conversation Flow

### Phase 1: Greeting (Value-First)

The greeting leads with patient benefit, not AI disclosure:

> "Hi, thank you for calling Springfield Spine Institute! I'm an AI assistant and I can help you get scheduled right away — most patients are booked in under 3 minutes, no hold times. I can also check your insurance coverage while we talk. And if at any point you'd prefer to speak with someone on our team, just let me know and I'll connect you right away. This call is recorded for quality purposes. What brings you in today?"

**Design rationale:** The AI disclosure is present but embedded naturally after the warm greeting, not leading the conversation. Leading with value (speed, no hold times, real-time insurance check) before mentioning the safety net (human available anytime) reduces immediate opt-out. The "ask for a human anytime" assurance paradoxically reduces transfer requests — patients feel less trapped.

### Phase 2: Patient Identification

- Collects: full name, date of birth, phone number, email
- Conversational, not a rigid form read-out
- Tool call: `lookup_patient` to check if returning patient

### Phase 3: Reason for Visit

- Open-ended: "What brings you in today?"
- Follow-up questions based on response (pain location, duration, severity)
- Tool call: `search_knowledge` for relevant clinic services
- Agent explains what the clinic can offer based on symptoms

### Phase 4: Insurance & Coverage

- Collects: insurance provider, member ID, group number
- Tool call: `verify_insurance` to check eligibility
- Confirms coverage or explains next steps if pending

### Phase 5: Scheduling

- Asks for preferred dates/times and provider preference
- Tool call: `check_availability` for open slots
- Presents options conversationally: "Dr. Smith has openings Tuesday at 10 and Thursday at 2"
- Tool call: `book_appointment` once patient confirms

### Phase 6: Wrap-Up & Confirmation

- Summarizes: appointment date/time, provider, location, what to bring
- Tool call: `search_knowledge` for pre-visit instructions
- Tool call: `send_confirmation` via SMS/email
- Asks if patient has any other questions

### Escape Hatches (Any Point)

- **Patient requests human** → Warm transfer with conversation context summary
- **Agent detects confusion** (3+ failed attempts to understand) → Proactive offer to transfer
- **Medical urgency** (emergency symptoms described) → Advise to call 911, transfer to staff

### Agent Personality & Guardrails

**The agent SHOULD:**
- Be warm, professional, patient — like a good front desk staff member
- Adapt pace to the caller (slower for elderly patients)
- Confirm information back naturally: "Got it, so your date of birth is March 5th, 1978"
- Handle interruptions gracefully
- Acknowledge when it doesn't know something
- Proactively offer to transfer if struggling

**The agent MUST NOT:**
- Provide medical advice or diagnoses
- Speculate about conditions or treatments
- Disclose other patients' information
- Make promises about insurance coverage
- Rush through the conversation
- Refuse to transfer to a human when asked

## Data Model

### PostgreSQL Tables

**calls**
- `id` (uuid, PK), `phone_number`, `status` (active | completed | transferred | abandoned), `started_at`, `ended_at`, `duration_seconds`, `transfer_reason` (nullable), `livekit_room_id`

**patients**
- `id` (uuid, PK), `first_name`, `last_name`, `date_of_birth`, `phone`, `email` (nullable), `created_at`

**intake_forms**
- `id` (uuid, PK), `call_id` (FK → calls), `patient_id` (FK → patients), `reason_for_visit`, `symptoms` (jsonb), `insurance_provider`, `insurance_member_id`, `insurance_group_number`, `insurance_verified` (boolean), `appointment_id` (nullable), `completion_status` (partial | complete), `collected_at`

**transcripts**
- `id` (uuid, PK), `call_id` (FK → calls), `role` (agent | patient), `content`, `timestamp`

**turn_metrics**
- `id` (uuid, PK), `call_id` (FK → calls), `transcript_id` (FK → transcripts), `stt_latency_ms`, `llm_latency_ms`, `tts_latency_ms`, `total_latency_ms`, `llm_tokens_used`, `tool_calls_made`, `estimated_cost_cents`

Per-turn granularity enables both the transcript viewer's latency annotations and aggregated per-call metrics on the overview dashboard.

**knowledge_documents**
- `id` (uuid, PK), `filename`, `doc_type` (policy | faq | provider_info | procedure), `content_hash`, `chunk_count`, `indexed_at`

## Agent Tools

Eight tools available to Claude during conversation:

| Tool | Category | Params | Returns | When |
|------|----------|--------|---------|------|
| `lookup_patient` | EHR Mock | first_name, last_name, date_of_birth | Patient record or null | After collecting identity |
| `search_knowledge` | RAG | query, doc_type (optional) | Top-k document chunks with source | Patient asks about services/policies |
| `verify_insurance` | EHR Mock | provider_name, member_id, group_number | { eligible, plan_type, copay_estimate, notes } | After collecting insurance details |
| `check_availability` | EHR Mock | provider_name (opt), date_range_start, date_range_end, visit_type | List of available slots | Patient wants to schedule |
| `book_appointment` | EHR Mock | patient_id, slot_id, visit_type, notes | { confirmation_number, provider, datetime, location } | Patient confirms a slot |
| `send_confirmation` | Messaging | patient_id, channel (sms/email), appointment_details | { sent, channel } | After booking |
| `transfer_to_human` | Telephony | reason, conversation_summary, data_collected_so_far | { transfer_initiated } | Patient requests or agent detects need |
| `save_intake_progress` | Internal | call_id, fields_collected (jsonb) | { saved } | After each completed phase — survives dropped calls |

## Monitoring Dashboard

### Pages

**Overview** — Key metrics (today's calls, completion rate, avg duration, transfer rate), recent calls list with status, per-component latency breakdown (STT/LLM/TTS/end-to-end), flagged issues.

**Call History** — Searchable/filterable list of all calls. Filter by status, date range, duration, provider. Click to open transcript + collected data. CSV export.

**Transcript Viewer** — Full conversation with agent/patient turns. Tool calls shown inline with results. Collected form data sidebar. Latency annotations per turn.

**Knowledge Base** — List of indexed documents with status. Upload new documents (PDF, text). Test search queries against the index. View chunk previews.

### Observability Stack

- **Dashboard** (Next.js) — operational/clinical view of calls and metrics
- **Langfuse** — LLM-level observability: traces, token costs, latency distributions, prompt versioning

## Project Structure

```
patient-intake/
├── agent/                       # Python — voice agent
│   ├── main.py                  # LiveKit agent entrypoint
│   ├── intake_agent.py          # VoicePipelineAgent setup + tool defs
│   ├── prompts/
│   │   └── system_prompt.py     # Agent personality + conversation guide
│   ├── tools/
│   │   ├── patient_lookup.py
│   │   ├── insurance.py
│   │   ├── scheduling.py
│   │   ├── knowledge.py
│   │   ├── messaging.py
│   │   └── transfer.py
│   ├── services/
│   │   ├── rag.py               # Chroma + embedding logic
│   │   └── db.py                # PostgreSQL connection
│   ├── pyproject.toml
│   └── Dockerfile
│
├── api/                         # Python — backend API
│   ├── main.py                  # FastAPI entrypoint
│   ├── routers/
│   │   ├── calls.py
│   │   ├── transcripts.py
│   │   ├── knowledge.py
│   │   └── patients.py
│   ├── models/
│   │   └── schemas.py           # Pydantic models
│   ├── db/
│   │   ├── migrations/          # Alembic
│   │   └── connection.py
│   ├── pyproject.toml
│   └── Dockerfile
│
├── mock-ehr/                    # Python — simulated EHR
│   ├── main.py
│   ├── data/
│   │   ├── providers.json
│   │   ├── schedules.json
│   │   └── insurance_plans.json
│   └── Dockerfile
│
├── dashboard/                   # TypeScript — Next.js UI
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx         # Overview
│   │   │   ├── calls/
│   │   │   │   ├── page.tsx     # Call history
│   │   │   │   └── [id]/
│   │   │   │       └── page.tsx # Transcript viewer
│   │   │   └── knowledge/
│   │   │       └── page.tsx     # Knowledge base
│   │   ├── components/
│   │   │   ├── MetricCard.tsx
│   │   │   ├── CallList.tsx
│   │   │   ├── TranscriptView.tsx
│   │   │   └── LatencyChart.tsx
│   │   └── lib/
│   │       └── api.ts
│   ├── package.json
│   └── Dockerfile
│
├── knowledge/                   # Clinic documents for RAG
│   ├── policies/
│   ├── procedures/
│   ├── faqs/
│   └── providers/
│
├── docker-compose.yml           # All services + PostgreSQL + Chroma
├── .env.example
└── README.md
```

## Dependencies

### agent/ (Python 3.12+)
- livekit-agents — voice pipeline framework
- livekit-plugins-deepgram — STT plugin
- livekit-plugins-anthropic — Claude LLM plugin
- livekit-plugins-cartesia — TTS plugin
- chromadb — vector search client
- openai — for text-embedding-3-small embeddings (used by Chroma)
- langfuse — LLM observability
- asyncpg — PostgreSQL async driver

### api/ (Python 3.12+)
- fastapi + uvicorn — API server
- asyncpg — PostgreSQL async driver
- alembic — database migrations
- pydantic — data validation

### dashboard/ (Node 20+)
- next 15 — React framework (App Router)
- tailwindcss — styling
- shadcn/ui — component library
- recharts — charts
- @tanstack/react-query — data fetching

### Infrastructure (Docker Compose)
- PostgreSQL 16
- Chroma (vector DB container)
- Langfuse (self-hosted, optional — can use cloud)
- LiveKit Server (optional — can use LiveKit Cloud)

## External Services & Cost

| Service | Free Tier | Prototype Cost |
|---------|-----------|---------------|
| Telnyx | Pay-as-you-go | ~$1-5/mo |
| LiveKit Cloud | Free tier | Free |
| Deepgram | $200 free credits | Free for months |
| Anthropic (Claude) | $5 free credits | ~$5-15/mo |
| Cartesia | Free tier | Free / minimal |
| Langfuse | 50K events/mo free | Free |

**Estimated total: ~$5-20/month** at prototype call volumes.

## Compliance Notes

### Prototype Phase (Synthetic Data)
- No BAAs required — all data is synthetic/fake
- No HIPAA constraints on tooling choices
- Recording disclosure still included in greeting (good practice)

### Production Readiness (Deferred)
- BAAs required with: Anthropic (or via AWS Bedrock), Deepgram, Telnyx, cloud hosting
- Encryption: AES-256 at rest, TLS 1.2+ in transit
- Access controls: RBAC + MFA for any system touching PHI
- Audit logging: every PHI access logged
- Call recording consent: varies by state (one-party vs two-party)
- AWS Bedrock recommended path for Claude BAA (click-to-sign, no enterprise negotiation)

## Future Considerations

- **Keragon integration** — no-code HIPAA-compliant workflow automation platform could replace mock EHR with real EHR connectors for post-call data syncing (scheduling confirmation, form data into EHR, follow-up messages). Mid-call real-time queries (insurance verification, availability checks) would likely remain as direct API calls.
- **Web intake channel** — add browser-based chat/form intake using the same backend and knowledge services
- **Multi-clinic support** — tenant-specific configuration, knowledge bases, and branding
- **PII handling** — if needed, use Deepgram's built-in redaction or AWS Comprehend Medical via `before_llm_cb` callback; standard path is BAAs, not redaction
