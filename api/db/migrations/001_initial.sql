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
