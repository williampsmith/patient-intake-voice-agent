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
