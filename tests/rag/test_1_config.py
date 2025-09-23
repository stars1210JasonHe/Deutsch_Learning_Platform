"""Test 1: RAG Configuration and Settings"""
import pytest
from pathlib import Path
from app.core.config import settings


class TestRAGConfiguration:
    """Test RAG configuration settings and environment setup"""

    def test_rag_config_defaults(self):
        """Test that RAG configuration has expected default values"""
        assert hasattr(settings, 'rag_enabled')
        assert hasattr(settings, 'rag_embed_model')
        assert hasattr(settings, 'rag_vector_path')
        assert hasattr(settings, 'rag_top_k')
        assert hasattr(settings, 'rag_score_threshold')
        assert hasattr(settings, 'rag_refresh_token')

        # Test default values
        assert settings.rag_embed_model == "text-embedding-3-large"
        assert settings.rag_vector_path == "../rag_store"
        assert settings.rag_top_k == 4
        assert settings.rag_score_threshold == 0.65
        assert isinstance(settings.rag_enabled, bool)

    def test_rag_vector_path_type(self):
        """Test that vector path can be converted to Path object"""
        vector_path = Path(settings.rag_vector_path)
        assert isinstance(vector_path, Path)

    def test_rag_parameter_ranges(self):
        """Test that RAG parameters are within expected ranges"""
        assert settings.rag_top_k > 0
        assert settings.rag_top_k <= 20  # reasonable upper limit
        assert 0.0 <= settings.rag_score_threshold <= 1.0

    def test_openai_api_key_for_rag(self):
        """Test that OpenAI API key is available for RAG functionality"""
        # RAG requires OpenAI API for embeddings
        assert settings.openai_api_key is not None or settings.openai_base_url != "https://api.openai.com/v1", \
            "RAG requires OpenAI API key or alternative endpoint for embeddings"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])