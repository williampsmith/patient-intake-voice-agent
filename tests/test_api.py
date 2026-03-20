import pytest
from httpx import ASGITransport, AsyncClient
from unittest.mock import AsyncMock, patch


@pytest.fixture(autouse=True)
def mock_db():
    mock_pool = AsyncMock()
    targets = [
        "api.db.connection.get_pool",
        "api.routers.calls.get_pool",
        "api.routers.transcripts.get_pool",
        "api.routers.patients.get_pool",
        "api.routers.knowledge.get_pool",
    ]
    patches = [patch(t, return_value=mock_pool) for t in targets]
    for p in patches:
        p.start()
    yield mock_pool
    for p in patches:
        p.stop()


@pytest.fixture
async def client(mock_db):
    from api.main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.anyio
async def test_health_check(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@pytest.mark.anyio
async def test_list_calls(client, mock_db):
    mock_db.fetch = AsyncMock(return_value=[])
    resp = await client.get("/calls")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.anyio
async def test_get_call_metrics(client, mock_db):
    mock_db.fetchrow = AsyncMock(return_value={
        "total_calls": 10,
        "completed_calls": 7,
        "transferred_calls": 2,
        "abandoned_calls": 1,
        "avg_duration_seconds": 167.5,
        "avg_total_latency_ms": 780.0,
    })
    resp = await client.get("/calls/metrics")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_calls"] == 10
    assert data["completion_rate"] == 0.7


@pytest.mark.anyio
async def test_list_patients(client, mock_db):
    mock_db.fetch = AsyncMock(return_value=[])
    resp = await client.get("/patients")
    assert resp.status_code == 200
