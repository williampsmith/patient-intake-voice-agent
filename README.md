# Patient Intake Voice Agent

An AI-powered voice agent that automates new patient intake for medical clinics (such as a spine surgery institute) over the phone. A patient calls the clinic's phone number and speaks with an AI assistant that collects their information, verifies insurance, searches clinic knowledge bases, and books an appointment — all through natural conversation.

This is a **prototype** built to validate the concept. It uses synthetic data and defers HIPAA compliance infrastructure to a production phase.

## How It Works

When a patient calls:

1. **Telnyx** receives the phone call and routes it via SIP to a **LiveKit** media server
2. **LiveKit Agents** orchestrates a real-time voice pipeline: **Deepgram** transcribes the patient's speech, **Claude** (Anthropic) generates conversational responses with tool calling, and **Cartesia** synthesizes natural-sounding speech back to the patient
3. During the conversation, Claude makes tool calls to backend services — looking up the patient in the EHR, verifying insurance eligibility, searching clinic documents for answers to questions, checking appointment availability, and booking slots
4. The patient can request a human at any point, triggering a **warm transfer** where the AI briefs the staff member on what's been discussed
5. All conversation data (transcripts, collected form data, latency metrics) is persisted to **PostgreSQL** and visible in a **Next.js monitoring dashboard**

### The Conversation Flow

The agent guides patients through a natural intake conversation:

- **Greeting** — Leads with value (speed, no hold times, real-time insurance check) and discloses it's an AI assistant
- **Patient identification** — Collects name, DOB, contact info; checks if they're a returning patient
- **Reason for visit** — Open-ended conversation with follow-ups; searches clinic knowledge for relevant services
- **Insurance verification** — Collects and verifies insurance details in real-time
- **Scheduling** — Presents available slots conversationally and books the appointment
- **Wrap-up** — Summarizes everything, provides pre-visit instructions, sends confirmation via SMS/email

### Key Components

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Voice pipeline | LiveKit Agents | Orchestrates STT → LLM → TTS in real time |
| Speech-to-text | Deepgram Nova-3 | Streaming transcription with ~180ms latency |
| Conversation AI | Claude Sonnet | Natural dialogue with tool calling for business logic |
| Text-to-speech | Cartesia Sonic | Natural voice synthesis with ~90ms time-to-first-audio |
| Telephony | Telnyx | PSTN phone number → SIP trunk |
| Knowledge search | Chroma + OpenAI embeddings | RAG over clinic documents (FAQs, policies, procedures) |
| EHR integration | Mock FastAPI service | Simulated scheduling, insurance verification, patient lookup |
| Monitoring | Next.js dashboard | Call history, transcripts, latency metrics, knowledge base management |
| Data store | PostgreSQL | Calls, patients, intake forms, transcripts, per-turn metrics |

## Quick Start

1. **Clone and set up environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys (see below)
   ```

2. **Start infrastructure:**
   ```bash
   docker compose up -d postgres chroma mock-ehr api
   ```

3. **Seed knowledge base:**
   ```bash
   python scripts/seed-knowledge.py
   ```

4. **Run the voice agent (requires LiveKit Cloud):**
   ```bash
   cd agent
   cp ../.env .env.local
   python main.py dev
   ```

5. **Start the dashboard:**
   ```bash
   cd dashboard
   npm install && npm run dev
   # Open http://localhost:3000
   ```

## Required API Keys

| Service | Sign Up | Free Tier |
|---------|---------|-----------|
| [LiveKit Cloud](https://cloud.livekit.io) | Required | Free tier |
| [Deepgram](https://deepgram.com) | Required | $200 free credits |
| [Anthropic](https://console.anthropic.com) | Required | $5 free credits |
| [Cartesia](https://cartesia.ai) | Required | Free tier |
| [OpenAI](https://platform.openai.com) | Required (embeddings only) | Free tier |

Telnyx is only needed for actual phone calls. For testing, use the LiveKit Playground.

## Architecture

```
Phone (PSTN) → Telnyx SIP → LiveKit Server → Voice Agent
                                                ├── Deepgram (STT)
                                                ├── Claude (LLM + tools)
                                                └── Cartesia (TTS)
                                                     │
                                        ┌────────────┼────────────┐
                                        ▼            ▼            ▼
                                   Mock EHR    Knowledge      PostgreSQL
                                   (FastAPI)   (Chroma/RAG)   (data store)
                                                                  │
                                                                  ▼
                                                           Dashboard (Next.js)
```

## Testing

```bash
# Unit tests
pytest tests/ -v

# Manual voice test via LiveKit Playground
# 1. Go to https://cloud.livekit.io
# 2. Open a room → Create dispatch for "patient-intake" → Join with audio
```

## Project Structure

See `docs/superpowers/specs/2026-03-18-patient-intake-voice-agent-design.md` for the full design spec.
