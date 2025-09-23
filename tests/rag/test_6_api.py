"""Test 6: RAG API Endpoints"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock
from pathlib import Path
from fastapi import HTTPException
from app.main import app


class TestRAGAPI:
    """Test RAG API endpoints"""

    @pytest.fixture
    def client(self):
        """Create test client"""
        return TestClient(app)

    @pytest.fixture
    def mock_rag_chain(self):
        """Create mock RagChain"""
        mock_chain = MagicMock()
        mock_chain.run = AsyncMock(return_value={
            "answer": "German nouns have three genders: masculine (der), feminine (die), and neuter (das).",
            "sources": [
                {
                    "chunk_id": "grammar::chunk1",
                    "source": "german_grammar",
                    "score": 0.95,
                    "metadata": {"source_type": "markdown", "page": 1}
                }
            ],
            "usage": {"prompt_tokens": 100, "completion_tokens": 30, "total_tokens": 130}
        })
        return mock_chain

    @pytest.fixture
    def mock_rag_retriever(self):
        """Create mock RagRetriever"""
        mock_retriever = MagicMock()
        mock_retriever.status.return_value = {
            "vector_path": "/test/path",
            "document_count": 5,
            "chunk_count": 25,
            "manifest": {"test.md": {"checksum": "abc123", "chunk_count": 3}}
        }
        return mock_retriever

    def test_rag_query_endpoint_success(self, client, mock_rag_chain):
        """Test successful RAG query"""
        with patch('app.api.rag.RagChain', return_value=mock_rag_chain), \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True

            response = client.post("/api/rag/query", json={
                "question": "What are German noun genders?",
                "top_k": 3,
                "score_threshold": 0.8
            })

            assert response.status_code == 200
            data = response.json()

            # Verify response structure
            assert "answer" in data
            assert "sources" in data
            assert "usage" in data

            # Verify content
            assert "German nouns have three genders" in data["answer"]
            assert len(data["sources"]) > 0
            assert data["sources"][0]["chunk_id"] == "grammar::chunk1"

            # Verify chain was called with correct parameters
            mock_rag_chain.run.assert_called_once_with(
                question="What are German noun genders?",
                filters=None,
                top_k=3,
                score_threshold=0.8
            )

    def test_rag_query_with_filters(self, client, mock_rag_chain):
        """Test RAG query with filters"""
        with patch('app.api.rag.RagChain', return_value=mock_rag_chain), \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True

            response = client.post("/api/rag/query", json={
                "question": "Test question",
                "filters": {"source_type": "markdown", "level": "beginner"},
                "top_k": 2
            })

            assert response.status_code == 200

            # Verify filters were passed to chain
            call_args = mock_rag_chain.run.call_args
            assert call_args[1]["filters"] == {"source_type": "markdown", "level": "beginner"}

    def test_rag_query_minimal_request(self, client, mock_rag_chain):
        """Test RAG query with minimal required fields"""
        with patch('app.api.rag.RagChain', return_value=mock_rag_chain), \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True

            response = client.post("/api/rag/query", json={
                "question": "Simple question"
            })

            assert response.status_code == 200

            # Verify optional parameters are None
            call_args = mock_rag_chain.run.call_args
            assert call_args[1]["filters"] is None
            assert call_args[1]["top_k"] is None
            assert call_args[1]["score_threshold"] is None

    def test_rag_query_validation_errors(self, client):
        """Test validation errors in RAG query"""
        with patch('app.core.config.settings') as mock_settings:
            mock_settings.rag_enabled = True

            # Test missing question
            response = client.post("/api/rag/query", json={})
            assert response.status_code == 422

            # Test question too short
            response = client.post("/api/rag/query", json={"question": "Hi"})
            assert response.status_code == 422

            # Test question too long
            long_question = "a" * 2001
            response = client.post("/api/rag/query", json={"question": long_question})
            assert response.status_code == 422

            # Test invalid top_k
            response = client.post("/api/rag/query", json={
                "question": "Valid question",
                "top_k": 0
            })
            assert response.status_code == 422

            response = client.post("/api/rag/query", json={
                "question": "Valid question",
                "top_k": 15
            })
            assert response.status_code == 422

            # Test invalid score_threshold
            response = client.post("/api/rag/query", json={
                "question": "Valid question",
                "score_threshold": -2.0
            })
            assert response.status_code == 422

            response = client.post("/api/rag/query", json={
                "question": "Valid question",
                "score_threshold": 2.0
            })
            assert response.status_code == 422

    def test_rag_query_rag_disabled(self, client):
        """Test RAG query when RAG is disabled"""
        with patch('app.core.config.settings') as mock_settings:
            mock_settings.rag_enabled = False

            response = client.post("/api/rag/query", json={
                "question": "Test question"
            })

            assert response.status_code == 503
            assert "RAG features are disabled" in response.json()["detail"]

    def test_rag_status_endpoint_success(self, client, mock_rag_retriever):
        """Test successful RAG status"""
        with patch('app.api.rag.RagRetriever', return_value=mock_rag_retriever), \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True

            response = client.get("/api/rag/status")

            assert response.status_code == 200
            data = response.json()

            # Verify response structure
            assert "vector_path" in data
            assert "document_count" in data
            assert "chunk_count" in data
            assert "manifest" in data

            # Verify content
            assert data["vector_path"] == "/test/path"
            assert data["document_count"] == 5
            assert data["chunk_count"] == 25
            assert isinstance(data["manifest"], dict)

            # Verify retriever was called
            mock_rag_retriever.status.assert_called_once()

    def test_rag_status_rag_disabled(self, client):
        """Test RAG status when RAG is disabled"""
        with patch('app.core.config.settings') as mock_settings:
            mock_settings.rag_enabled = False

            response = client.get("/api/rag/status")

            assert response.status_code == 503
            assert "RAG features are disabled" in response.json()["detail"]

    def test_rag_refresh_endpoint_success(self, client):
        """Test successful RAG refresh"""
        mock_ingest_result = {
            "status": "ok",
            "summary": {
                "indexed_files": 3,
                "chunks_indexed": 15,
                "total_files": 3,
                "total_chunks": 15
            }
        }

        with patch('app.api.rag.ingest_sources') as mock_ingest, \
             patch('app.api.rag.collect_source_files') as mock_collect, \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True
            mock_settings.rag_refresh_token = "test_token_123"

            mock_collect.return_value = ["/path/to/file1.md", "/path/to/file2.pdf"]
            mock_ingest.return_value = mock_ingest_result["summary"]

            response = client.post("/api/rag/refresh", json={
                "token": "test_token_123"
            })

            assert response.status_code == 200
            data = response.json()

            assert data["status"] == "ok"
            assert "summary" in data
            assert data["summary"]["indexed_files"] == 3

            # Verify functions were called
            mock_collect.assert_called_once()
            mock_ingest.assert_called_once()

    def test_rag_refresh_with_custom_paths(self, client):
        """Test RAG refresh with custom paths"""
        with patch('app.api.rag.ingest_sources') as mock_ingest, \
             patch('app.api.rag.collect_source_files') as mock_collect, \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True
            mock_settings.rag_refresh_token = "test_token_123"

            mock_collect.return_value = ["/custom/file1.md"]
            mock_ingest.return_value = {"indexed_files": 1}

            response = client.post("/api/rag/refresh", json={
                "token": "test_token_123",
                "paths": ["/custom/path"],
                "vector_path": "/custom/vector/path"
            })

            assert response.status_code == 200

            # Verify custom paths were used
            call_args = mock_collect.call_args[0][0]
            from pathlib import Path
            assert Path(call_args[0]) == Path("/custom/path")

    def test_rag_refresh_invalid_token(self, client):
        """Test RAG refresh with invalid token"""
        with patch('app.core.config.settings') as mock_settings:
            mock_settings.rag_enabled = True
            mock_settings.rag_refresh_token = "correct_token"

            response = client.post("/api/rag/refresh", json={
                "token": "wrong_token"
            })

            assert response.status_code == 403
            assert "Invalid refresh token" in response.json()["detail"]

    def test_rag_refresh_no_token_configured(self, client):
        """Test RAG refresh when no token is configured"""
        with patch('app.core.config.settings') as mock_settings:
            mock_settings.rag_enabled = True
            mock_settings.rag_refresh_token = None

            response = client.post("/api/rag/refresh", json={
                "token": "any_token"
            })

            assert response.status_code == 400
            assert "RAG refresh token is not configured" in response.json()["detail"]

    def test_rag_refresh_no_valid_paths(self, client):
        """Test RAG refresh when no valid paths are found"""
        with patch('app.api.rag.collect_source_files') as mock_collect, \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True
            mock_settings.rag_refresh_token = "test_token"

            mock_collect.return_value = []

            response = client.post("/api/rag/refresh", json={
                "token": "test_token",
                "paths": ["/nonexistent/path"]
            })

            assert response.status_code == 400
            assert "No ingestible files discovered" in response.json()["detail"]

    def test_rag_refresh_rag_disabled(self, client):
        """Test RAG refresh when RAG is disabled"""
        with patch('app.core.config.settings') as mock_settings:
            mock_settings.rag_enabled = False

            response = client.post("/api/rag/refresh", json={
                "token": "test_token"
            })

            assert response.status_code == 503
            assert "RAG features are disabled" in response.json()["detail"]

    def test_rag_endpoints_error_handling(self, client):
        """Test error handling in RAG endpoints"""
        with patch('app.api.rag.RagChain') as mock_chain_class, \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True

            # Simulate exception in chain
            mock_chain = MagicMock()
            mock_chain.run = AsyncMock(side_effect=Exception("Test error"))
            mock_chain_class.return_value = mock_chain

            response = client.post("/api/rag/query", json={
                "question": "Test question"
            })

            # Should return 500 error for unhandled exceptions
            assert response.status_code == 500

    def test_rag_response_schemas(self, client, mock_rag_chain):
        """Test that responses match expected schemas"""
        with patch('app.api.rag.RagChain', return_value=mock_rag_chain), \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True

            # Test query response schema
            response = client.post("/api/rag/query", json={
                "question": "Test question"
            })

            assert response.status_code == 200
            data = response.json()

            # Verify RagAnswer schema
            assert isinstance(data["answer"], str)
            assert isinstance(data["sources"], list)

            for source in data["sources"]:
                # Verify RagSource schema
                assert "chunk_id" in source
                assert "source" in source
                assert "score" in source
                assert "metadata" in source
                assert isinstance(source["metadata"], dict)

    def test_default_source_directories(self, client):
        """Test that default source directories are used when no paths specified"""
        with patch('app.api.rag.collect_source_files') as mock_collect, \
             patch('app.api.rag.ingest_sources') as mock_ingest, \
             patch('app.core.config.settings') as mock_settings, \
             patch('pathlib.Path.exists') as mock_exists:

            mock_settings.rag_enabled = True
            mock_settings.rag_refresh_token = "test_token"

            # Mock that both default directories exist
            mock_exists.return_value = True
            mock_collect.return_value = ["/resources/file1.md", "/docs/file2.md"]
            mock_ingest.return_value = {"indexed_files": 2}

            response = client.post("/api/rag/refresh", json={
                "token": "test_token"
            })

            assert response.status_code == 200

            # Verify default paths were used
            call_args = mock_collect.call_args[0][0]
            path_names = [p.name for p in call_args]
            assert "resources" in path_names
            assert "docs" in path_names


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
