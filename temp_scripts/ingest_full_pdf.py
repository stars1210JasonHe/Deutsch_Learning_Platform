"""Ingest entire PDF with cost estimation and confirmation"""
import asyncio
import fitz  # PyMuPDF
from pathlib import Path

async def analyze_pdf_and_ingest():
    """Analyze PDF size and ingest with user confirmation"""

    try:
        target_file = Path("resources/Linie 1 Intensivtrainer A2.pdf")
        if not target_file.exists():
            print(f"ERROR: {target_file} not found")
            return

        # Analyze PDF
        pdf_doc = fitz.open(str(target_file))
        total_pages = len(pdf_doc)
        file_size_mb = target_file.stat().st_size / (1024 * 1024)
        pdf_doc.close()

        print("PDF Analysis:")
        print("=" * 40)
        print(f"File: {target_file.name}")
        print(f"Size: {file_size_mb:.1f} MB")
        print(f"Total pages: {total_pages}")
        print()

        # Cost estimation
        print("Cost Estimation:")
        print("-" * 20)
        print(f"OpenAI Vision calls needed: {total_pages}")
        print(f"Estimated cost: ${total_pages * 0.01:.2f} - ${total_pages * 0.05:.2f}")
        print("(Approximate - depends on image size and tokens)")
        print()

        # Ask for confirmation
        response = input(f"Process ALL {total_pages} pages? (y/N): ").strip().lower()

        if response != 'y':
            print("Operation cancelled.")

            # Ask for partial processing
            pages_input = input(f"Process first N pages instead? (Enter number, or 'n' to cancel): ").strip()
            if pages_input == 'n':
                return

            try:
                max_pages = int(pages_input)
                if max_pages <= 0:
                    print("Invalid number")
                    return
            except ValueError:
                print("Invalid input")
                return
        else:
            max_pages = None  # Process all pages

        print(f"\nStarting ingestion of {'all' if max_pages is None else max_pages} pages...")
        print("This may take a while. Press Ctrl+C to stop.")
        print("-" * 50)

        # Start ingestion
        from app.services.rag.ingest import ingest_sources_with_vision
        from app.core.config import settings

        settings.rag_enabled = True

        summary = await ingest_sources_with_vision(
            sources=[target_file],
            use_vision_for_pdfs=True,
            max_pdf_pages=max_pages
        )

        print("\n" + "=" * 50)
        print("INGESTION COMPLETED!")
        print("=" * 50)
        print(f"Files processed: {summary.get('indexed_files', 0)}")
        print(f"Vision PDFs: {summary.get('vision_processed_pdfs', 0)}")
        print(f"Chunks created: {summary.get('chunks_indexed', 0)}")
        print(f"Total chunks: {summary.get('total_chunks', 0)}")

        if summary.get('chunks_indexed', 0) > 0:
            print(f"\n✅ SUCCESS: Your entire Linie 1 A2 PDF is now stored!")
            print("You can now query it without re-processing:")
            print("python rag_cli.py query 'What can I learn in chapter 9?'")
        else:
            print("\n❌ No chunks were created - check for errors above")

    except KeyboardInterrupt:
        print("\n\nIngestion interrupted by user")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()

def check_current_status():
    """Check if PDF is already ingested"""
    try:
        from app.services.rag.retriever import RagRetriever
        from app.core.config import settings

        settings.rag_enabled = True
        retriever = RagRetriever()
        status = retriever.status()

        print("Current RAG Status:")
        print("=" * 30)
        print(f"Documents: {status['document_count']}")
        print(f"Chunks: {status['chunk_count']}")

        if status['document_count'] > 0:
            print("\nAlready ingested:")
            manifest = status['manifest']
            for doc_name, info in manifest.items():
                chunk_count = info.get('chunk_count', 0)
                print(f"  - {doc_name}: {chunk_count} chunks")

            # Check if Linie 1 is already there
            linie_docs = [doc for doc in manifest.keys() if 'Linie' in doc or 'linie' in doc.lower()]
            if linie_docs:
                print(f"\n✅ Linie 1 PDF appears to be already ingested!")
                print("You can query it directly without re-processing.")
                return True

        return False

    except Exception as e:
        print(f"Status check error: {e}")
        return False

if __name__ == "__main__":
    print("Linie 1 A2 PDF - Full Ingestion")
    print("=" * 40)

    # Check if already ingested
    already_ingested = check_current_status()

    if not already_ingested:
        print("\nPreparing to ingest Linie 1 A2 PDF...")
        asyncio.run(analyze_pdf_and_ingest())
    else:
        reingest = input("\nRe-ingest anyway? (y/N): ").strip().lower()
        if reingest == 'y':
            asyncio.run(analyze_pdf_and_ingest())