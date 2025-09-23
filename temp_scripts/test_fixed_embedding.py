"""Test the fixed embedding API with a small sample"""
import asyncio
from pathlib import Path

async def test_embedding_fix():
    """Test if the embedding API fix works"""

    print("Testing Fixed Embedding API")
    print("=" * 40)

    try:
        from app.services.openai_service import OpenAIService
        from app.core.config import settings

        # Enable RAG and show new storage location
        settings.rag_enabled = True
        vector_path = Path(settings.rag_vector_path)
        print(f"Storage location: {vector_path.resolve()}")

        # Test embedding API
        print("\n1. Testing embedding API...")
        openai_service = OpenAIService()

        test_texts = [
            "This is a test sentence in German: Das ist ein Test.",
            "Another test: Ich lerne Deutsch."
        ]

        embeddings = await openai_service.embed_texts(test_texts)
        print(f"OK Embeddings created: {len(embeddings)} vectors")
        print(f"   Vector dimensions: {len(embeddings[0]) if embeddings else 0}")

        # Test small PDF ingestion
        print("\n2. Testing small PDF ingestion...")
        from app.services.rag.ingest import ingest_sources_with_vision

        target_file = Path("resources/Linie 1 Intensivtrainer A2.pdf")

        # Test with just 2 pages first
        summary = await ingest_sources_with_vision(
            sources=[target_file],
            use_vision_for_pdfs=True,
            max_pdf_pages=2  # Start small
        )

        print(f"OK Small ingestion successful!")
        print(f"   Files processed: {summary.get('indexed_files', 0)}")
        print(f"   Chunks created: {summary.get('chunks_indexed', 0)}")

        # Check storage
        if vector_path.exists():
            files = list(vector_path.iterdir())
            print(f"   Storage files: {len(files)}")
            for f in files:
                size_mb = f.stat().st_size / (1024 * 1024)
                print(f"     - {f.name}: {size_mb:.2f} MB")

        print(f"\nOK Fix successful! Ready for full ingestion.")
        return True

    except Exception as e:
        print(f"ERROR Fix failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def ingest_full_linie1():
    """Ingest all 112 pages with fixed API"""

    print("\n" + "=" * 50)
    print("INGESTING ALL 112 PAGES")
    print("=" * 50)
    print("This will take 15-30 minutes and process all pages...")

    try:
        from app.services.rag.ingest import ingest_sources_with_vision
        from app.core.config import settings

        target_file = Path("resources/Linie 1 Intensivtrainer A2.pdf")
        settings.rag_enabled = True

        print("Starting full ingestion...")

        summary = await ingest_sources_with_vision(
            sources=[target_file],
            use_vision_for_pdfs=True,
            max_pdf_pages=None  # All pages
        )

        print(f"\nFULL INGESTION COMPLETED!")
        print(f"Files processed: {summary.get('indexed_files', 0)}")
        print(f"Vision PDFs: {summary.get('vision_processed_pdfs', 0)}")
        print(f"Chunks created: {summary.get('chunks_indexed', 0)}")
        print(f"Total chunks: {summary.get('total_chunks', 0)}")

        # Show storage info
        vector_path = Path(settings.rag_vector_path)
        if vector_path.exists():
            files = list(vector_path.iterdir())
            total_size = sum(f.stat().st_size for f in files) / (1024 * 1024)
            print(f"Storage size: {total_size:.1f} MB")

        print(f"\nOK Your complete Linie 1 A2 PDF is now stored!")
        print("You can now ask any questions:")
        print("  python rag_cli.py query 'What can I learn in chapter 9?'")

        return True

    except Exception as e:
        print(f"ERROR Full ingestion failed: {e}")
        return False

if __name__ == "__main__":
    print("Fixed Embedding API Test & Full Ingestion")
    print("=" * 60)

    # Test the fix first
    success = asyncio.run(test_embedding_fix())

    if success:
        print("\n" + "="*60)
        print("Fix works! Proceeding with FULL 112-page ingestion...")
        asyncio.run(ingest_full_linie1())
    else:
        print("Fix failed. Check the errors above.")