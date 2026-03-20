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
