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
