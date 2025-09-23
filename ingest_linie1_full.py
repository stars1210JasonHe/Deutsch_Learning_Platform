"""Direct ingestion of full Linie 1 PDF"""
import asyncio
from pathlib import Path

async def ingest_full_linie1():
    """Ingest the complete Linie 1 PDF"""

    print("Ingesting COMPLETE Linie 1 Intensivtrainer A2.pdf")
    print("=" * 50)
    print("Processing ALL 112 pages with OpenAI Vision")
    print("This will take 15-30 minutes and cost ~$1-5")
    print("Press Ctrl+C to stop anytime")
    print("-" * 50)

    try:
        from app.services.rag.ingest import ingest_sources_with_vision
        from app.core.config import settings

        target_file = Path("resources/Linie 1 Intensivtrainer A2.pdf")
        settings.rag_enabled = True

        print("Starting ingestion...")

        # Ingest ALL pages (no max_pdf_pages limit)
        summary = await ingest_sources_with_vision(
            sources=[target_file],
            use_vision_for_pdfs=True,
            max_pdf_pages=None  # Process ALL pages
        )

        print("\n" + "=" * 50)
        print("FULL INGESTION COMPLETED!")
        print("=" * 50)
        print(f"Files processed: {summary.get('indexed_files', 0)}")
        print(f"Vision PDFs: {summary.get('vision_processed_pdfs', 0)}")
        print(f"Chunks created: {summary.get('chunks_indexed', 0)}")
        print(f"Total chunks: {summary.get('total_chunks', 0)}")

        print(f"\n✅ Your ENTIRE Linie 1 A2 PDF is now stored!")
        print("You can now ask questions about ANY chapter:")
        print("  python rag_cli.py query 'What can I learn in chapter 9?'")
        print("  python rag_cli.py query 'What grammar topics are in chapter 5?'")

    except KeyboardInterrupt:
        print("\n\nIngestion stopped by user")
    except Exception as e:
        print(f"\nIngestion failed: {e}")
        # Show the embedding API error we've been seeing
        if "'str' object has no attribute 'data'" in str(e):
            print("\nThis is the OpenAI embedding API parsing error.")
            print("The vision extraction works, but embedding storage fails.")
            print("Use the simple_rag_cli.py for now with --pages parameter.")

if __name__ == "__main__":
    asyncio.run(ingest_full_linie1())