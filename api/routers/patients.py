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
