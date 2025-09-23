"""Test 5: RAG Chain Integration"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.rag.chains import RagChain


class TestRagChain:
    """Test RagChain functionality and integration"""

    @pytest.fixture
    def mock_retriever(self):
        """Create a mock retriever with sample context data"""
        mock_retriever = MagicMock()

        # Sample context from retriever
        sample_contexts = [
            {
                "chunk_id": "grammar::chunk1",
                "content": "German nouns have three genders: der (masculine), die (feminine), das (neuter). The gender affects the article and adjective endings.",
                "score": 0.95,
                "metadata": {
                    "source_name": "german_grammar",
                    "source_path": "docs/grammar.md",
                    "source_type": "markdown",
                    "page": 1
                }
            },
            {
                "chunk_id": "grammar::chunk2",
                "content": "Articles change based on case: Nominativ (der/die/das), Akkusativ (den/die/das), Dativ (dem/der/dem), Genitiv (des/der/des).",
                "score": 0.88,
                "metadata": {
                    "source_name": "german_grammar",
                    "source_path": "docs/grammar.md",
                    "source_type": "markdown",
                    "page": 2
                }
            }
        ]

        mock_retriever.retrieve = AsyncMock(return_value=sample_contexts)
        return mock_retriever

    @pytest.fixture
    def mock_openai_service(self):
        """Create a mock OpenAI service"""
        mock_service = AsyncMock()

        # Mock response from OpenAI
        mock_response = {
            "content": "German nouns are classified into three grammatical genders: masculine (der), feminine (die), and neuter (das). This gender system affects how articles and adjectives are used with the noun, and the articles change depending on the grammatical case (Nominativ, Akkusativ, Dativ, Genitiv).",
            "usage": {
                "prompt_tokens": 150,
                "completion_tokens": 45,
                "total_tokens": 195
            }
        }

        mock_service.chat_completion.return_value = mock_response
        return mock_service

    @pytest.mark.asyncio
    async def test_chain_initialization(self, mock_retriever):
        """Test RagChain initialization"""
        chain = RagChain(retriever=mock_retriever)

        assert chain.retriever == mock_retriever
        assert chain.openai_service == mock_retriever.openai_service

    @pytest.mark.asyncio
    async def test_chain_default_retriever(self):
        """Test RagChain with default retriever"""
        with patch('app.services.rag.chains.RagRetriever') as mock_retriever_class:
            mock_retriever_instance = MagicMock()
            mock_retriever_class.return_value = mock_retriever_instance

            chain = RagChain()

            assert chain.retriever == mock_retriever_instance
            assert chain.openai_service == mock_retriever_instance.openai_service

    @pytest.mark.asyncio
    async def test_successful_chain_run(self, mock_retriever, mock_openai_service):
        """Test successful execution of the RAG chain"""
        mock_retriever.openai_service = mock_openai_service

        chain = RagChain(retriever=mock_retriever)

        result = await chain.run(
            question="What are the German noun genders?",
            top_k=2,
            score_threshold=0.8
        )

        # Verify retriever was called with correct parameters
        mock_retriever.retrieve.assert_called_once_with(
            query="What are the German noun genders?",
            filters=None,
            top_k=2,
            score_threshold=0.8
        )

        # Verify OpenAI was called
        mock_openai_service.chat_completion.assert_called_once()

        # Verify result structure
        assert "answer" in result
        assert "sources" in result
        assert "usage" in result

        # Verify answer content
        assert isinstance(result["answer"], str)
        assert len(result["answer"]) > 0

        # Verify sources structure
        sources = result["sources"]
        assert isinstance(sources, list)
        assert len(sources) == 2  # Should match number of contexts

        for source in sources:
            assert "chunk_id" in source
            assert "source" in source
            assert "score" in source
            assert "metadata" in source

    @pytest.mark.asyncio
    async def test_chain_with_filters(self, mock_retriever, mock_openai_service):
        """Test chain execution with metadata filters"""
        mock_retriever.openai_service = mock_openai_service

        chain = RagChain(retriever=mock_retriever)

        filters = {"source_type": "markdown", "level": "beginner"}
        await chain.run(
            question="Test question",
            filters=filters,
            top_k=3,
            score_threshold=0.7
        )

        # Verify filters were passed to retriever
        mock_retriever.retrieve.assert_called_once_with(
            query="Test question",
            filters=filters,
            top_k=3,
            score_threshold=0.7
        )

    @pytest.mark.asyncio
    async def test_chain_no_contexts_found(self, mock_retriever, mock_openai_service):
        """Test chain behavior when no contexts are found"""
        # Configure retriever to return empty results
        mock_retriever.retrieve = AsyncMock(return_value=[])
        mock_retriever.openai_service = mock_openai_service

        chain = RagChain(retriever=mock_retriever)

        result = await chain.run(question="Unknown topic")

        # Should return standard "no information" response
        assert result["answer"] == "I could not find supporting material for that request."
        assert result["sources"] == []
        assert result["usage"] is None

        # OpenAI should not be called if no contexts found
        mock_openai_service.chat_completion.assert_not_called()

    @pytest.mark.asyncio
    async def test_openai_response_formats(self, mock_retriever):
        """Test handling of different OpenAI response formats"""
        # Test different response formats that might come from OpenAI
        test_responses = [
            # Standard format with 'content' key
            {"content": "Direct content response", "usage": {"total_tokens": 100}},

            # Nested format with choices array
            {
                "choices": [{"message": {"content": "Nested content response"}}],
                "usage": {"total_tokens": 120}
            },

            # Empty content
            {"content": "", "usage": {"total_tokens": 50}},

            # Missing content
            {"usage": {"total_tokens": 30}}
        ]

        expected_answers = [
            "Direct content response",
            "Nested content response",
            "",  # Empty content should return empty string
            ""   # Missing content should return empty string
        ]

        for response, expected_answer in zip(test_responses, expected_answers):
            mock_openai_service = AsyncMock()
            mock_openai_service.chat_completion.return_value = response
            mock_retriever.openai_service = mock_openai_service

            chain = RagChain(retriever=mock_retriever)
            result = await chain.run(question="Test question")

            assert result["answer"] == expected_answer

    @pytest.mark.asyncio
    async def test_prompt_construction(self, mock_retriever, mock_openai_service):
        """Test that prompts are constructed correctly"""
        mock_retriever.openai_service = mock_openai_service

        chain = RagChain(retriever=mock_retriever)

        await chain.run(question="What are German cases?")

        # Verify chat_completion was called
        call_args = mock_openai_service.chat_completion.call_args
        messages = call_args[1]["messages"]

        # Should have system and user messages
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"

        # System message should mention German tutor
        assert "German language tutor" in messages[0]["content"]

        # User message should contain the question and context
        user_content = messages[1]["content"]
        assert "What are German cases?" in user_content
        assert "Context:" in user_content

    @pytest.mark.asyncio
    async def test_source_metadata_extraction(self, mock_retriever, mock_openai_service):
        """Test proper extraction of source metadata"""
        mock_retriever.openai_service = mock_openai_service

        chain = RagChain(retriever=mock_retriever)

        result = await chain.run(question="Test question")

        sources = result["sources"]

        # Verify source metadata is properly extracted
        for i, source in enumerate(sources):
            expected_contexts = mock_retriever.retrieve.return_value
            context = expected_contexts[i]

            assert source["chunk_id"] == context["chunk_id"]
            assert source["score"] == context["score"]

            # Source name should come from metadata
            expected_source = (
                context["metadata"].get("source_name") or
                context["metadata"].get("source_path")
            )
            assert source["source"] == expected_source

            # Metadata should exclude 'content' field
            assert "content" not in source["metadata"]
            assert source["metadata"]["source_type"] == context["metadata"]["source_type"]

    @pytest.mark.asyncio
    async def test_chain_parameters_passthrough(self, mock_retriever, mock_openai_service):
        """Test that parameters are properly passed through the chain"""
        mock_retriever.openai_service = mock_openai_service

        chain = RagChain(retriever=mock_retriever)

        # Test with all optional parameters
        await chain.run(
            question="Test question",
            filters={"level": "advanced"},
            top_k=5,
            score_threshold=0.9
        )

        # Verify all parameters were passed to retriever
        mock_retriever.retrieve.assert_called_once_with(
            query="Test question",
            filters={"level": "advanced"},
            top_k=5,
            score_threshold=0.9
        )

        # Verify OpenAI call parameters
        call_kwargs = mock_openai_service.chat_completion.call_args[1]
        assert call_kwargs["max_tokens"] == 600
        assert call_kwargs["temperature"] == 0.2

    @pytest.mark.asyncio
    async def test_usage_information_passthrough(self, mock_retriever, mock_openai_service):
        """Test that usage information is properly passed through"""
        usage_info = {
            "prompt_tokens": 200,
            "completion_tokens": 50,
            "total_tokens": 250
        }

        mock_response = {
            "content": "Test response",
            "usage": usage_info
        }

        mock_openai_service.chat_completion.return_value = mock_response
        mock_retriever.openai_service = mock_openai_service

        chain = RagChain(retriever=mock_retriever)
        result = await chain.run(question="Test question")

        assert result["usage"] == usage_info


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
