# tests/test_mock_ehr.py
import sys
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

# Add mock-ehr to path since it's a hyphenated directory
sys.path.insert(0, str(Path(__file__).parent.parent / "mock-ehr"))


@pytest.fixture
async def client():
    from main import app
    transport = ASGITransport(app=app)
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
