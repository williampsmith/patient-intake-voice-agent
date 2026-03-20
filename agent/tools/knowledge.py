from agent.services.rag import KnowledgeService

_service: KnowledgeService | None = None


def get_knowledge_service() -> KnowledgeService:
    global _service
    if _service is None:
        _service = KnowledgeService()
    return _service


async def do_search_knowledge(
    query: str, doc_type: str | None = None
) -> list[dict]:
    svc = get_knowledge_service()
    return svc.search(query, doc_type=doc_type)
