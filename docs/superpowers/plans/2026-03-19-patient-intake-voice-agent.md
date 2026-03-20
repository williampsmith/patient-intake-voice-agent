# Patient Intake Voice Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a voice-first AI agent that conducts patient intake over the phone using LiveKit Agents, Deepgram, Claude, and Cartesia — with a FastAPI backend, mock EHR, RAG knowledge search, and Next.js monitoring dashboard.

**Architecture:** Monorepo with 4 services (agent, api, mock-ehr, dashboard) orchestrated by Docker Compose. The LiveKit voice agent receives calls via Telnyx SIP, processes audio through Deepgram STT → Claude Sonnet → Cartesia TTS, and uses tool calling to interact with backend services. PostgreSQL stores all data; Chroma handles vector search over clinic documents.

**Tech Stack:** Python 3.12+ (LiveKit Agents, FastAPI, Chroma), TypeScript/Node 20+ (Next.js 15), PostgreSQL 16, Docker Compose

**Spec:** `docs/superpowers/specs/2026-03-18-patient-intake-voice-agent-design.md`

---

## File Structure

```
patient-intake/
├── agent/
│   ├── main.py                      # LiveKit AgentServer entrypoint
│   ├── intake_agent.py              # IntakeAgent class (Agent subclass + tools)
│   ├── prompts/
│   │   └── system_prompt.py         # System prompt text + personality
│   ├── tools/
│   │   ├── patient_lookup.py        # lookup_patient tool
│   │   ├── insurance.py             # verify_insurance tool
│   │   ├── scheduling.py            # check_availability + book_appointment tools
│   │   ├── knowledge.py             # search_knowledge tool (calls RAG service)
│   │   ├── messaging.py             # send_confirmation tool
│   │   └── transfer.py              # transfer_to_human tool
│   ├── services/
│   │   ├── rag.py                   # Chroma client + embedding + query logic
│   │   ├── db.py                    # asyncpg connection pool + query helpers
│   │   └── mock_ehr_client.py       # HTTP client for mock-ehr service
│   ├── pyproject.toml
│   └── Dockerfile
│
├── api/
│   ├── main.py                      # FastAPI app entrypoint
│   ├── routers/
│   │   ├── calls.py                 # GET /calls, GET /calls/:id, GET /calls/metrics
│   │   ├── transcripts.py           # GET /calls/:id/transcript
│   │   ├── knowledge.py             # POST /knowledge/upload, POST /knowledge/search, GET /knowledge/documents
│   │   └── patients.py              # GET /patients, GET /patients/:id
│   ├── models/
│   │   └── schemas.py               # Pydantic models for all request/response types
│   ├── db/
│   │   ├── connection.py            # asyncpg pool setup
│   │   └── migrations/
│   │       └── 001_initial.sql      # Full schema creation SQL
│   ├── pyproject.toml
│   └── Dockerfile
│
├── mock-ehr/
│   ├── main.py                      # FastAPI app with all mock endpoints
│   ├── data/
│   │   ├── providers.json           # Doctor profiles + specialties
│   │   ├── schedules.json           # Available appointment slots
│   │   └── insurance_plans.json     # Accepted plans + coverage rules
│   ├── pyproject.toml
│   └── Dockerfile
│
├── dashboard/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx           # Root layout with sidebar nav
│   │   │   ├── page.tsx             # Overview dashboard
│   │   │   ├── calls/
│   │   │   │   ├── page.tsx         # Call history list
│   │   │   │   └── [id]/
│   │   │   │       └── page.tsx     # Transcript viewer
│   │   │   └── knowledge/
│   │   │       └── page.tsx         # Knowledge base manager
│   │   ├── components/
│   │   │   ├── Sidebar.tsx          # Navigation sidebar
│   │   │   ├── MetricCard.tsx       # Single metric display card
│   │   │   ├── CallList.tsx         # Reusable call list with status badges
│   │   │   ├── TranscriptView.tsx   # Conversation transcript with tool calls
│   │   │   └── LatencyChart.tsx     # Per-component latency breakdown
│   │   └── lib/
│   │       └── api.ts               # Typed API client for backend
│   ├── package.json
│   ├── tailwind.config.ts
│   ├── tsconfig.json
│   ├── next.config.ts
│   └── Dockerfile
│
├── knowledge/                       # Sample clinic documents for RAG
│   ├── policies/
│   │   └── cancellation-policy.txt
│   ├── procedures/
│   │   └── spinal-fusion.txt
│   ├── faqs/
│   │   └── general-faq.txt
│   └── providers/
│       └── doctors.txt
│
├── tests/
│   ├── test_mock_ehr.py             # Mock EHR endpoint tests
│   ├── test_api.py                  # Backend API endpoint tests
│   ├── test_rag.py                  # RAG service tests
│   └── test_agent_tools.py          # Agent tool unit tests
│
├── docker-compose.yml
├── .env.example
├── pytest.ini
└── README.md
```

---

### Task 1: Project Scaffolding & Infrastructure

**Files:**
- Create: `docker-compose.yml`
- Create: `.env.example`
- Create: `pytest.ini`
- Create: `agent/pyproject.toml`
- Create: `api/pyproject.toml`
- Create: `mock-ehr/pyproject.toml`

- [ ] **Step 1: Create `.env.example` with all required environment variables**

```env
# LiveKit
LIVEKIT_URL=wss://your-app.livekit.cloud
LIVEKIT_API_KEY=your-api-key
LIVEKIT_API_SECRET=your-api-secret

# Deepgram
DEEPGRAM_API_KEY=your-deepgram-key

# Anthropic
ANTHROPIC_API_KEY=your-anthropic-key

# Cartesia
CARTESIA_API_KEY=your-cartesia-key

# OpenAI (for embeddings only)
OPENAI_API_KEY=your-openai-key

# Telnyx
TELNYX_API_KEY=your-telnyx-key
TELNYX_SIP_TRUNK_ID=your-sip-trunk-id

# PostgreSQL
DATABASE_URL=postgresql://intake:intake@localhost:5432/patient_intake

# Chroma
CHROMA_HOST=localhost
CHROMA_PORT=8000

# Mock EHR
MOCK_EHR_URL=http://localhost:8001

# API
API_URL=http://localhost:8002

# Langfuse (optional)
LANGFUSE_PUBLIC_KEY=your-langfuse-public-key
LANGFUSE_SECRET_KEY=your-langfuse-secret-key
LANGFUSE_HOST=https://cloud.langfuse.com
```

- [ ] **Step 2: Create `docker-compose.yml`**

```yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_USER: intake
      POSTGRES_PASSWORD: intake
      POSTGRES_DB: patient_intake
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
      - ./api/db/migrations:/docker-entrypoint-initdb.d

  chroma:
    image: chromadb/chroma:latest
    ports:
      - "8000:8000"
    volumes:
      - chromadata:/chroma/chroma

  mock-ehr:
    build: ./mock-ehr
    ports:
      - "8001:8001"
    environment:
      - PORT=8001

  api:
    build: ./api
    ports:
      - "8002:8002"
    env_file: .env
    depends_on:
      - postgres
      - chroma

  dashboard:
    build: ./dashboard
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8002

volumes:
  pgdata:
  chromadata:
```

Note: The `agent` service is NOT in Docker Compose — it runs locally during development so you can iterate quickly with `livekit-agents` CLI. For production, add a Dockerfile.

- [ ] **Step 3: Create `agent/pyproject.toml`**

```toml
[project]
name = "patient-intake-agent"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "livekit-agents>=1.0",
    "livekit-plugins-deepgram",
    "livekit-plugins-anthropic",
    "livekit-plugins-cartesia",
    "livekit-plugins-silero",
    "livekit-plugins-turn-detector",
    "livekit-plugins-noise-cancellation",
    "chromadb",
    "openai",
    "langfuse",
    "asyncpg",
    "httpx",
    "python-dotenv",
]
```

- [ ] **Step 4: Create `api/pyproject.toml`**

```toml
[project]
name = "patient-intake-api"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi",
    "uvicorn[standard]",
    "asyncpg",
    "pydantic>=2.0",
    "python-dotenv",
    "python-multipart",
    "chromadb",
    "openai",
]
```

- [ ] **Step 5: Create `mock-ehr/pyproject.toml`**

```toml
[project]
name = "patient-intake-mock-ehr"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi",
    "uvicorn[standard]",
]
```

- [ ] **Step 6: Create `pytest.ini`**

```ini
[pytest]
testpaths = tests
asyncio_mode = auto
```

- [ ] **Step 7: Install all dependencies**

```bash
cd agent && pip install -e . && cd ..
cd api && pip install -e . && cd ..
cd mock-ehr && pip install -e . && cd ..
pip install pytest pytest-asyncio httpx
```

- [ ] **Step 8: Start infrastructure and verify**

```bash
docker compose up -d postgres chroma
# Wait for postgres to be ready
sleep 3
docker compose ps
# Expected: postgres and chroma running
```

- [ ] **Step 9: Commit**

```bash
git add docker-compose.yml .env.example pytest.ini agent/pyproject.toml api/pyproject.toml mock-ehr/pyproject.toml
git commit -m "feat: project scaffolding with Docker Compose and dependencies"
```

---

### Task 2: Database Schema & Connection

**Files:**
- Create: `api/db/migrations/001_initial.sql`
- Create: `api/db/connection.py`
- Create: `api/models/schemas.py`

- [ ] **Step 1: Create `api/db/migrations/001_initial.sql`**

