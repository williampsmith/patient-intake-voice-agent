# Patient Intake Voice Agent

AI-powered voice agent that automates new patient intake for medical clinics over the phone.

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
