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
