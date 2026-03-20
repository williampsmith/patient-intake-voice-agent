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