```sql
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TYPE call_status AS ENUM ('active', 'completed', 'transferred', 'abandoned');
CREATE TYPE completion_status AS ENUM ('partial', 'complete');
CREATE TYPE transcript_role AS ENUM ('agent', 'patient');
CREATE TYPE doc_type AS ENUM ('policy', 'faq', 'provider_info', 'procedure');

CREATE TABLE calls (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    phone_number TEXT NOT NULL,
    status call_status NOT NULL DEFAULT 'active',
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ended_at TIMESTAMPTZ,
    duration_seconds INT,
    transfer_reason TEXT,
    livekit_room_id TEXT
);

CREATE TABLE patients (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    date_of_birth DATE NOT NULL,
    phone TEXT NOT NULL,
    email TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE intake_forms (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    call_id UUID NOT NULL REFERENCES calls(id),
    patient_id UUID REFERENCES patients(id),
    reason_for_visit TEXT,
    symptoms JSONB DEFAULT '{}',
    insurance_provider TEXT,
    insurance_member_id TEXT,
    insurance_group_number TEXT,
    insurance_verified BOOLEAN DEFAULT FALSE,
    appointment_id TEXT,
    completion_status completion_status NOT NULL DEFAULT 'partial',
    collected_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE transcripts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    call_id UUID NOT NULL REFERENCES calls(id),
    role transcript_role NOT NULL,
    content TEXT NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE turn_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    call_id UUID NOT NULL REFERENCES calls(id),
    transcript_id UUID REFERENCES transcripts(id),
    stt_latency_ms INT,
    llm_latency_ms INT,
    tts_latency_ms INT,
    total_latency_ms INT,
    llm_tokens_used INT,
    tool_calls_made INT,
    estimated_cost_cents INT
);

CREATE TABLE knowledge_documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    filename TEXT NOT NULL,
    doc_type doc_type NOT NULL,
    content_hash TEXT NOT NULL,
    chunk_count INT NOT NULL DEFAULT 0,
    indexed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_calls_status ON calls(status);
CREATE INDEX idx_calls_started_at ON calls(started_at);
CREATE INDEX idx_transcripts_call_id ON transcripts(call_id);
CREATE INDEX idx_turn_metrics_call_id ON turn_metrics(call_id);
CREATE UNIQUE INDEX idx_intake_forms_call_id ON intake_forms(call_id);
```

- [ ] **Step 2: Create `api/db/connection.py`**

```python
import os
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


async def close_pool():
    global _pool
    if _pool:
        await _pool.close()
        _pool = None
```

- [ ] **Step 3: Create `api/models/schemas.py`**

```python
from __future__ import annotations

import uuid
from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel


class CallStatus(str, Enum):
    active = "active"
    completed = "completed"
    transferred = "transferred"
    abandoned = "abandoned"


class CompletionStatus(str, Enum):
    partial = "partial"
    complete = "complete"


class TranscriptRole(str, Enum):
    agent = "agent"
    patient = "patient"


class DocType(str, Enum):
    policy = "policy"
    faq = "faq"
    provider_info = "provider_info"
    procedure = "procedure"


# --- Response models ---


class CallSummary(BaseModel):
    id: uuid.UUID
    phone_number: str
    status: CallStatus
    started_at: datetime
    ended_at: datetime | None
    duration_seconds: int | None
    transfer_reason: str | None


class CallDetail(CallSummary):
    livekit_room_id: str | None
    intake_form: IntakeFormResponse | None = None


class PatientResponse(BaseModel):
    id: uuid.UUID
    first_name: str
    last_name: str
    date_of_birth: date
    phone: str
    email: str | None
    created_at: datetime


class IntakeFormResponse(BaseModel):
    id: uuid.UUID
    call_id: uuid.UUID
    patient_id: uuid.UUID | None
    reason_for_visit: str | None
    symptoms: dict
    insurance_provider: str | None
    insurance_member_id: str | None
    insurance_verified: bool
    appointment_id: str | None
    completion_status: CompletionStatus
    collected_at: datetime


class TranscriptEntry(BaseModel):
    id: uuid.UUID
    role: TranscriptRole
    content: str
    timestamp: datetime
    metrics: TurnMetricsResponse | None = None


class TurnMetricsResponse(BaseModel):
    stt_latency_ms: int | None
    llm_latency_ms: int | None
    tts_latency_ms: int | None
    total_latency_ms: int | None
    llm_tokens_used: int | None
    tool_calls_made: int | None
    estimated_cost_cents: int | None


class CallMetricsAggregated(BaseModel):
    total_calls: int
    completed_calls: int
    transferred_calls: int
    abandoned_calls: int
    avg_duration_seconds: float | None
    avg_total_latency_ms: float | None
    completion_rate: float


class KnowledgeDocumentResponse(BaseModel):
    id: uuid.UUID
    filename: str
    doc_type: DocType
    chunk_count: int
    indexed_at: datetime


class KnowledgeSearchResult(BaseModel):
    content: str
    source: str
    doc_type: str
    score: float


# Forward ref resolution
CallDetail.model_rebuild()
TranscriptEntry.model_rebuild()
```

- [ ] **Step 4: Verify schema loads into PostgreSQL**

```bash
docker compose down -v && docker compose up -d postgres
sleep 3
docker compose exec postgres psql -U intake -d patient_intake -c "\dt"
# Expected: 6 tables listed (calls, patients, intake_forms, transcripts, turn_metrics, knowledge_documents)
```

- [ ] **Step 5: Commit**

```bash
git add api/db/ api/models/
git commit -m "feat: database schema and Pydantic models"
```

---

### Task 3: Mock EHR API

**Files:**
- Create: `mock-ehr/main.py`
- Create: `mock-ehr/data/providers.json`
- Create: `mock-ehr/data/schedules.json`
- Create: `mock-ehr/data/insurance_plans.json`
- Create: `mock-ehr/Dockerfile`
- Create: `tests/test_mock_ehr.py`

- [ ] **Step 1: Write tests for mock EHR endpoints**

```python
# tests/test_mock_ehr.py
import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    from importlib import import_module
    app_module = import_module("mock-ehr.main")
    transport = ASGITransport(app=app_module.app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.anyio
async def test_lookup_patient_found(client):
    resp = await client.post("/patients/lookup", json={
        "first_name": "Jane",
        "last_name": "Doe",
        "date_of_birth": "1985-03-15",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["first_name"] == "Jane"
    assert data["last_name"] == "Doe"


@pytest.mark.anyio
async def test_lookup_patient_not_found(client):
    resp = await client.post("/patients/lookup", json={
        "first_name": "Nobody",
        "last_name": "Here",
        "date_of_birth": "2000-01-01",
    })
    assert resp.status_code == 404


@pytest.mark.anyio
async def test_verify_insurance_eligible(client):
    resp = await client.post("/insurance/verify", json={
        "provider_name": "Blue Cross",
        "member_id": "BC123456",
        "group_number": "GRP001",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "eligible" in data
    assert data["eligible"] is True


@pytest.mark.anyio
async def test_verify_insurance_not_eligible(client):
    resp = await client.post("/insurance/verify", json={
        "provider_name": "Unknown Insurance",
        "member_id": "XXX",
        "group_number": "XXX",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["eligible"] is False


@pytest.mark.anyio
async def test_check_availability(client):
    resp = await client.post("/appointments/availability", json={
        "date_range_start": "2026-03-20",
        "date_range_end": "2026-03-25",
        "visit_type": "new_patient",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert "slot_id" in data[0]
    assert "provider" in data[0]
    assert "datetime" in data[0]


@pytest.mark.anyio
async def test_check_availability_with_provider(client):
    resp = await client.post("/appointments/availability", json={
        "provider_name": "Dr. Smith",
        "date_range_start": "2026-03-20",
        "date_range_end": "2026-03-25",
        "visit_type": "new_patient",
    })
    assert resp.status_code == 200
    data = resp.json()
    for slot in data:
        assert slot["provider"] == "Dr. Smith"


@pytest.mark.anyio
async def test_book_appointment(client):
    # First get available slots
    avail = await client.post("/appointments/availability", json={
        "date_range_start": "2026-03-20",
        "date_range_end": "2026-03-25",
        "visit_type": "new_patient",
    })
    slot_id = avail.json()[0]["slot_id"]

    resp = await client.post("/appointments/book", json={
        "patient_id": "test-patient-id",
        "slot_id": slot_id,
        "visit_type": "new_patient",
        "notes": "Lower back pain",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "confirmation_number" in data
    assert "provider" in data
    assert "datetime" in data
    assert "location" in data


@pytest.mark.anyio
async def test_get_providers(client):
    resp = await client.get("/providers")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert "name" in data[0]
    assert "specialties" in data[0]
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_mock_ehr.py -v
# Expected: FAIL — module not found
```

- [ ] **Step 3: Create mock data files**

`mock-ehr/data/providers.json`:
```json
[
    {
        "id": "dr-smith",
        "name": "Dr. Smith",
        "specialties": ["spine surgery", "orthopedics"],
        "bio": "Board-certified spine surgeon with 15 years of experience specializing in minimally invasive procedures."
    },
    {
        "id": "dr-johnson",
        "name": "Dr. Johnson",
        "specialties": ["pain management", "rehabilitation"],
        "bio": "Fellowship-trained pain management specialist focusing on non-surgical spine care."
    },
    {
        "id": "dr-patel",
        "name": "Dr. Patel",
        "specialties": ["spine surgery", "scoliosis"],
        "bio": "Pediatric and adult spine surgeon specializing in complex deformity correction."
    }
]
```

