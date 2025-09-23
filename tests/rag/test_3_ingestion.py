"""Test 3: Document Ingestion Pipeline"""
import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.rag.ingest import (
    collect_source_files,
    split_text_to_chunks,
    extract_markdown_chunks,
    extract_text_chunks,
    compute_checksum,
    DocumentChunk,
    SUPPORTED_EXTENSIONS
)


@pytest.fixture
def temp_workspace():
    """Create a temporary workspace with test documents"""
    temp_dir = Path(tempfile.mkdtemp())

    # Create test files
    (temp_dir / "test.md").write_text("""# German Grammar
This is a test markdown file.

## Verbs
German verbs change based on the subject.

### Present Tense
- ich bin (I am)
- du bist (you are)
""", encoding='utf-8')

    (temp_dir / "test.txt").write_text("This is a simple text file for testing.", encoding='utf-8')

    # Create a subdirectory with more files
    subdir = temp_dir / "subdir"
    subdir.mkdir()
    (subdir / "nested.md").write_text("# Nested Document\nThis is nested content.", encoding='utf-8')

    # Create non-supported file (should be ignored)
    (temp_dir / "ignore.xyz").write_text("This should be ignored", encoding='utf-8')

    yield temp_dir
    shutil.rmtree(temp_dir)


class TestDocumentIngestion:
    """Test document ingestion functionality"""

    def test_supported_extensions(self):
        """Test that supported extensions are properly defined"""
        expected_extensions = {'.pdf', '.md', '.markdown', '.txt', '.docx', '.xlsx', '.csv'}
        assert SUPPORTED_EXTENSIONS == expected_extensions

    def test_collect_source_files(self, temp_workspace):
        """Test file collection from directories"""
        files = collect_source_files([temp_workspace])

        # Should find 3 supported files (test.md, test.txt, nested.md)
        assert len(files) == 3

        # Verify file types
        extensions = {f.suffix for f in files}
        assert extensions.issubset(SUPPORTED_EXTENSIONS)

        # Verify no unsupported files
        filenames = {f.name for f in files}
        assert "ignore.xyz" not in filenames

    def test_collect_specific_file(self, temp_workspace):
        """Test collecting a specific file"""
        test_file = temp_workspace / "test.md"
        files = collect_source_files([test_file])

        assert len(files) == 1
        assert files[0].name == "test.md"

    def test_collect_empty_directory(self):
        """Test collecting from non-existent or empty directory"""
        non_existent = Path("/non/existent/path")
        files = collect_source_files([non_existent])
        assert files == []

    def test_split_text_to_chunks(self):
        """Test text chunking functionality"""
        # Create text with more than default chunk size
        words = ["word"] * 1000  # 1000 words
        text = " ".join(words)

        chunks = split_text_to_chunks(text, chunk_size=100, overlap=20)

        # Should create multiple chunks
        assert len(chunks) > 1

        # Each chunk should be reasonable size (allowing for overlap)
        for chunk in chunks:
            word_count = len(chunk.split())
            assert word_count <= 120  # chunk_size + some tolerance for overlap

    def test_split_short_text(self):
        """Test chunking of short text"""
        short_text = "This is a short text."
        chunks = split_text_to_chunks(short_text)

        assert len(chunks) == 1
        assert chunks[0] == short_text

    def test_split_empty_text(self):
        """Test chunking of empty text"""
        chunks = split_text_to_chunks("")
        assert chunks == []

    def test_extract_markdown_chunks(self, temp_workspace):
        """Test markdown extraction and chunking"""
        markdown_file = temp_workspace / "test.md"
        chunks = extract_markdown_chunks(markdown_file, "test_source")

        # Should extract multiple chunks (one per section)
        assert len(chunks) > 0

        # Verify chunk structure
        for chunk in chunks:
            assert isinstance(chunk, DocumentChunk)
            assert chunk.chunk_id.startswith("test_source::md::")
            assert "source_type" in chunk.metadata
            assert chunk.metadata["source_type"] == "markdown"
            assert isinstance(chunk.text, str)
            assert len(chunk.text.strip()) > 0

    def test_extract_text_chunks(self, temp_workspace):
        """Test plain text extraction"""
        text_file = temp_workspace / "test.txt"
        chunks = extract_text_chunks(text_file, "test_source")

        assert len(chunks) > 0

        # Verify chunk structure
        for chunk in chunks:
            assert isinstance(chunk, DocumentChunk)
            assert chunk.chunk_id.startswith("test_source::text::")
            assert chunk.metadata["source_type"] == "text"

    def test_compute_checksum(self, temp_workspace):
        """Test file checksum computation"""
        test_file = temp_workspace / "test.txt"

        # Compute checksum twice - should be identical
        checksum1 = compute_checksum(test_file)
        checksum2 = compute_checksum(test_file)

        assert checksum1 == checksum2
        assert isinstance(checksum1, str)
        assert len(checksum1) == 64  # SHA256 hex length

    def test_checksum_different_files(self, temp_workspace):
        """Test that different files have different checksums"""
        file1 = temp_workspace / "test.txt"
        file2 = temp_workspace / "test.md"

        checksum1 = compute_checksum(file1)
        checksum2 = compute_checksum(file2)

        assert checksum1 != checksum2

    @pytest.mark.asyncio
    async def test_ingest_sources_mock(self, temp_workspace):
        """Test the main ingest_sources function with mocked dependencies"""
        from app.services.rag.ingest import ingest_sources

        # Mock the OpenAI service
        mock_openai = AsyncMock()
        mock_openai.embed_texts.return_value = [
            [0.1, 0.2, 0.3, 0.4],  # Mock embedding for first chunk
            [0.5, 0.6, 0.7, 0.8]   # Mock embedding for second chunk
        ]

        # Mock the vector store
        mock_store = MagicMock()
        mock_store.load_manifest.return_value = {}
        mock_store.dump.return_value = ([], [])  # Empty existing data
        mock_store.count = 0

        test_files = [temp_workspace / "test.txt"]

        with patch('app.services.rag.ingest.LocalVectorStore', return_value=mock_store), \
             patch('app.services.rag.ingest.OpenAIService', return_value=mock_openai), \
             patch('app.core.config.settings') as mock_settings:

            # Configure mock settings
            mock_settings.rag_enabled = True
            mock_settings.rag_embed_model = "text-embedding-3-large"
            mock_settings.rag_vector_path = str(temp_workspace / "vectors")

            # Run ingestion
            summary = await ingest_sources(test_files, workspace_root=temp_workspace)

            # Verify summary structure
            assert "indexed_files" in summary
            assert "chunks_indexed" in summary
            assert "total_files" in summary
            assert "total_chunks" in summary

            # Verify OpenAI was called for embeddings
            mock_openai.embed_texts.assert_called()

            # Verify vector store operations
            mock_store.overwrite.assert_called_once()
            mock_store.save_manifest.assert_called_once()

    def test_document_chunk_structure(self):
        """Test DocumentChunk dataclass structure"""
        chunk = DocumentChunk(
            chunk_id="test::chunk::1",
            text="This is test content",
            metadata={"source_type": "test", "index": 1}
        )

        assert chunk.chunk_id == "test::chunk::1"
        assert chunk.text == "This is test content"
        assert chunk.metadata["source_type"] == "test"
        assert chunk.metadata["index"] == 1


class TestIngestionErrors:
    """Test error handling in ingestion pipeline"""

    def test_extract_from_nonexistent_file(self):
        """Test extraction from non-existent file raises appropriate error"""
        non_existent = Path("/non/existent/file.md")

        with pytest.raises(FileNotFoundError):
            extract_markdown_chunks(non_existent, "test")

    @pytest.mark.asyncio
    async def test_ingest_with_rag_disabled(self, temp_workspace):
        """Test ingestion behavior when RAG is disabled"""
        from app.services.rag.ingest import ingest_sources

        test_files = [temp_workspace / "test.txt"]

        with patch('app.core.config.settings') as mock_settings:
            mock_settings.rag_enabled = False
            mock_settings.rag_vector_path = str(temp_workspace / "vectors")

            # Should still work but log a warning
            summary = await ingest_sources(test_files)
            assert isinstance(summary, dict)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
