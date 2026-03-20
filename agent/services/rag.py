import os

import chromadb
from openai import OpenAI


class KnowledgeService:
    def __init__(self):
        self._chroma = chromadb.HttpClient(
            host=os.environ.get("CHROMA_HOST", "localhost"),
            port=int(os.environ.get("CHROMA_PORT", "8000")),
        )
        self._collection = self._chroma.get_or_create_collection(
            name="clinic_knowledge",
            metadata={"hnsw:space": "cosine"},
        )
        self._openai = OpenAI()

    def _embed(self, text: str) -> list[float]:
        response = self._openai.embeddings.create(
            model="text-embedding-3-small",
            input=[text],
        )
        return response.data[0].embedding

    def search(
        self, query: str, doc_type: str | None = None, top_k: int = 5
    ) -> list[dict]:
        embedding = self._embed(query)
        where = {"doc_type": doc_type} if doc_type else None
        results = self._collection.query(
            query_embeddings=[embedding],
            n_results=top_k,
            where=where,
        )
        items = []
        for i, doc in enumerate(results["documents"][0]):
            meta = results["metadatas"][0][i]
            distance = results["distances"][0][i] if results.get("distances") else 0
            items.append({
                "content": doc,
                "source": meta.get("source", "unknown"),
                "doc_type": meta.get("doc_type", "unknown"),
                "score": round(1 - distance, 3),
            })
        return items
