import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def mock_chroma():
    with patch("agent.services.rag.chromadb") as mock:
        collection = MagicMock()
        collection.query.return_value = {
            "documents": [["Spinal fusion is a surgical procedure..."]],
            "metadatas": [[{"source": "spinal-fusion.txt", "doc_type": "procedure"}]],
            "distances": [[0.15]],
        }
        mock.HttpClient.return_value.get_or_create_collection.return_value = collection
        yield collection


@pytest.fixture
def mock_openai():
    with patch("agent.services.rag.OpenAI") as mock:
        embed_response = MagicMock()
        embed_response.data = [MagicMock(embedding=[0.1] * 1536)]
        mock.return_value.embeddings.create.return_value = embed_response
        yield mock


def test_search_returns_results(mock_chroma, mock_openai):
    from agent.services.rag import KnowledgeService

    svc = KnowledgeService()
    results = svc.search("spinal fusion procedure")

    assert len(results) == 1
    assert "spinal fusion" in results[0]["content"].lower()
    assert results[0]["source"] == "spinal-fusion.txt"
    assert results[0]["score"] == 0.85


def test_search_with_doc_type_filter(mock_chroma, mock_openai):
    from agent.services.rag import KnowledgeService

    svc = KnowledgeService()
    svc.search("fusion", doc_type="procedure")

    call_kwargs = mock_chroma.query.call_args
    assert call_kwargs.kwargs.get("where") == {"doc_type": "procedure"} or \
           call_kwargs[1].get("where") == {"doc_type": "procedure"}
