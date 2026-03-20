import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.mark.anyio
async def test_patient_lookup_found():
    mock_client = AsyncMock()
    mock_client.lookup_patient.return_value = {
        "id": "patient-jane-doe",
        "first_name": "Jane",
        "last_name": "Doe",
    }

    with patch("agent.tools.patient_lookup.get_ehr_client", return_value=mock_client):
        from agent.tools.patient_lookup import do_lookup_patient
        result = await do_lookup_patient("Jane", "Doe", "1985-03-15")
        assert result is not None
        assert result["first_name"] == "Jane"


@pytest.mark.anyio
async def test_patient_lookup_not_found():
    mock_client = AsyncMock()
    mock_client.lookup_patient.return_value = None

    with patch("agent.tools.patient_lookup.get_ehr_client", return_value=mock_client):
        from agent.tools.patient_lookup import do_lookup_patient
        result = await do_lookup_patient("Nobody", "Here", "2000-01-01")
        assert result is None


@pytest.mark.anyio
async def test_verify_insurance():
    mock_client = AsyncMock()
    mock_client.verify_insurance.return_value = {
        "eligible": True,
        "plan_type": "PPO",
        "copay_estimate": 40,
        "notes": "In-network",
    }

    with patch("agent.tools.insurance.get_ehr_client", return_value=mock_client):
        from agent.tools.insurance import do_verify_insurance
        result = await do_verify_insurance("Blue Cross", "BC123", "GRP001")
        assert result["eligible"] is True
        assert result["copay_estimate"] == 40


@pytest.mark.anyio
async def test_search_knowledge():
    mock_svc = MagicMock()
    mock_svc.search.return_value = [
        {"content": "Spinal fusion info", "source": "procedures.txt", "doc_type": "procedure", "score": 0.9}
    ]

    with patch("agent.tools.knowledge.get_knowledge_service", return_value=mock_svc):
        from agent.tools.knowledge import do_search_knowledge
        result = await do_search_knowledge("spinal fusion")
        assert len(result) == 1
        assert "spinal fusion" in result[0]["content"].lower()
