"""Force vision-based ingestion for Linie 1 PDF"""
import asyncio
from pathlib import Path

async def force_vision_ingestion():
    """Force vision extraction for all pages"""

    print("Force Vision Ingestion - All 112 Pages")
    print("=" * 50)

    try:
        from app.services.rag.ingest import ingest_sources_with_vision
        from app.core.config import settings

        target_file = Path("resources/Linie 1 Intensivtrainer A2.pdf")
        settings.rag_enabled = True

        print(f"Target: {target_file}")
        print(f"Storage: {settings.rag_vector_path}")
        print("This will process all 112 pages with vision...")
        print("Expected time: 15-30 minutes")

        # Clear existing storage first
        storage_path = Path(settings.rag_vector_path)
        if storage_path.exists():
            import shutil
            shutil.rmtree(storage_path)
            print(f"Cleared existing storage at {storage_path}")

        # Force vision-based ingestion by modifying the extraction
        summary = await force_vision_ingest_custom(target_file)

        print(f"\nINGESTION COMPLETED!")
        print(f"Files processed: {summary.get('indexed_files', 0)}")
        print(f"Vision PDFs: {summary.get('vision_processed_pdfs', 0)}")
        print(f"Chunks created: {summary.get('chunks_indexed', 0)}")
        print(f"Total chunks: {summary.get('total_chunks', 0)}")

        # Check final storage
        if storage_path.exists():
            files = list(storage_path.iterdir())
            total_size = sum(f.stat().st_size for f in files) / (1024 * 1024)
            print(f"Storage size: {total_size:.1f} MB")

        return True

    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

async def force_vision_ingest_custom(pdf_path: Path):
    """Custom ingestion that forces vision extraction"""

    try:
        import fitz
        from app.services.openai_service import OpenAIService
        from app.services.rag.ingest import DocumentChunk, split_text_to_chunks
        from app.services.rag.vector_store import LocalVectorStore

        openai_service = OpenAIService()
        from app.core.config import settings
        vector_store = LocalVectorStore(settings.rag_vector_path)

        chunks = []
        source_id = "linie1_vision"

        # Open PDF
        pdf_doc = fitz.open(str(pdf_path))
        total_pages = len(pdf_doc)

        print(f"Processing {total_pages} pages with vision...")

        for page_num in range(total_pages):
            print(f"Page {page_num + 1}/{total_pages}...", end="", flush=True)

            page = pdf_doc[page_num]

            # Convert to high-quality image
            mat = fitz.Matrix(2.0, 2.0)  # 2x scaling
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("png")

            try:
                # Extract with vision
                extracted_text = await openai_service.analyze_pdf_page_image(img_data, page_num + 1)

                if extracted_text.strip():
                    # Split into chunks
                    page_chunks = split_text_to_chunks(extracted_text)
                    for chunk_index, chunk_text in enumerate(page_chunks):
                        chunk_id = f"{source_id}::page-{page_num + 1}-chunk-{chunk_index}"
                        chunks.append(DocumentChunk(
                            chunk_id=chunk_id,
                            text=chunk_text,
                            metadata={
                                'source': str(pdf_path),
                                'source_type': 'pdf-vision',
                                'page': page_num + 1,
                                'page_part': chunk_index,
                                'extraction_method': 'openai-vision'
                            }
                        ))

                    print(f" {len(extracted_text)} chars", flush=True)
                else:
                    print(" (no text)", flush=True)

            except Exception as e:
                print(f" ERROR: {e}", flush=True)

        pdf_doc.close()

        # Store all chunks
        if chunks:
            print(f"\nStoring {len(chunks)} chunks...")
            await vector_store.store_chunks(chunks, str(pdf_path))
            print("Storage complete!")

        return {
            'indexed_files': 1,
            'vision_processed_pdfs': 1,
            'chunks_indexed': len(chunks),
            'total_chunks': len(chunks)
        }

    except Exception as e:
        raise RuntimeError(f"Custom vision ingestion failed: {e}")

if __name__ == "__main__":
    asyncio.run(force_vision_ingestion())