`mock-ehr/data/schedules.json`:
```json
{
    "Dr. Smith": [
        {"time": "09:00", "days": ["Monday", "Wednesday", "Friday"]},
        {"time": "10:00", "days": ["Monday", "Wednesday", "Friday"]},
        {"time": "14:00", "days": ["Tuesday", "Thursday"]},
        {"time": "15:00", "days": ["Tuesday", "Thursday"]}
    ],
    "Dr. Johnson": [
        {"time": "08:00", "days": ["Monday", "Tuesday", "Wednesday"]},
        {"time": "09:00", "days": ["Monday", "Tuesday", "Wednesday"]},
        {"time": "13:00", "days": ["Thursday", "Friday"]},
        {"time": "14:00", "days": ["Thursday", "Friday"]}
    ],
    "Dr. Patel": [
        {"time": "10:00", "days": ["Monday", "Wednesday"]},
        {"time": "11:00", "days": ["Monday", "Wednesday"]},
        {"time": "09:00", "days": ["Tuesday", "Thursday", "Friday"]},
        {"time": "10:00", "days": ["Tuesday", "Thursday", "Friday"]}
    ]
}
```

`mock-ehr/data/insurance_plans.json`:
```json
[
    {
        "provider_name": "Blue Cross",
        "accepted": true,
        "plan_type": "PPO",
        "copay_estimate": 40,
        "notes": "In-network. Pre-authorization required for surgery."
    },
    {
        "provider_name": "Aetna",
        "accepted": true,
        "plan_type": "HMO",
        "copay_estimate": 30,
        "notes": "In-network. Referral required from PCP."
    },
    {
        "provider_name": "United Healthcare",
        "accepted": true,
        "plan_type": "PPO",
        "copay_estimate": 50,
        "notes": "In-network. No referral needed for specialist visits."
    },
    {
        "provider_name": "Cigna",
        "accepted": true,
        "plan_type": "EPO",
        "copay_estimate": 35,
        "notes": "In-network. Pre-authorization required for imaging."
    },
    {
        "provider_name": "Medicare",
        "accepted": true,
        "plan_type": "Medicare",
        "copay_estimate": 20,
        "notes": "Accepted. Part B covers specialist visits."
    }
]
```

- [ ] **Step 4: Implement `mock-ehr/main.py`**

```python
import json
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Mock EHR API")

DATA_DIR = Path(__file__).parent / "data"

# Load data at startup
with open(DATA_DIR / "providers.json") as f:
    PROVIDERS = json.load(f)

with open(DATA_DIR / "schedules.json") as f:
    SCHEDULES = json.load(f)

with open(DATA_DIR / "insurance_plans.json") as f:
    INSURANCE_PLANS = json.load(f)

# In-memory patient records (pre-seeded for testing)
PATIENTS = [
    {
        "id": "patient-jane-doe",
        "first_name": "Jane",
        "last_name": "Doe",
        "date_of_birth": "1985-03-15",
        "phone": "+15551234567",
        "email": "jane.doe@email.com",
    },
    {
        "id": "patient-robert-miller",
        "first_name": "Robert",
        "last_name": "Miller",
        "date_of_birth": "1970-08-22",
        "phone": "+15559876543",
        "email": "robert.m@email.com",
    },
]

# Track booked slots
booked_slots: set[str] = set()

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


# --- Request models ---

class PatientLookup(BaseModel):
    first_name: str
    last_name: str
    date_of_birth: str


class InsuranceVerify(BaseModel):
    provider_name: str
    member_id: str
    group_number: str


class AvailabilityCheck(BaseModel):
    provider_name: str | None = None
    date_range_start: str
    date_range_end: str
    visit_type: str


class AppointmentBook(BaseModel):
    patient_id: str
    slot_id: str
    visit_type: str
    notes: str = ""


# --- Endpoints ---

@app.get("/providers")
async def list_providers():
    return PROVIDERS


@app.post("/patients/lookup")
async def lookup_patient(req: PatientLookup):
    for p in PATIENTS:
        if (
            p["first_name"].lower() == req.first_name.lower()
            and p["last_name"].lower() == req.last_name.lower()
            and p["date_of_birth"] == req.date_of_birth
        ):
            return p
    raise HTTPException(status_code=404, detail="Patient not found")


@app.post("/insurance/verify")
async def verify_insurance(req: InsuranceVerify):
    for plan in INSURANCE_PLANS:
        if plan["provider_name"].lower() == req.provider_name.lower():
            return {
                "eligible": plan["accepted"],
                "plan_type": plan["plan_type"],
                "copay_estimate": plan["copay_estimate"],
                "notes": plan["notes"],
            }
    return {
        "eligible": False,
        "plan_type": None,
        "copay_estimate": None,
        "notes": "Insurance provider not recognized. Please verify details with front desk.",
    }


@app.post("/appointments/availability")
async def check_availability(req: AvailabilityCheck):
    start = date.fromisoformat(req.date_range_start)
    end = date.fromisoformat(req.date_range_end)
    slots = []

    providers = SCHEDULES.keys()
    if req.provider_name:
        providers = [p for p in providers if p == req.provider_name]

    for provider in providers:
        for template in SCHEDULES.get(provider, []):
            current = start
            while current <= end:
                day_name = DAY_NAMES[current.weekday()]
                if day_name in template["days"]:
                    hour, minute = map(int, template["time"].split(":"))
                    dt = datetime(current.year, current.month, current.day, hour, minute)
                    slot_id = f"{provider}-{dt.isoformat()}"
                    if slot_id not in booked_slots:
                        slots.append({
                            "slot_id": slot_id,
                            "provider": provider,
                            "datetime": dt.isoformat(),
                            "location": "Springfield Spine Institute, 123 Medical Drive, Suite 200",
                        })
                current += timedelta(days=1)

    slots.sort(key=lambda s: s["datetime"])
    return slots


@app.post("/appointments/book")
async def book_appointment(req: AppointmentBook):
    if req.slot_id in booked_slots:
        raise HTTPException(status_code=409, detail="Slot already booked")

    booked_slots.add(req.slot_id)
    # slot_id format: "Dr. Smith-2026-03-20T09:00:00"
    # Split on the date pattern to separate provider from datetime
    import re
    match = re.match(r"^(.+?)-(\d{4}-\d{2}-\d{2}T.+)$", req.slot_id)
    provider = match.group(1) if match else "Unknown"
    dt_str = match.group(2) if match else ""

    return {
        "confirmation_number": f"CONF-{uuid.uuid4().hex[:8].upper()}",
        "provider": provider,
        "datetime": dt_str,
        "location": "Springfield Spine Institute, 123 Medical Drive, Suite 200",
    }


@app.post("/messaging/send")
async def send_confirmation(patient_id: str = "", channel: str = "sms", message: str = ""):
    return {"sent": True, "channel": channel}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
```

Note: The `book_appointment` slot_id parsing is intentionally simple — the slot_id format is `"Dr. Smith-2026-03-20T09:00:00"` so we split to extract provider and datetime. This is mock data; production would use proper IDs.

- [ ] **Step 5: Create `mock-ehr/Dockerfile`**

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml .
RUN pip install .
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
```

- [ ] **Step 6: Run tests**

```bash
pytest tests/test_mock_ehr.py -v
# Expected: All tests PASS
```

If imports fail due to the hyphenated module name `mock-ehr`, use `sys.path` manipulation in the test file or run from the mock-ehr directory. Alternative: rename to `mock_ehr/` if needed.

- [ ] **Step 7: Commit**

```bash
git add mock-ehr/ tests/test_mock_ehr.py
git commit -m "feat: mock EHR API with providers, scheduling, and insurance verification"
```

---

### Task 4: Backend API (FastAPI)

**Files:**
- Create: `api/main.py`
- Create: `api/routers/calls.py`
- Create: `api/routers/transcripts.py`
- Create: `api/routers/patients.py`
- Create: `api/routers/knowledge.py`
- Create: `api/Dockerfile`
- Create: `tests/test_api.py`

- [ ] **Step 1: Write tests for API endpoints**

```python
# tests/test_api.py
import pytest
from httpx import ASGITransport, AsyncClient
from unittest.mock import AsyncMock, patch


@pytest.fixture
def anyio_backend():
    return "asyncio"


# Mock the database pool for testing
@pytest.fixture(autouse=True)
def mock_db():
    """Mock database to avoid needing a real PostgreSQL connection in tests."""
    mock_pool = AsyncMock()
    with patch("api.db.connection.get_pool", return_value=mock_pool):
        yield mock_pool


@pytest.fixture
async def client(mock_db):
    from api.main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.anyio
async def test_list_calls(client, mock_db):
    mock_pool = mock_db
    mock_pool.fetch = AsyncMock(return_value=[])
    resp = await client.get("/calls")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.anyio
async def test_get_call_metrics(client, mock_db):
    mock_pool = mock_db
    mock_pool.fetchrow = AsyncMock(return_value={
        "total_calls": 10,
        "completed_calls": 7,
        "transferred_calls": 2,
        "abandoned_calls": 1,
        "avg_duration_seconds": 167.5,
        "avg_total_latency_ms": 780.0,
    })
    resp = await client.get("/calls/metrics")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_calls"] == 10
    assert data["completion_rate"] == 0.7


@pytest.mark.anyio
async def test_list_patients(client, mock_db):
    mock_pool = mock_db
    mock_pool.fetch = AsyncMock(return_value=[])
    resp = await client.get("/patients")
    assert resp.status_code == 200


