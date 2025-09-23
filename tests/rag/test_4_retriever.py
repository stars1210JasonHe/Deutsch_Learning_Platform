"""Test 4: RAG Retriever Functionality"""
import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.rag.retriever import RagRetriever


class TestRagRetriever:
    """Test RagRetriever functionality"""

    @pytest.fixture
    def temp_vector_path(self):
        """Create temporary vector store path"""
        temp_dir = Path(tempfile.mkdtemp())
        yield temp_dir
        shutil.rmtree(temp_dir)

    @pytest.fixture
    def mock_vector_store(self):
        """Create a mock vector store with sample data"""
        mock_store = MagicMock()

        # Sample search results
        mock_results = [
            (
                {
                    "chunk_id": "doc1::chunk1",
                    "content": "German nouns have three genders: der (masculine), die (feminine), das (neuter)",
                    "source_path": "grammar.md",
                    "source_name": "grammar",
                    "source_type": "markdown"
                },
                0.95
            ),
            (
                {
                    "chunk_id": "doc1::chunk2",
                    "content": "The definite article changes based on case: Nominativ, Akkusativ, Dativ, Genitiv",
                    "source_path": "grammar.md",
                    "source_name": "grammar",
                    "source_type": "markdown"
                },
                0.88
            )
        ]

        mock_store.similarity_search.return_value = mock_results
        mock_store.count = 10
        mock_store.load_manifest.return_value = {
            "grammar.md": {
                "checksum": "abc123",
                "chunk_count": 5,
                "updated_at": "2024-01-01T00:00:00Z"
            }
        }

        return mock_store

    @pytest.fixture
    def mock_openai_service(self):
        """Create a mock OpenAI service"""
        mock_service = AsyncMock()
        mock_service.embed_texts.return_value = [[0.1, 0.2, 0.3, 0.4]]  # Mock embedding
        return mock_service

    def test_retriever_initialization(self, temp_vector_path):
        """Test retriever initialization"""
        with patch('app.core.config.settings') as mock_settings:
            mock_settings.rag_vector_path = str(temp_vector_path)

            retriever = RagRetriever()

            assert retriever.vector_path == temp_vector_path
            assert retriever.store is not None
            assert retriever.openai_service is not None

    def test_retriever_custom_vector_path(self, temp_vector_path):
        """Test retriever with custom vector path"""
        custom_path = temp_vector_path / "custom"
        retriever = RagRetriever(vector_path=str(custom_path))

        assert retriever.vector_path == custom_path

    @pytest.mark.asyncio
    async def test_retrieve_basic_functionality(self, temp_vector_path, mock_vector_store, mock_openai_service):
        """Test basic retrieve functionality"""
        with patch('app.services.rag.retriever.LocalVectorStore', return_value=mock_vector_store), \
             patch('app.services.rag.retriever.OpenAIService', return_value=mock_openai_service), \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True
            mock_settings.rag_embed_model = "text-embedding-3-large"
            mock_settings.rag_score_threshold = 0.65
            mock_settings.rag_top_k = 4

            retriever = RagRetriever(vector_path=str(temp_vector_path))
            results = await retriever.retrieve("What are German noun genders?")

            # Verify OpenAI embedding was called
            mock_openai_service.embed_texts.assert_called_once()

            # Verify vector store search was called
            mock_vector_store.similarity_search.assert_called_once()

            # Verify results structure
            assert isinstance(results, list)
            assert len(results) > 0

            for result in results:
                assert "chunk_id" in result
                assert "score" in result
                assert "content" in result
                assert "metadata" in result
                assert isinstance(result["metadata"], dict)

    @pytest.mark.asyncio
    async def test_retrieve_with_filters(self, temp_vector_path, mock_vector_store, mock_openai_service):
        """Test retrieve with metadata filters"""
        with patch('app.services.rag.retriever.LocalVectorStore', return_value=mock_vector_store), \
             patch('app.services.rag.retriever.OpenAIService', return_value=mock_openai_service), \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True
            mock_settings.rag_embed_model = "text-embedding-3-large"

            retriever = RagRetriever(vector_path=str(temp_vector_path))

            # Test with filters that match
            filters = {"source_type": "markdown"}
            results = await retriever.retrieve("test query", filters=filters)

            # Should return results (mock data matches filter)
            assert len(results) > 0

    @pytest.mark.asyncio
    async def test_retrieve_with_non_matching_filters(self, temp_vector_path, mock_vector_store, mock_openai_service):
        """Test retrieve with filters that don't match"""
        with patch('app.services.rag.retriever.LocalVectorStore', return_value=mock_vector_store), \
             patch('app.services.rag.retriever.OpenAIService', return_value=mock_openai_service), \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True

            retriever = RagRetriever(vector_path=str(temp_vector_path))

            # Test with filters that don't match
            filters = {"source_type": "pdf"}  # Mock data is markdown
            results = await retriever.retrieve("test query", filters=filters)

            # Should return empty results
            assert len(results) == 0

    @pytest.mark.asyncio
    async def test_retrieve_empty_query(self, temp_vector_path):
        """Test retrieve with empty query"""
        with patch('app.core.config.settings') as mock_settings:
            mock_settings.rag_enabled = True

            retriever = RagRetriever(vector_path=str(temp_vector_path))
            results = await retriever.retrieve("")

            assert results == []

    @pytest.mark.asyncio
    async def test_retrieve_with_parameters(self, temp_vector_path, mock_vector_store, mock_openai_service):
        """Test retrieve with custom top_k and score_threshold"""
        with patch('app.services.rag.retriever.LocalVectorStore', return_value=mock_vector_store), \
             patch('app.services.rag.retriever.OpenAIService', return_value=mock_openai_service), \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True
            mock_settings.rag_embed_model = "text-embedding-3-large"
            mock_settings.rag_score_threshold = 0.5
            mock_settings.rag_top_k = 2

            retriever = RagRetriever(vector_path=str(temp_vector_path))

            # Test with custom parameters
            results = await retriever.retrieve(
                "test query",
                top_k=1,
                score_threshold=0.9
            )

            # Verify the vector store was called with correct parameters
            call_args = mock_vector_store.similarity_search.call_args
            assert call_args[1]['top_k'] == 1
            assert call_args[1]['score_threshold'] == 0.9

    @pytest.mark.asyncio
    async def test_retrieve_rag_disabled(self, temp_vector_path):
        """Test retrieve when RAG is disabled"""
        with patch('app.core.config.settings') as mock_settings:
            mock_settings.rag_enabled = False

            retriever = RagRetriever(vector_path=str(temp_vector_path))

            with pytest.raises(RuntimeError, match="RAG is disabled"):
                await retriever.retrieve("test query")

    @pytest.mark.asyncio
    async def test_retrieve_no_embeddings(self, temp_vector_path, mock_openai_service):
        """Test retrieve when OpenAI returns no embeddings"""
        mock_openai_service.embed_texts.return_value = []

        with patch('app.services.rag.retriever.OpenAIService', return_value=mock_openai_service), \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True

            retriever = RagRetriever(vector_path=str(temp_vector_path))
            results = await retriever.retrieve("test query")

            assert results == []

    def test_status(self, temp_vector_path, mock_vector_store):
        """Test retriever status functionality"""
        with patch('app.services.rag.retriever.LocalVectorStore', return_value=mock_vector_store):

            retriever = RagRetriever(vector_path=str(temp_vector_path))
            status = retriever.status()

            # Verify status structure
            assert "vector_path" in status
            assert "document_count" in status
            assert "chunk_count" in status
            assert "manifest" in status

            # Verify values
            assert status["vector_path"] == str(temp_vector_path)
            assert status["document_count"] == 1  # From mock manifest
            assert status["chunk_count"] == 10   # From mock store.count
            assert isinstance(status["manifest"], dict)

    def test_metadata_filtering_logic(self, temp_vector_path, mock_vector_store, mock_openai_service):
        """Test the metadata filtering logic in detail"""
        # Create more detailed mock results with varied metadata
        detailed_mock_results = [
            (
                {
                    "chunk_id": "doc1::chunk1",
                    "content": "Content 1",
                    "source_type": "markdown",
                    "level": "beginner"
                },
                0.95
            ),
            (
                {
                    "chunk_id": "doc2::chunk1",
                    "content": "Content 2",
                    "source_type": "pdf",
                    "level": "intermediate"
                },
                0.88
            ),
            (
                {
                    "chunk_id": "doc3::chunk1",
                    "content": "Content 3",
                    "source_type": "markdown",
                    "level": "beginner"
                },
                0.82
            )
        ]

        mock_vector_store.similarity_search.return_value = detailed_mock_results

        with patch('app.services.rag.retriever.LocalVectorStore', return_value=mock_vector_store), \
             patch('app.services.rag.retriever.OpenAIService', return_value=mock_openai_service), \
             patch('app.core.config.settings') as mock_settings:

            mock_settings.rag_enabled = True

            retriever = RagRetriever(vector_path=str(temp_vector_path))

            # Test filtering by single criterion
            import asyncio
            results = asyncio.run(retriever.retrieve("test", filters={"source_type": "markdown"}))
            assert len(results) == 2  # Should match doc1 and doc3

            # Test filtering by multiple criteria
            results = asyncio.run(retriever.retrieve("test", filters={"source_type": "markdown", "level": "beginner"}))
            assert len(results) == 2  # Should match doc1 and doc3

            # Test filtering with no matches
            results = asyncio.run(retriever.retrieve("test", filters={"source_type": "docx"}))
            assert len(results) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])