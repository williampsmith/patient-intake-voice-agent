import json
import re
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

    providers = list(SCHEDULES.keys())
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
