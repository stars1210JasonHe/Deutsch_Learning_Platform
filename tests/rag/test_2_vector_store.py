"""Test 2: Vector Store Functionality"""
import pytest
import numpy as np
import tempfile
import shutil
from pathlib import Path
from app.services.rag.vector_store import LocalVectorStore


class TestLocalVectorStore:
    """Test the LocalVectorStore implementation"""

    @pytest.fixture
    def temp_store_path(self):
        """Create a temporary directory for vector store testing"""
        temp_dir = Path(tempfile.mkdtemp())
        yield temp_dir
        shutil.rmtree(temp_dir)

    @pytest.fixture
    def sample_embeddings(self):
        """Generate sample embeddings for testing"""
        return [
            [0.1, 0.2, 0.3, 0.4],
            [0.5, 0.6, 0.7, 0.8],
            [0.2, 0.1, 0.4, 0.3]
        ]

    @pytest.fixture
    def sample_metadata(self):
        """Generate sample metadata for testing"""
        return [
            {"chunk_id": "doc1::chunk1", "source": "test1.md", "content": "German grammar basics"},
            {"chunk_id": "doc1::chunk2", "source": "test1.md", "content": "Verb conjugations"},
            {"chunk_id": "doc2::chunk1", "source": "test2.md", "content": "Noun declensions"}
        ]

    def test_vector_store_initialization(self, temp_store_path):
        """Test vector store can be initialized"""
        store = LocalVectorStore(temp_store_path)
        assert store.base_path == temp_store_path
        assert store.count == 0
        assert store._embeddings is None
        assert store._metadata == []

    def test_add_embeddings(self, temp_store_path, sample_embeddings, sample_metadata):
        """Test adding embeddings to the store"""
        store = LocalVectorStore(temp_store_path)

        # Add embeddings
        store.add_embeddings(sample_embeddings, sample_metadata)

        # Verify count
        assert store.count == 3

        # Verify files are created
        assert store.embedding_path.exists()
        assert store.metadata_path.exists()

    def test_overwrite_embeddings(self, temp_store_path, sample_embeddings, sample_metadata):
        """Test overwriting embeddings in the store"""
        store = LocalVectorStore(temp_store_path)

        # Add initial embeddings
        store.add_embeddings(sample_embeddings[:2], sample_metadata[:2])
        assert store.count == 2

        # Overwrite with new data
        new_embeddings = [[0.9, 0.8, 0.7, 0.6]]
        new_metadata = [{"chunk_id": "new::chunk1", "source": "new.md", "content": "New content"}]

        store.overwrite(new_embeddings, new_metadata)
        assert store.count == 1

        # Verify the new data
        embeddings, metadata = store.dump()
        assert embeddings.shape == (1, 4)
        assert len(metadata) == 1
        assert metadata[0]["chunk_id"] == "new::chunk1"

    def test_similarity_search(self, temp_store_path, sample_embeddings, sample_metadata):
        """Test similarity search functionality"""
        store = LocalVectorStore(temp_store_path)
        store.add_embeddings(sample_embeddings, sample_metadata)

        # Search with a query similar to the first embedding
        query_embedding = [0.15, 0.25, 0.35, 0.45]  # Close to first embedding
        results = store.similarity_search(query_embedding, top_k=2, score_threshold=0.0)

        # Should return results
        assert len(results) <= 2
        assert len(results) > 0

        # Results should be tuples of (metadata, score)
        for metadata, score in results:
            assert isinstance(metadata, dict)
            assert isinstance(score, float)
            assert "chunk_id" in metadata

    def test_similarity_search_with_threshold(self, temp_store_path, sample_embeddings, sample_metadata):
        """Test similarity search with score threshold"""
        store = LocalVectorStore(temp_store_path)
        store.add_embeddings(sample_embeddings, sample_metadata)

        # Search with high threshold (should return fewer results)
        query_embedding = [0.1, 0.2, 0.3, 0.4]  # Exactly matches first embedding
        results_high_threshold = store.similarity_search(query_embedding, top_k=5, score_threshold=0.9)
        results_low_threshold = store.similarity_search(query_embedding, top_k=5, score_threshold=0.1)

        # High threshold should return fewer or equal results
        assert len(results_high_threshold) <= len(results_low_threshold)

    def test_empty_store_search(self, temp_store_path):
        """Test searching in an empty store"""
        store = LocalVectorStore(temp_store_path)
        query_embedding = [0.1, 0.2, 0.3, 0.4]
        results = store.similarity_search(query_embedding, top_k=5)
        assert results == []

    def test_persistence_and_reload(self, temp_store_path, sample_embeddings, sample_metadata):
        """Test that data persists and can be reloaded"""
        # Create store and add data
        store1 = LocalVectorStore(temp_store_path)
        store1.add_embeddings(sample_embeddings, sample_metadata)
        original_count = store1.count

        # Create new store instance pointing to same path
        store2 = LocalVectorStore(temp_store_path)

        # Verify data was loaded
        assert store2.count == original_count

        # Verify search works on reloaded data
        query_embedding = [0.1, 0.2, 0.3, 0.4]
        results = store2.similarity_search(query_embedding, top_k=2)
        assert len(results) > 0

    def test_manifest_operations(self, temp_store_path):
        """Test manifest save and load functionality"""
        store = LocalVectorStore(temp_store_path)

        # Test empty manifest
        manifest = store.load_manifest()
        assert manifest == {}

        # Save a manifest
        test_manifest = {
            "test.md": {
                "checksum": "abc123",
                "chunk_count": 2,
                "updated_at": "2024-01-01T00:00:00Z"
            }
        }
        store.save_manifest(test_manifest)

        # Load and verify
        loaded_manifest = store.load_manifest()
        assert loaded_manifest == test_manifest

    def test_dimension_consistency(self, temp_store_path):
        """Test that embeddings must have consistent dimensions"""
        store = LocalVectorStore(temp_store_path)

        # Add initial embeddings with 4 dimensions
        embeddings_4d = [[0.1, 0.2, 0.3, 0.4]]
        metadata_4d = [{"chunk_id": "test1", "content": "test"}]
        store.add_embeddings(embeddings_4d, metadata_4d)

        # Try to add embeddings with different dimensions (should fail)
        embeddings_3d = [[0.1, 0.2, 0.3]]
        metadata_3d = [{"chunk_id": "test2", "content": "test"}]

        with pytest.raises(ValueError, match="embedding dimension mismatch"):
            store.add_embeddings(embeddings_3d, metadata_3d)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])