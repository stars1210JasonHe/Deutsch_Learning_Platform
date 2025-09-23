from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.core.config import settings
from app.main import app
from app.services.rag.ingest import ingest_sources
from app.services.rag.retriever import RagRetriever


class DummyOpenAIService:
    """Test double that avoids external API calls."""

    def __init__(self, *_, **__):
        pass

    async def embed_texts(self, texts, model=None, batch_size=32):
        # Return fixed-size vectors so cosine similarity works deterministically.
        return [[1.0, 0.0, 0.0, 0.0] for _ in texts]

    async def chat_completion(self, messages, max_tokens=600, temperature=0.2):
        user_msg = messages[-1]["content"]
        return {
            "content": f"Grounded response for: {user_msg[:50]}",
            "usage": {"total_tokens": len(user_msg)},
        }


@pytest.fixture
def dummy_openai(monkeypatch):
    # Patch every RAG module that imports OpenAIService.
    monkeypatch.setattr("app.services.rag.ingest.OpenAIService", DummyOpenAIService)
    monkeypatch.setattr("app.services.rag.retriever.OpenAIService", DummyOpenAIService)
    monkeypatch.setattr("app.services.rag.chains.OpenAIService", DummyOpenAIService)
    return DummyOpenAIService


@pytest.fixture
def enable_rag(monkeypatch):
    original_enabled = settings.rag_enabled
    original_vector_path = settings.rag_vector_path
    original_token = settings.rag_refresh_token

    settings.rag_enabled = True
    settings.rag_refresh_token = "test-refresh-token"

    yield settings

    settings.rag_enabled = original_enabled
    settings.rag_vector_path = original_vector_path
    settings.rag_refresh_token = original_token


@pytest_asyncio.fixture
async def sample_corpus(tmp_path: Path, enable_rag, dummy_openai):
    vector_dir = tmp_path / "vector_store"
    source_dir = tmp_path / "corpus"
    source_dir.mkdir(parents=True, exist_ok=True)
    source_file = source_dir / "grammar_tips.md"
    source_file.write_text(
        """# Grammar Tips\n\nKonjugiere regelmaessige Verben im Praesens.""",
        encoding="utf-8",
    )

    enable_rag.rag_vector_path = str(vector_dir)

    await ingest_sources(
        [source_file],
        vector_path=vector_dir,
        workspace_root=tmp_path,
    )

    return {
        "vector_dir": vector_dir,
        "source_file": source_file,
        "workspace": tmp_path,
    }


@pytest.mark.asyncio
async def test_ingest_and_retrieve_roundtrip(tmp_path: Path, enable_rag, dummy_openai):
    vector_dir = tmp_path / "store"
    sample_md = tmp_path / "sample.md"
    sample_md.write_text(
        """# Notes\n\nDer Artikel 'der' wird fuer maskuline Nomen verwendet.""",
        encoding="utf-8",
    )
    enable_rag.rag_vector_path = str(vector_dir)

    await ingest_sources([sample_md], vector_path=vector_dir, workspace_root=tmp_path)

    retriever = RagRetriever(vector_path=vector_dir)
    results = await retriever.retrieve("Wann benutze ich den Artikel der?", top_k=1)

    assert results, "Expected at least one retrieved chunk"
    assert results[0]["metadata"]["source_name"] == "sample"


@pytest.mark.asyncio
async def test_rag_query_endpoint_returns_sources(sample_corpus):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.post(
            "/api/rag/query",
            json={"question": "Wie konjugiere ich ein regelmaessiges Verb?"},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["answer"].startswith("Grounded response")
    assert payload["sources"], "Sources list should not be empty"


@pytest.mark.asyncio
async def test_rag_status_reports_index(sample_corpus):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/api/rag/status")

    assert response.status_code == 200
    status = response.json()
    assert status["chunk_count"] > 0
    assert status["document_count"] == 1


@pytest.mark.asyncio
async def test_rag_refresh_requires_valid_token(sample_corpus):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        # Wrong token -> 403
        bad = await client.post(
            "/api/rag/refresh",
            json={"token": "bad-token", "paths": [str(sample_corpus["source_file"].parent)]},
        )
        assert bad.status_code == 403

        # Correct token -> success
        good = await client.post(
            "/api/rag/refresh",
            json={
                "token": "test-refresh-token",
                "paths": [str(sample_corpus["source_file"].parent)],
                "vector_path": str(sample_corpus["vector_dir"]),
            },
        )
        assert good.status_code == 200
        summary = good.json()["summary"]
        assert summary["indexed_files"] >= 1