@pytest.mark.anyio
async def test_health_check(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_api.py -v
# Expected: FAIL — module not found
```

- [ ] **Step 3: Implement `api/main.py`**

```python
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.db.connection import close_pool

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await close_pool()


app = FastAPI(title="Patient Intake API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok"}


from api.routers import calls, transcripts, patients, knowledge

app.include_router(calls.router, prefix="/calls", tags=["calls"])
app.include_router(transcripts.router, tags=["transcripts"])
app.include_router(patients.router, prefix="/patients", tags=["patients"])
app.include_router(knowledge.router, prefix="/knowledge", tags=["knowledge"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
```

- [ ] **Step 4: Implement `api/routers/calls.py`**

```python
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
```

- [ ] **Step 5: Implement `api/routers/transcripts.py`**

```python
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
```

- [ ] **Step 6: Implement `api/routers/patients.py`**

```python
import uuid

from fastapi import APIRouter, HTTPException

from api.db.connection import get_pool
from api.models.schemas import PatientResponse

router = APIRouter()


@router.get("", response_model=list[PatientResponse])
async def list_patients(limit: int = 50, offset: int = 0):
    pool = await get_pool()
    rows = await pool.fetch(
        "SELECT * FROM patients ORDER BY created_at DESC LIMIT $1 OFFSET $2",
        limit,
        offset,
    )
    return [dict(r) for r in rows]


@router.get("/{patient_id}", response_model=PatientResponse)
async def get_patient(patient_id: uuid.UUID):
    pool = await get_pool()
    row = await pool.fetchrow("SELECT * FROM patients WHERE id = $1", patient_id)
    if not row:
        raise HTTPException(status_code=404, detail="Patient not found")
    return dict(row)
```

- [ ] **Step 7: Implement `api/routers/knowledge.py`**

```python
import hashlib
import os
import uuid

import chromadb
from fastapi import APIRouter, HTTPException, UploadFile
from openai import OpenAI

from api.db.connection import get_pool
from api.models.schemas import DocType, KnowledgeDocumentResponse, KnowledgeSearchResult

router = APIRouter()


def get_chroma_collection():
    client = chromadb.HttpClient(
        host=os.environ.get("CHROMA_HOST", "localhost"),
        port=int(os.environ.get("CHROMA_PORT", "8000")),
    )
    return client.get_or_create_collection(
        name="clinic_knowledge",
        metadata={"hnsw:space": "cosine"},
    )


def get_embeddings(texts: list[str]) -> list[list[float]]:
    client = OpenAI()
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=texts,
    )
    return [item.embedding for item in response.data]


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunks.append(" ".join(words[start:end]))
        start = end - overlap
    return chunks


@router.post("/upload")
async def upload_document(file: UploadFile, doc_type: DocType):
    content = (await file.read()).decode("utf-8")
    content_hash = hashlib.sha256(content.encode()).hexdigest()

    chunks = chunk_text(content)
    embeddings = get_embeddings(chunks)
    doc_id = str(uuid.uuid4())

    collection = get_chroma_collection()
    collection.add(
        ids=[f"{doc_id}-{i}" for i in range(len(chunks))],
        embeddings=embeddings,
        documents=chunks,
        metadatas=[
            {"source": file.filename, "doc_type": doc_type.value, "doc_id": doc_id, "chunk_index": i}
            for i in range(len(chunks))
        ],
    )

    pool = await get_pool()
    await pool.execute(
        """INSERT INTO knowledge_documents (id, filename, doc_type, content_hash, chunk_count)
           VALUES ($1, $2, $3, $4, $5)""",
        uuid.UUID(doc_id),
        file.filename,
        doc_type.value,
        content_hash,
        len(chunks),
    )

    return {"id": doc_id, "filename": file.filename, "chunks": len(chunks)}


@router.post("/search", response_model=list[KnowledgeSearchResult])
async def search_knowledge(query: str, doc_type: str | None = None, top_k: int = 5):
    collection = get_chroma_collection()
    embeddings = get_embeddings([query])

    where = {"doc_type": doc_type} if doc_type else None
    results = collection.query(
        query_embeddings=embeddings,
        n_results=top_k,
        where=where,
    )

    search_results = []
    for i, doc in enumerate(results["documents"][0]):
        meta = results["metadatas"][0][i]
        distance = results["distances"][0][i] if results.get("distances") else 0
        search_results.append({
            "content": doc,
            "source": meta.get("source", "unknown"),
            "doc_type": meta.get("doc_type", "unknown"),
            "score": 1 - distance,  # Convert distance to similarity
        })
    return search_results


@router.get("/documents", response_model=list[KnowledgeDocumentResponse])
async def list_documents():
    pool = await get_pool()
    rows = await pool.fetch(
        "SELECT * FROM knowledge_documents ORDER BY indexed_at DESC"
    )
    return [dict(r) for r in rows]
```

- [ ] **Step 8: Create `api/Dockerfile`**

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml .
RUN pip install .
COPY . .
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8002"]
```

- [ ] **Step 9: Run tests**

```bash
pytest tests/test_api.py -v
# Expected: All tests PASS
```

- [ ] **Step 10: Commit**

```bash
git add api/ tests/test_api.py
git commit -m "feat: backend API with calls, transcripts, patients, and knowledge endpoints"
```

---

### Task 5: RAG Knowledge Service

**Files:**
- Create: `agent/services/rag.py`
- Create: `knowledge/policies/cancellation-policy.txt`
- Create: `knowledge/procedures/spinal-fusion.txt`
- Create: `knowledge/faqs/general-faq.txt`
- Create: `knowledge/providers/doctors.txt`
- Create: `tests/test_rag.py`

- [ ] **Step 1: Create sample clinic documents**

`knowledge/faqs/general-faq.txt`:
```text
Springfield Spine Institute — Frequently Asked Questions

Q: What should I bring to my first appointment?
A: Please bring a valid photo ID, your insurance card, a list of current medications, and any recent imaging (X-rays, MRI, CT scans) on disc or via patient portal. Arrive 15 minutes early to complete paperwork.

Q: What insurance do you accept?
A: We accept Blue Cross, Aetna, United Healthcare, Cigna, and Medicare. Please call to verify your specific plan. We also offer self-pay options.

Q: How long is a typical new patient visit?
A: Plan for approximately 60-90 minutes for your first visit. This includes a physical examination, review of imaging, and discussion of treatment options.

Q: Do I need a referral?
A: It depends on your insurance plan. HMO plans typically require a referral from your primary care physician. PPO plans generally do not. We recommend checking with your insurance provider.

Q: What are your office hours?
A: Monday through Friday, 8:00 AM to 5:00 PM. We are closed on weekends and major holidays.

Q: Where are you located?
A: Springfield Spine Institute, 123 Medical Drive, Suite 200, Springfield, IL 62704. Free parking is available in the lot adjacent to the building.

Q: Can I get a second opinion?
A: Absolutely. We welcome second opinion consultations. Please bring your medical records and any imaging studies from your previous provider.
```

`knowledge/policies/cancellation-policy.txt`:
```text
Springfield Spine Institute — Cancellation and No-Show Policy

Appointments must be cancelled at least 24 hours in advance. Late cancellations or no-shows may incur a $50 fee.

If you need to reschedule, please call us at (555) 123-4567 as soon as possible so we can offer your time slot to another patient.

For surgical appointments, cancellations must be made at least 72 hours in advance. Surgical no-shows may incur a $200 fee.

We understand emergencies happen. If you have an emergency that prevents you from keeping your appointment, please call us and we will waive any fees.
```

`knowledge/procedures/spinal-fusion.txt`:
```text
Springfield Spine Institute — Spinal Fusion Procedure Information

Spinal fusion is a surgical procedure that permanently connects two or more vertebrae in your spine, eliminating motion between them.

Indications: Degenerative disc disease, spondylolisthesis, spinal stenosis, scoliosis, fractures, or tumors.

Procedure types we offer:
- Anterior Lumbar Interbody Fusion (ALIF)
- Posterior Lumbar Interbody Fusion (PLIF)
- Transforaminal Lumbar Interbody Fusion (TLIF)
- Minimally Invasive Spinal Fusion (MIS)

Recovery timeline:
- Hospital stay: 2-4 days
- Return to light activity: 4-6 weeks
- Return to full activity: 3-6 months
- Complete bone fusion: 6-12 months

Pre-operative requirements:
- Medical clearance from your primary care physician
- Pre-operative blood work and imaging
- Stop blood thinners 7 days before surgery (per physician instruction)
- No food or drink after midnight the night before surgery

Our spine surgeons, Dr. Smith and Dr. Patel, perform over 200 spinal fusion procedures annually using the latest minimally invasive techniques.
```

`knowledge/providers/doctors.txt`:
```text
Springfield Spine Institute — Our Providers

Dr. Smith — Spine Surgeon
Board-certified orthopedic spine surgeon with 15 years of experience. Specializes in minimally invasive spinal fusion, disc replacement, and complex revision surgery. Fellowship trained at Johns Hopkins. Available Monday, Wednesday, Friday mornings and Tuesday, Thursday afternoons.

Dr. Johnson — Pain Management Specialist
Fellowship-trained pain management specialist focusing on non-surgical spine care. Expertise in epidural steroid injections, nerve blocks, radiofrequency ablation, and spinal cord stimulation. Available Monday through Wednesday mornings and Thursday, Friday afternoons.

Dr. Patel — Spine Surgeon
Pediatric and adult spine surgeon specializing in complex deformity correction, including scoliosis and kyphosis. Over 10 years of experience. Trained at Mayo Clinic. Available Monday, Wednesday mornings and Tuesday, Thursday, Friday mornings.
```

- [ ] **Step 2: Implement `agent/services/rag.py`**

```python
import os

import chromadb
from openai import OpenAI


class KnowledgeService:
    def __init__(self):
        self._chroma = chromadb.HttpClient(
            host=os.environ.get("CHROMA_HOST", "localhost"),
            port=int(os.environ.get("CHROMA_PORT", "8000")),
        )
        self._collection = self._chroma.get_or_create_collection(
            name="clinic_knowledge",
            metadata={"hnsw:space": "cosine"},
        )
        self._openai = OpenAI()

    def _embed(self, text: str) -> list[float]:
        response = self._openai.embeddings.create(
            model="text-embedding-3-small",
            input=[text],
        )
        return response.data[0].embedding

    def search(
        self, query: str, doc_type: str | None = None, top_k: int = 5
    ) -> list[dict]:
        embedding = self._embed(query)
        where = {"doc_type": doc_type} if doc_type else None
        results = self._collection.query(
            query_embeddings=[embedding],
            n_results=top_k,
            where=where,
        )
        items = []
        for i, doc in enumerate(results["documents"][0]):
            meta = results["metadatas"][0][i]
            distance = results["distances"][0][i] if results.get("distances") else 0
            items.append({
                "content": doc,
                "source": meta.get("source", "unknown"),
                "doc_type": meta.get("doc_type", "unknown"),
                "score": round(1 - distance, 3),
            })
        return items
```

- [ ] **Step 3: Write RAG test**

```python
# tests/test_rag.py
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def mock_chroma():
    with patch("agent.services.rag.chromadb") as mock:
        collection = MagicMock()
        collection.query.return_value = {
            "documents": [["Spinal fusion is a surgical procedure..."]],
            "metadatas": [[{"source": "spinal-fusion.txt", "doc_type": "procedure"}]],
            "distances": [[0.15]],
        }
        mock.HttpClient.return_value.get_or_create_collection.return_value = collection
        yield collection


@pytest.fixture
def mock_openai():
    with patch("agent.services.rag.OpenAI") as mock:
        embed_response = MagicMock()
        embed_response.data = [MagicMock(embedding=[0.1] * 1536)]
        mock.return_value.embeddings.create.return_value = embed_response
        yield mock


def test_search_returns_results(mock_chroma, mock_openai):
    from agent.services.rag import KnowledgeService

    svc = KnowledgeService()
    results = svc.search("spinal fusion procedure")

    assert len(results) == 1
    assert "spinal fusion" in results[0]["content"].lower()
    assert results[0]["source"] == "spinal-fusion.txt"
    assert results[0]["score"] == 0.85  # 1 - 0.15


def test_search_with_doc_type_filter(mock_chroma, mock_openai):
    from agent.services.rag import KnowledgeService

    svc = KnowledgeService()
    svc.search("fusion", doc_type="procedure")

    mock_chroma.query.assert_called_once()
    call_kwargs = mock_chroma.query.call_args
    assert call_kwargs.kwargs.get("where") == {"doc_type": "procedure"} or \
           call_kwargs[1].get("where") == {"doc_type": "procedure"}
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_rag.py -v
# Expected: All tests PASS
```

- [ ] **Step 5: Commit**

```bash
git add agent/services/rag.py knowledge/ tests/test_rag.py
git commit -m "feat: RAG knowledge service with sample clinic documents"
```

---

### Task 6: Agent Tool Implementations

**Files:**
- Create: `agent/services/mock_ehr_client.py`
- Create: `agent/services/db.py`
- Create: `agent/tools/patient_lookup.py`
- Create: `agent/tools/insurance.py`
- Create: `agent/tools/scheduling.py`
- Create: `agent/tools/knowledge.py`
- Create: `agent/tools/messaging.py`
- Create: `agent/tools/transfer.py`
- Create: `tests/test_agent_tools.py`

- [ ] **Step 1: Implement `agent/services/mock_ehr_client.py`**

```python
import os

import httpx

MOCK_EHR_URL = os.environ.get("MOCK_EHR_URL", "http://localhost:8001")


class MockEHRClient:
    def __init__(self):
        self._client = httpx.AsyncClient(base_url=MOCK_EHR_URL, timeout=10)

    async def lookup_patient(
        self, first_name: str, last_name: str, date_of_birth: str
    ) -> dict | None:
        resp = await self._client.post(
            "/patients/lookup",
            json={
                "first_name": first_name,
                "last_name": last_name,
                "date_of_birth": date_of_birth,
            },
        )
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()

    async def verify_insurance(
        self, provider_name: str, member_id: str, group_number: str
    ) -> dict:
        resp = await self._client.post(
            "/insurance/verify",
            json={
                "provider_name": provider_name,
                "member_id": member_id,
                "group_number": group_number,
            },
        )
        resp.raise_for_status()
        return resp.json()

    async def check_availability(
        self,
        date_range_start: str,
        date_range_end: str,
        visit_type: str,
        provider_name: str | None = None,
    ) -> list[dict]:
        body = {
            "date_range_start": date_range_start,
            "date_range_end": date_range_end,
            "visit_type": visit_type,
        }
        if provider_name:
            body["provider_name"] = provider_name
        resp = await self._client.post("/appointments/availability", json=body)
        resp.raise_for_status()
        return resp.json()

    async def book_appointment(
        self, patient_id: str, slot_id: str, visit_type: str, notes: str = ""
    ) -> dict:
        resp = await self._client.post(
            "/appointments/book",
            json={
                "patient_id": patient_id,
                "slot_id": slot_id,
                "visit_type": visit_type,
                "notes": notes,
            },
        )
        resp.raise_for_status()
        return resp.json()

    async def send_confirmation(
        self, patient_id: str, channel: str, message: str
    ) -> dict:
        resp = await self._client.post(
            "/messaging/send",
            params={"patient_id": patient_id, "channel": channel, "message": message},
        )
        resp.raise_for_status()
        return resp.json()
```

- [ ] **Step 2: Implement `agent/services/db.py`**

```python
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
```

Note: The `ON CONFLICT` on `call_id` works because `001_initial.sql` creates a unique index on `intake_forms.call_id`.

- [ ] **Step 3: Write agent tool tests**

```python
# tests/test_agent_tools.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.mark.anyio
async def test_patient_lookup_found():
    mock_client = AsyncMock()
    mock_client.lookup_patient.return_value = {
        "id": "patient-jane-doe",
        "first_name": "Jane",
        "last_name": "Doe",
    }

    with patch("agent.tools.patient_lookup.get_ehr_client", return_value=mock_client):
        from agent.tools.patient_lookup import do_lookup_patient
        result = await do_lookup_patient("Jane", "Doe", "1985-03-15")
        assert result is not None
        assert result["first_name"] == "Jane"


@pytest.mark.anyio
async def test_patient_lookup_not_found():
    mock_client = AsyncMock()
    mock_client.lookup_patient.return_value = None

    with patch("agent.tools.patient_lookup.get_ehr_client", return_value=mock_client):
        from agent.tools.patient_lookup import do_lookup_patient
        result = await do_lookup_patient("Nobody", "Here", "2000-01-01")
        assert result is None


@pytest.mark.anyio
async def test_verify_insurance():
    mock_client = AsyncMock()
    mock_client.verify_insurance.return_value = {
        "eligible": True,
        "plan_type": "PPO",
        "copay_estimate": 40,
        "notes": "In-network",
    }

    with patch("agent.tools.insurance.get_ehr_client", return_value=mock_client):
        from agent.tools.insurance import do_verify_insurance
        result = await do_verify_insurance("Blue Cross", "BC123", "GRP001")
        assert result["eligible"] is True
        assert result["copay_estimate"] == 40


@pytest.mark.anyio
async def test_search_knowledge():
    mock_svc = MagicMock()
    mock_svc.search.return_value = [
        {"content": "Spinal fusion info", "source": "procedures.txt", "doc_type": "procedure", "score": 0.9}
    ]

    with patch("agent.tools.knowledge.get_knowledge_service", return_value=mock_svc):
        from agent.tools.knowledge import do_search_knowledge
        result = await do_search_knowledge("spinal fusion")
        assert len(result) == 1
        assert "spinal fusion" in result[0]["content"].lower()
```

- [ ] **Step 4: Implement tool modules**

Each tool module exposes a standalone async function (for testing) and will be wired as `@function_tool` methods on the Agent class in Task 7.

`agent/tools/patient_lookup.py`:
```python
from agent.services.mock_ehr_client import MockEHRClient

_client: MockEHRClient | None = None


def get_ehr_client() -> MockEHRClient:
    global _client
    if _client is None:
        _client = MockEHRClient()
    return _client


async def do_lookup_patient(
    first_name: str, last_name: str, date_of_birth: str
) -> dict | None:
    client = get_ehr_client()
    return await client.lookup_patient(first_name, last_name, date_of_birth)
```

`agent/tools/insurance.py`:
```python
from agent.services.mock_ehr_client import MockEHRClient

_client: MockEHRClient | None = None


def get_ehr_client() -> MockEHRClient:
    global _client
    if _client is None:
        _client = MockEHRClient()
    return _client


async def do_verify_insurance(
    provider_name: str, member_id: str, group_number: str
) -> dict:
    client = get_ehr_client()
    return await client.verify_insurance(provider_name, member_id, group_number)
```

`agent/tools/scheduling.py`:
```python
from agent.services.mock_ehr_client import MockEHRClient

_client: MockEHRClient | None = None


def get_ehr_client() -> MockEHRClient:
    global _client
    if _client is None:
        _client = MockEHRClient()
    return _client


async def do_check_availability(
    date_range_start: str,
    date_range_end: str,
    visit_type: str,
    provider_name: str | None = None,
) -> list[dict]:
    client = get_ehr_client()
    return await client.check_availability(
        date_range_start, date_range_end, visit_type, provider_name
    )


async def do_book_appointment(
    patient_id: str, slot_id: str, visit_type: str, notes: str = ""
) -> dict:
    client = get_ehr_client()
    return await client.book_appointment(patient_id, slot_id, visit_type, notes)
```

`agent/tools/knowledge.py`:
```python
from agent.services.rag import KnowledgeService

_service: KnowledgeService | None = None


def get_knowledge_service() -> KnowledgeService:
    global _service
    if _service is None:
        _service = KnowledgeService()
    return _service


async def do_search_knowledge(
    query: str, doc_type: str | None = None
) -> list[dict]:
    svc = get_knowledge_service()
    return svc.search(query, doc_type=doc_type)
```

`agent/tools/messaging.py`:
```python
from agent.services.mock_ehr_client import MockEHRClient

_client: MockEHRClient | None = None


def get_ehr_client() -> MockEHRClient:
    global _client
    if _client is None:
        _client = MockEHRClient()
    return _client


async def do_send_confirmation(
    patient_id: str, channel: str, appointment_details: str
) -> dict:
    client = get_ehr_client()
    return await client.send_confirmation(patient_id, channel, appointment_details)
```

`agent/tools/transfer.py`:
```python
import json
import logging

logger = logging.getLogger(__name__)


async def do_transfer_to_human(
    reason: str, conversation_summary: str, data_collected: dict
) -> dict:
    """Log transfer request. Actual SIP transfer is handled at the agent level."""
    logger.info(
        "Transfer requested: reason=%s, summary=%s, data=%s",
        reason,
        conversation_summary,
        json.dumps(data_collected),
    )
    return {"transfer_initiated": True}
```

- [ ] **Step 5: Run tests**

```bash
pytest tests/test_agent_tools.py -v
# Expected: All tests PASS
```

- [ ] **Step 6: Commit**

```bash
git add agent/services/ agent/tools/ tests/test_agent_tools.py
git commit -m "feat: agent tools and service clients for EHR, RAG, and transfer"
```

---

### Task 7: Voice Agent (LiveKit Agents)

**Files:**
- Create: `agent/prompts/system_prompt.py`
- Create: `agent/intake_agent.py`
- Create: `agent/main.py`

- [ ] **Step 1: Create `agent/prompts/system_prompt.py`**

```python
SYSTEM_PROMPT = """You are a friendly, professional AI assistant for Springfield Spine Institute. You help new patients schedule appointments and complete their intake process over the phone.

## Your Personality
- Warm and professional, like a helpful front desk staff member
- Patient and unhurried — let callers take their time
- Confirm information back naturally: "Got it, so your date of birth is March 5th, 1978"
- If you don't understand something, ask politely for clarification
- Keep responses concise — this is a phone conversation, not a written document
- Do not use any formatting, symbols, or characters that cannot be spoken aloud

## Conversation Flow
Guide the conversation through these phases naturally. You don't need to follow them rigidly — adapt to what the patient says.

1. **Greeting** (done automatically — the system sends the opening message)
2. **Patient Identification** — Collect full name, date of birth, phone number, and email. Use the lookup_patient tool to check if they're a returning patient.
3. **Reason for Visit** — Ask what brings them in. Follow up on symptoms (location, duration, severity). Use search_knowledge to find relevant services.
4. **Insurance** — Collect insurance provider, member ID, and group number. Use verify_insurance to check coverage.
5. **Scheduling** — Ask for preferred dates and times. Use check_availability to find slots. Present 2-3 options conversationally. Use book_appointment when they choose.
6. **Wrap-up** — Summarize the appointment. Use search_knowledge for pre-visit instructions. Offer to send confirmation via SMS or email with send_confirmation.

After each phase, use save_intake_progress to persist what you've collected so far.

## Rules
- NEVER provide medical advice, diagnoses, or treatment recommendations
- NEVER speculate about conditions or outcomes
- NEVER disclose other patients' information
- NEVER make promises about insurance coverage — only relay what the verification tool returns
- ALWAYS offer to transfer to a human if the patient asks or seems frustrated
- If the patient describes an emergency (chest pain, difficulty breathing, severe trauma), immediately advise them to call 911 and offer to transfer to staff

## Transfer to Human
If the patient says anything like "talk to a person", "speak to someone", "get me a human", or you've failed to understand them 3 times in a row, use the transfer_to_human tool with a summary of the conversation so far.
"""

GREETING_INSTRUCTIONS = """Greet the patient with this message (adapt naturally, don't read verbatim):
"Hi, thank you for calling Springfield Spine Institute! I'm an AI assistant and I can help you get scheduled right away — most patients are booked in under 3 minutes, no hold times. I can also check your insurance coverage while we talk. And if at any point you'd prefer to speak with someone on our team, just let me know and I'll connect you right away. This call is recorded for quality purposes. What brings you in today?"
"""
```

- [ ] **Step 2: Create `agent/intake_agent.py`**

```python
import json
import logging

from livekit.agents import Agent, RunContext, function_tool

from agent.prompts.system_prompt import SYSTEM_PROMPT
from agent.tools.patient_lookup import do_lookup_patient
from agent.tools.insurance import do_verify_insurance
from agent.tools.scheduling import do_check_availability, do_book_appointment
from agent.tools.knowledge import do_search_knowledge
from agent.tools.messaging import do_send_confirmation
from agent.tools.transfer import do_transfer_to_human

logger = logging.getLogger("intake-agent")


class IntakeAgent(Agent):
    def __init__(self, job_context=None) -> None:
        super().__init__(instructions=SYSTEM_PROMPT)
        self.job_context = job_context
        self._collected_data: dict = {}

    @function_tool
    async def lookup_patient(
        self,
        context: RunContext,
        first_name: str,
        last_name: str,
        date_of_birth: str,
    ):
        """Look up a patient in the system by name and date of birth. Use this after collecting the patient's identity to check if they are a returning patient."""
        result = await do_lookup_patient(first_name, last_name, date_of_birth)
        if result:
            self._collected_data["patient_ehr_id"] = result["id"]
            return None, f"Found returning patient: {result['first_name']} {result['last_name']}. Let them know you found their record."
        return None, "No existing patient record found. This is a new patient — continue collecting their information."

    @function_tool
    async def verify_insurance(
        self,
        context: RunContext,
        provider_name: str,
        member_id: str,
        group_number: str,
    ):
        """Verify a patient's insurance eligibility. Use after collecting their insurance details."""
        result = await do_verify_insurance(provider_name, member_id, group_number)
        self._collected_data["insurance_provider"] = provider_name
        self._collected_data["insurance_verified"] = result["eligible"]
        if result["eligible"]:
            return None, f"Insurance verified. Plan type: {result['plan_type']}. Estimated copay: ${result['copay_estimate']}. Notes: {result['notes']}"
        return None, f"Insurance could not be verified. Notes: {result['notes']}. Let the patient know the front desk can help sort this out."

    @function_tool
    async def check_availability(
        self,
        context: RunContext,
        date_range_start: str,
        date_range_end: str,
        visit_type: str,
        provider_name: str = "",
    ):
        """Check available appointment slots. Parameters are ISO date strings (YYYY-MM-DD). provider_name is optional."""
        prov = provider_name if provider_name else None
        slots = await do_check_availability(
            date_range_start, date_range_end, visit_type, prov
        )
        if not slots:
            return None, "No available slots found in that date range. Ask the patient if they'd like to try different dates or a different provider."
        # Return top 5 slots in a readable format
        summaries = []
        for s in slots[:5]:
            summaries.append(f"- {s['provider']}: {s['datetime']} (ID: {s['slot_id']})")
        return None, f"Available slots:\n" + "\n".join(summaries) + "\n\nPresent 2-3 options conversationally. When they choose, use book_appointment with the slot_id."

    @function_tool
    async def book_appointment(
        self,
        context: RunContext,
        patient_id: str,
        slot_id: str,
        visit_type: str,
        notes: str = "",
    ):
        """Book an appointment for the patient. Use the slot_id from check_availability."""
        result = await do_book_appointment(patient_id, slot_id, visit_type, notes)
        self._collected_data["appointment_id"] = result["confirmation_number"]
        return None, f"Appointment booked! Confirmation number: {result['confirmation_number']}. Provider: {result['provider']}. Date/time: {result['datetime']}. Location: {result['location']}."

    @function_tool
    async def search_knowledge(
        self,
        context: RunContext,
        query: str,
        doc_type: str = "",
    ):
        """Search the clinic knowledge base for information about services, policies, procedures, or providers. doc_type can be: policy, faq, provider_info, procedure (or empty for all)."""
        dtype = doc_type if doc_type else None
        results = await do_search_knowledge(query, doc_type=dtype)
        if not results:
            return None, "No relevant information found in the knowledge base. Let the patient know and offer to connect them with staff."
        top = results[0]
        return None, f"From {top['source']}: {top['content']}"

    @function_tool
    async def send_confirmation(
        self,
        context: RunContext,
        patient_id: str,
        channel: str,
        appointment_details: str,
    ):
        """Send appointment confirmation to the patient via SMS or email. channel should be 'sms' or 'email'."""
        result = await do_send_confirmation(patient_id, channel, appointment_details)
        if result["sent"]:
            return None, f"Confirmation sent via {channel}. Let the patient know to check their {channel}."
        return None, "Failed to send confirmation. Apologize and let them know the front desk will follow up."

    @function_tool
    async def save_intake_progress(
        self,
        context: RunContext,
        fields_json: str,
    ):
        """Save collected intake data. Call this after each phase to avoid data loss. fields_json is a JSON string of the data collected so far."""
        try:
            fields = json.loads(fields_json)
            self._collected_data.update(fields)
        except json.JSONDecodeError:
            pass
        logger.info("Intake progress saved: %s", json.dumps(self._collected_data))
        return None, "Progress saved."

    @function_tool
    async def transfer_to_human(
        self,
        context: RunContext,
        reason: str,
        conversation_summary: str,
        data_collected_so_far: str,
    ):
        """Transfer the call to a human staff member. Use when the patient requests it or when you've failed to understand them multiple times. Include a summary of the conversation."""
        try:
            data = json.loads(data_collected_so_far)
        except (json.JSONDecodeError, TypeError):
            data = {"raw": data_collected_so_far}

        await do_transfer_to_human(reason, conversation_summary, data)

        # In production, this would trigger a SIP transfer via LiveKit
        # For the prototype, we log and notify
        if self.job_context:
            logger.info("Would transfer call in room %s", self.job_context.room.name)

        return None, "Transfer initiated. Let the patient know someone will be right with them and briefly summarize what you've discussed."
```

- [ ] **Step 3: Create `agent/main.py`**

```python
from dotenv import load_dotenv

from livekit import agents, rtc
from livekit.agents import AgentServer, AgentSession, Agent, room_io
from livekit.plugins import noise_cancellation, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

from agent.intake_agent import IntakeAgent
from agent.prompts.system_prompt import GREETING_INSTRUCTIONS

load_dotenv(".env.local")

server = AgentServer()


def prewarm(proc: agents.JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session(agent_name="patient-intake")
async def entrypoint(ctx: agents.JobContext):
    session = AgentSession(
        stt="deepgram/nova-3:multi",
        llm="anthropic/claude-sonnet-4-20250514",
        tts="cartesia/sonic-3",
        vad=ctx.proc.userdata["vad"],
        turn_detection=MultilingualModel(),
    )

    agent = IntakeAgent(job_context=ctx)

    await session.start(
        room=ctx.room,
        agent=agent,
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=lambda params: (
                    noise_cancellation.BVCTelephony()
                    if params.participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP
                    else noise_cancellation.BVC()
                ),
            ),
        ),
    )

    await session.generate_reply(instructions=GREETING_INSTRUCTIONS)


if __name__ == "__main__":
    agents.cli.run_app(server)
```

- [ ] **Step 4: Test that the agent module imports without errors**

```bash
cd agent && python -c "from agent.intake_agent import IntakeAgent; print('Import OK')" && cd ..
# Expected: "Import OK"
```

Note: Full integration testing of the voice agent requires LiveKit Cloud credentials and a running LiveKit server. For the prototype, manual testing via the LiveKit Playground is the primary test method (see Task 10).

- [ ] **Step 5: Commit**

```bash
git add agent/prompts/ agent/intake_agent.py agent/main.py
git commit -m "feat: LiveKit voice agent with intake conversation flow and tool calling"
```

---

### Task 8: Next.js Dashboard Scaffolding

**Files:**
- Create: `dashboard/` (via create-next-app)
- Create: `dashboard/src/lib/api.ts`
- Create: `dashboard/src/components/Sidebar.tsx`
- Create: `dashboard/src/components/MetricCard.tsx`
- Create: `dashboard/src/app/layout.tsx`

- [ ] **Step 1: Scaffold Next.js project**

```bash
npx create-next-app@latest dashboard \
  --typescript \
  --tailwind \
  --eslint \
  --app \
  --src-dir \
  --no-import-alias \
  --use-npm
```

- [ ] **Step 2: Install additional dependencies**

```bash
cd dashboard
npx shadcn@latest init -d
npx shadcn@latest add badge button card input table select
npm install recharts @tanstack/react-query
cd ..
```

- [ ] **Step 3: Create `dashboard/src/lib/api.ts`**

```typescript
const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8002";

export interface CallSummary {
  id: string;
  phone_number: string;
  status: "active" | "completed" | "transferred" | "abandoned";
  started_at: string;
  ended_at: string | null;
  duration_seconds: number | null;
  transfer_reason: string | null;
}

export interface TranscriptEntry {
  id: string;
  role: "agent" | "patient";
  content: string;
  timestamp: string;
  metrics: TurnMetrics | null;
}

export interface TurnMetrics {
  stt_latency_ms: number | null;
  llm_latency_ms: number | null;
  tts_latency_ms: number | null;
  total_latency_ms: number | null;
  llm_tokens_used: number | null;
  tool_calls_made: number | null;
  estimated_cost_cents: number | null;
}

export interface CallMetrics {
  total_calls: number;
  completed_calls: number;
  transferred_calls: number;
  abandoned_calls: number;
  avg_duration_seconds: number | null;
  avg_total_latency_ms: number | null;
  completion_rate: number;
}

export interface KnowledgeDocument {
  id: string;
  filename: string;
  doc_type: string;
  chunk_count: number;
  indexed_at: string;
}

async function fetchApi<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, init);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export const api = {
  getCalls: (status?: string) =>
    fetchApi<CallSummary[]>(`/calls${status ? `?status=${status}` : ""}`),

  getCall: (id: string) => fetchApi<CallSummary>(`/calls/${id}`),

  getCallMetrics: () => fetchApi<CallMetrics>("/calls/metrics"),

  getTranscript: (callId: string) =>
    fetchApi<TranscriptEntry[]>(`/calls/${callId}/transcript`),

  getDocuments: () => fetchApi<KnowledgeDocument[]>("/knowledge/documents"),

  searchKnowledge: (query: string, docType?: string) =>
    fetchApi<any[]>("/knowledge/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, doc_type: docType }),
    }),
};
```

- [ ] **Step 4: Create `dashboard/src/components/Sidebar.tsx`**

```tsx
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_ITEMS = [
  { href: "/", label: "Overview" },
  { href: "/calls", label: "Call History" },
  { href: "/knowledge", label: "Knowledge Base" },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-56 bg-slate-900 text-white min-h-screen p-4 flex flex-col">
      <div className="text-lg font-bold pb-4 mb-4 border-b border-slate-700">
        Intake Monitor
      </div>
      <nav className="flex flex-col gap-1">
        {NAV_ITEMS.map((item) => {
          const isActive =
            item.href === "/"
              ? pathname === "/"
              : pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`px-3 py-2 rounded-md text-sm ${
                isActive
                  ? "bg-slate-700 text-white"
                  : "text-slate-400 hover:text-white hover:bg-slate-800"
              }`}
            >
              {item.label}
            </Link>
          );
        })}
      </nav>
      <div className="mt-auto pt-4 border-t border-slate-700 text-xs text-slate-500">
        <a
          href={process.env.NEXT_PUBLIC_LANGFUSE_URL || "#"}
          target="_blank"
          rel="noopener noreferrer"
          className="hover:text-slate-300"
        >
          Langfuse →
        </a>
        <div className="mt-1">LLM traces & cost</div>
      </div>
    </aside>
  );
}
```

- [ ] **Step 5: Create `dashboard/src/components/MetricCard.tsx`**

```tsx
interface MetricCardProps {
  title: string;
  value: string;
  subtitle?: string;
  trend?: "up" | "down" | "neutral";
}

export function MetricCard({ title, value, subtitle, trend }: MetricCardProps) {
  const trendColor =
    trend === "up"
      ? "text-green-500"
      : trend === "down"
        ? "text-red-500"
        : "text-slate-500";

  return (
    <div className="bg-white rounded-lg p-4 shadow-sm border">
      <div className="text-xs text-slate-500 uppercase tracking-wide">
        {title}
      </div>
      <div className="text-3xl font-bold mt-1">{value}</div>
      {subtitle && (
        <div className={`text-xs mt-1 ${trendColor}`}>{subtitle}</div>
      )}
    </div>
  );
}
```

- [ ] **Step 6: Update `dashboard/src/app/layout.tsx`**

Replace the default layout:

```tsx
import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { Sidebar } from "../components/Sidebar";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Patient Intake Monitor",
  description: "Monitoring dashboard for AI patient intake agent",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <div className="flex min-h-screen">
          <Sidebar />
          <main className="flex-1 bg-slate-50 p-6">{children}</main>
        </div>
      </body>
    </html>
  );
}
```

- [ ] **Step 7: Verify it builds**

```bash
cd dashboard && npm run build && cd ..
# Expected: Build succeeds
```

- [ ] **Step 8: Commit**

```bash
git add dashboard/
git commit -m "feat: Next.js dashboard scaffolding with sidebar, metrics, and API client"
```

---

### Task 9: Dashboard Pages

**Files:**
- Create: `dashboard/src/app/page.tsx`
- Create: `dashboard/src/components/CallList.tsx`
- Create: `dashboard/src/components/LatencyChart.tsx`
- Create: `dashboard/src/app/calls/page.tsx`
- Create: `dashboard/src/app/calls/[id]/page.tsx`
- Create: `dashboard/src/components/TranscriptView.tsx`
- Create: `dashboard/src/app/knowledge/page.tsx`

- [ ] **Step 1: Create `dashboard/src/components/CallList.tsx`**

```tsx
import Link from "next/link";
import { Badge } from "./ui/badge";
import type { CallSummary } from "../lib/api";

const STATUS_COLORS: Record<string, string> = {
  completed: "bg-green-100 text-green-700",
  transferred: "bg-yellow-100 text-yellow-700",
  abandoned: "bg-red-100 text-red-700",
  active: "bg-blue-100 text-blue-700",
};

function formatDuration(seconds: number | null): string {
  if (!seconds) return "-";
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export function CallList({ calls }: { calls: CallSummary[] }) {
  if (calls.length === 0) {
    return (
      <p className="text-slate-500 text-sm py-8 text-center">No calls yet.</p>
    );
  }

  return (
    <div className="divide-y">
      {calls.map((call) => (
        <Link
          key={call.id}
          href={`/calls/${call.id}`}
          className="flex items-center justify-between py-3 px-2 hover:bg-slate-50 rounded"
        >
          <div>
            <div className="font-medium text-sm">{call.phone_number}</div>
            <div className="text-xs text-slate-500">
              {new Date(call.started_at).toLocaleString()}
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Badge className={STATUS_COLORS[call.status] || ""}>
              {call.status}
            </Badge>
            <span className="text-sm text-slate-500 w-12 text-right">
              {formatDuration(call.duration_seconds)}
            </span>
          </div>
        </Link>
      ))}
    </div>
  );
}
```

- [ ] **Step 2: Create `dashboard/src/components/LatencyChart.tsx`**

```tsx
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
        <Tooltip formatter={(v: number) => `${v}ms`} />
        <Bar dataKey="value" radius={[0, 4, 4, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}
```

- [ ] **Step 3: Create `dashboard/src/app/page.tsx` (Overview)**

```tsx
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
```

- [ ] **Step 4: Create `dashboard/src/app/calls/page.tsx` (Call History)**

```tsx
"use client";

import { useEffect, useState } from "react";
import { CallList } from "../../components/CallList";
import { api, type CallSummary } from "../../lib/api";

export default function CallHistoryPage() {
  const [calls, setCalls] = useState<CallSummary[]>([]);
  const [filter, setFilter] = useState<string>("");

  useEffect(() => {
    api.getCalls(filter || undefined).then(setCalls).catch(() => {});
  }, [filter]);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Call History</h1>
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="border rounded-md px-3 py-1.5 text-sm"
        >
          <option value="">All statuses</option>
          <option value="completed">Completed</option>
          <option value="transferred">Transferred</option>
          <option value="abandoned">Abandoned</option>
          <option value="active">Active</option>
        </select>
      </div>
      <div className="bg-white rounded-lg p-4 shadow-sm border">
        <CallList calls={calls} />
      </div>
    </div>
  );
}
```

- [ ] **Step 5: Create `dashboard/src/components/TranscriptView.tsx`**

```tsx
import type { TranscriptEntry } from "../lib/api";

export function TranscriptView({
  entries,
}: {
  entries: TranscriptEntry[];
}) {
  return (
    <div className="space-y-3">
      {entries.map((entry) => (
        <div
          key={entry.id}
          className={`flex gap-3 ${entry.role === "agent" ? "" : "flex-row-reverse"}`}
        >
          <div
            className={`max-w-[70%] rounded-lg p-3 text-sm ${
              entry.role === "agent"
                ? "bg-blue-50 text-blue-900"
                : "bg-slate-100 text-slate-900"
            }`}
          >
            <div className="font-medium text-xs mb-1 opacity-60">
              {entry.role === "agent" ? "Agent" : "Patient"}
              {entry.metrics?.total_latency_ms && (
                <span className="ml-2 text-slate-400">
                  {entry.metrics.total_latency_ms}ms
                </span>
              )}
            </div>
            <div>{entry.content}</div>
          </div>
        </div>
      ))}
    </div>
  );
}
```

- [ ] **Step 6: Create `dashboard/src/app/calls/[id]/page.tsx` (Transcript Viewer)**

```tsx
"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { TranscriptView } from "../../../components/TranscriptView";
import { api, type CallSummary, type TranscriptEntry } from "../../../lib/api";
import { Badge } from "../../../components/ui/badge";

export default function CallDetailPage() {
  const params = useParams();
  const callId = params.id as string;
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
```

- [ ] **Step 7: Create `dashboard/src/app/knowledge/page.tsx`**

```tsx
"use client";

import { useEffect, useState } from "react";
import { api, type KnowledgeDocument } from "../../lib/api";
import { Badge } from "../../components/ui/badge";

export default function KnowledgePage() {
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<any[]>([]);

  useEffect(() => {
    api.getDocuments().then(setDocuments).catch(() => {});
  }, []);

  const handleSearch = async () => {
    if (!query.trim()) return;
    const r = await api.searchKnowledge(query);
    setResults(r);
  };

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">Knowledge Base</h1>

      <div className="grid grid-cols-2 gap-6">
        <div className="bg-white rounded-lg p-4 shadow-sm border">
          <h2 className="font-bold mb-3">Indexed Documents</h2>
          {documents.length === 0 ? (
            <p className="text-slate-500 text-sm">
              No documents indexed. Upload documents via the API.
            </p>
          ) : (
            <div className="divide-y">
              {documents.map((doc) => (
                <div key={doc.id} className="py-2 flex justify-between">
                  <div>
                    <div className="text-sm font-medium">{doc.filename}</div>
                    <div className="text-xs text-slate-500">
                      {doc.chunk_count} chunks
                    </div>
                  </div>
                  <Badge variant="outline">{doc.doc_type}</Badge>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-white rounded-lg p-4 shadow-sm border">
          <h2 className="font-bold mb-3">Test Search</h2>
          <div className="flex gap-2 mb-4">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSearch()}
              placeholder="Search knowledge base..."
              className="flex-1 border rounded-md px-3 py-1.5 text-sm"
            />
            <button
              onClick={handleSearch}
              className="bg-slate-900 text-white px-4 py-1.5 rounded-md text-sm hover:bg-slate-800"
            >
              Search
            </button>
          </div>
          <div className="space-y-3">
            {results.map((r, i) => (
              <div key={i} className="border rounded-md p-3 text-sm">
                <div className="flex justify-between mb-1">
                  <span className="text-xs text-slate-500">{r.source}</span>
                  <span className="text-xs text-slate-400">
                    Score: {r.score?.toFixed(2)}
                  </span>
                </div>
                <div className="text-slate-700">{r.content}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 8: Verify build**

```bash
cd dashboard && npm run build && cd ..
# Expected: Build succeeds
```

- [ ] **Step 9: Commit**

```bash
git add dashboard/src/
git commit -m "feat: dashboard pages — overview, call history, transcript viewer, knowledge base"
```

---

### Task 10: Integration Test & End-to-End Verification

**Files:**
- Create: `scripts/seed-knowledge.py`
- Create: `scripts/seed-test-calls.py`

- [ ] **Step 1: Create `scripts/seed-knowledge.py`**

This script indexes the sample clinic documents into Chroma via the API.

```python
"""Seed the knowledge base with sample clinic documents."""
import os
import httpx

API_URL = os.environ.get("API_URL", "http://localhost:8002")

DOCUMENTS = [
    ("knowledge/faqs/general-faq.txt", "faq"),
    ("knowledge/policies/cancellation-policy.txt", "policy"),
    ("knowledge/procedures/spinal-fusion.txt", "procedure"),
    ("knowledge/providers/doctors.txt", "provider_info"),
]


def main():
    for filepath, doc_type in DOCUMENTS:
        with open(filepath, "rb") as f:
            resp = httpx.post(
                f"{API_URL}/knowledge/upload",
                files={"file": (os.path.basename(filepath), f, "text/plain")},
                params={"doc_type": doc_type},
            )
            if resp.status_code == 200:
                data = resp.json()
                print(f"Indexed {filepath}: {data['chunks']} chunks")
            else:
                print(f"Failed to index {filepath}: {resp.status_code} {resp.text}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Create `scripts/seed-test-calls.py`**

This script inserts sample call data into PostgreSQL for dashboard testing.

```python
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

    # Create sample calls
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

        # Add sample transcript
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
```

- [ ] **Step 3: Start all services and seed data**

```bash
# Start infrastructure
docker compose up -d

# Wait for services to be ready
sleep 5

# Seed knowledge base
python scripts/seed-knowledge.py
# Expected: 4 documents indexed

# Seed test calls
python scripts/seed-test-calls.py
# Expected: 5 calls created
```

- [ ] **Step 4: Verify dashboard shows data**

```bash
cd dashboard && npm run dev &
# Open http://localhost:3000
# Expected: Overview shows 5 calls, metrics, and latency chart
# Expected: Call History shows list of calls with status badges
# Expected: Clicking a call shows transcript
# Expected: Knowledge Base shows indexed documents and search works
```

- [ ] **Step 5: Verify API endpoints**

```bash
curl http://localhost:8002/health
# Expected: {"status":"ok"}

curl http://localhost:8002/calls
# Expected: List of 5 calls

curl http://localhost:8002/calls/metrics
# Expected: Metrics JSON with completion_rate

curl "http://localhost:8002/knowledge/search" -X POST -H "Content-Type: application/json" -d '{"query":"what insurance do you accept"}'
# Expected: Relevant FAQ chunks returned
```

- [ ] **Step 6: Test voice agent locally (requires LiveKit Cloud account)**

```bash
# Set up .env.local with your LiveKit Cloud credentials
cp .env.example agent/.env.local
# Edit agent/.env.local with real API keys

# Run the agent
cd agent && python main.py dev
# Expected: Agent connects to LiveKit Cloud and is ready to accept calls

# Test via LiveKit Playground:
# 1. Go to https://cloud.livekit.io
# 2. Open a room
# 3. Create an agent dispatch for "patient-intake"
# 4. Join the room with audio — you should hear the greeting
```

- [ ] **Step 7: Commit scripts**

```bash
git add scripts/
git commit -m "feat: seed scripts for knowledge base and test call data"
```

---

### Task 11: Dockerfiles & Final Polish

**Files:**
- Create: `api/Dockerfile` (if not already created)
- Create: `dashboard/Dockerfile`
- Update: `docker-compose.yml` (ensure all services work)

- [ ] **Step 1: Create `dashboard/Dockerfile`**

```dockerfile
FROM node:20-slim AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:20-slim
WORKDIR /app
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public
ENV PORT=3000
CMD ["node", "server.js"]
```

Add to `dashboard/next.config.ts`:
```typescript
const nextConfig = {
  output: "standalone",
};
export default nextConfig;
```

- [ ] **Step 2: Test full Docker Compose stack**

```bash
docker compose up --build -d
sleep 10
curl http://localhost:8002/health
# Expected: {"status":"ok"}
curl http://localhost:8001/providers
# Expected: List of providers
curl http://localhost:3000
# Expected: Dashboard HTML
```

- [ ] **Step 3: Run all tests**

```bash
pytest tests/ -v
# Expected: All tests pass
```

- [ ] **Step 4: Commit**

```bash
git add dashboard/Dockerfile dashboard/next.config.ts docker-compose.yml
git commit -m "feat: Docker setup for full stack deployment"
```

---

### Task 12: Documentation

**Files:**
- Create: `README.md`

- [ ] **Step 1: Create `README.md`**

```markdown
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
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add README with setup instructions"
```
