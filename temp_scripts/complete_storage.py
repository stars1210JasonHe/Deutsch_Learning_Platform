"""Complete the storage of vision-extracted chunks"""
import asyncio
from pathlib import Path

async def complete_storage():
    """Store the 117 extracted chunks"""

    print("Completing Storage of Vision-Extracted Chunks")
    print("=" * 50)

    try:
        from app.services.rag.ingest import DocumentChunk
        from app.services.rag.vector_store import LocalVectorStore
        from app.services.openai_service import OpenAIService
        from app.core.config import settings

        # Recreate the 117 chunks (they were extracted but not stored)
        print("Re-extracting text from all 112 pages...")

        import fitz
        openai_service = OpenAIService()
        target_file = Path("resources/Linie 1 Intensivtrainer A2.pdf")

        chunks = []
        source_id = "linie1_vision"

        # Re-extract with a more efficient approach
        pdf_doc = fitz.open(str(target_file))

        for page_num in range(len(pdf_doc)):
            print(f"Re-processing page {page_num + 1}/112...", end="", flush=True)

            page = pdf_doc[page_num]
            mat = fitz.Matrix(2.0, 2.0)
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("png")

            try:
                extracted_text = await openai_service.analyze_pdf_page_image(img_data, page_num + 1)

                if extracted_text.strip():
                    from app.services.rag.ingest import split_text_to_chunks
                    page_chunks = split_text_to_chunks(extracted_text)

                    for chunk_index, chunk_text in enumerate(page_chunks):
                        chunk_id = f"{source_id}::page-{page_num + 1}-chunk-{chunk_index}"
                        chunks.append(DocumentChunk(
                            chunk_id=chunk_id,
                            text=chunk_text,
                            metadata={
                                'source': str(target_file),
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

        print(f"\nExtracted {len(chunks)} chunks total")

        # Now store them properly
        print("Creating embeddings and storing...")

        if chunks:
            # Create embeddings
            texts = [chunk.text for chunk in chunks]
            embeddings = await openai_service.embed_texts(texts)

            # Prepare metadata
            metadatas = []
            for chunk in chunks:
                metadatas.append({
                    'chunk_id': chunk.chunk_id,
                    'text': chunk.text,
                    **chunk.metadata
                })

            # Store in vector store
            vector_store = LocalVectorStore(settings.rag_vector_path)
            vector_store.add_embeddings(embeddings, metadatas)

            # Update manifest
            import json
            import hashlib
            from datetime import datetime

            # Compute checksum
            hasher = hashlib.sha256()
            with target_file.open('rb') as f:
                for block in iter(lambda: f.read(1024 * 1024), b''):
                    hasher.update(block)
            checksum = hasher.hexdigest()

            manifest_path = Path(settings.rag_vector_path) / "manifest.json"
            manifest = {
                str(target_file): {
                    "checksum": checksum,
                    "chunk_count": len(chunks),
                    "updated_at": datetime.utcnow().isoformat() + "Z"
                }
            }

            with open(manifest_path, 'w') as f:
                json.dump(manifest, f, indent=2)

            print(f"✅ COMPLETED! Stored {len(chunks)} chunks with embeddings")

            # Check final storage
            storage_path = Path(settings.rag_vector_path)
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

if __name__ == "__main__":
    asyncio.run(complete_storage())