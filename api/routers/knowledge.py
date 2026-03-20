import hashlib
import os
import uuid

import chromadb
from fastapi import APIRouter, HTTPException, UploadFile
from openai import OpenAI

from api.db.connection import get_pool
from api.models.schemas import DocType, KnowledgeDocumentResponse, KnowledgeSearchResult

router = APIRouter()


def get_chroma_collection():
    client = chromadb.HttpClient(
        host=os.environ.get("CHROMA_HOST", "localhost"),
        port=int(os.environ.get("CHROMA_PORT", "8000")),
    )
    return client.get_or_create_collection(
        name="clinic_knowledge",
        metadata={"hnsw:space": "cosine"},
    )


def get_embeddings(texts: list[str]) -> list[list[float]]:
    client = OpenAI()
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=texts,
    )
    return [item.embedding for item in response.data]


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunks.append(" ".join(words[start:end]))
        start = end - overlap
    return chunks


@router.post("/upload")
async def upload_document(file: UploadFile, doc_type: DocType):
    content = (await file.read()).decode("utf-8")
    content_hash = hashlib.sha256(content.encode()).hexdigest()

    chunks = chunk_text(content)
    embeddings = get_embeddings(chunks)
    doc_id = str(uuid.uuid4())

    collection = get_chroma_collection()
    collection.add(
        ids=[f"{doc_id}-{i}" for i in range(len(chunks))],
        embeddings=embeddings,
        documents=chunks,
        metadatas=[
            {"source": file.filename, "doc_type": doc_type.value, "doc_id": doc_id, "chunk_index": i}
            for i in range(len(chunks))
        ],
    )

    pool = await get_pool()
    await pool.execute(
        """INSERT INTO knowledge_documents (id, filename, doc_type, content_hash, chunk_count)
           VALUES ($1, $2, $3, $4, $5)""",
        uuid.UUID(doc_id),
        file.filename,
        doc_type.value,
        content_hash,
        len(chunks),
    )

    return {"id": doc_id, "filename": file.filename, "chunks": len(chunks)}


@router.post("/search", response_model=list[KnowledgeSearchResult])
async def search_knowledge(query: str, doc_type: str | None = None, top_k: int = 5):
    collection = get_chroma_collection()
    embeddings = get_embeddings([query])

    where = {"doc_type": doc_type} if doc_type else None
    results = collection.query(
        query_embeddings=embeddings,
        n_results=top_k,
        where=where,
    )

    search_results = []
    for i, doc in enumerate(results["documents"][0]):
        meta = results["metadatas"][0][i]
        distance = results["distances"][0][i] if results.get("distances") else 0
        search_results.append({
            "content": doc,
            "source": meta.get("source", "unknown"),
            "doc_type": meta.get("doc_type", "unknown"),
            "score": 1 - distance,
        })
    return search_results


@router.get("/documents", response_model=list[KnowledgeDocumentResponse])
async def list_documents():
    pool = await get_pool()
    rows = await pool.fetch(
        "SELECT * FROM knowledge_documents ORDER BY indexed_at DESC"
    )
    return [dict(r) for r in rows]
