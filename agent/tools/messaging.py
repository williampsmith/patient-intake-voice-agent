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
