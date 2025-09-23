"""Simple approach: Extract text first, then store separately"""
import asyncio
import json
from pathlib import Path

async def extract_text_only():
    """Step 1: Extract text from PDF using OpenAI Vision and save as JSON"""

    print("Step 1: Extracting Text from Linie 1 PDF")
    print("=" * 50)

    try:
        import fitz
        from app.services.openai_service import OpenAIService

        target_file = Path("resources/Linie 1 Intensivtrainer A2.pdf")
        openai_service = OpenAIService()

        # Extract text from all pages
        extracted_pages = {}

        pdf_doc = fitz.open(str(target_file))
        total_pages = len(pdf_doc)

        print(f"Extracting text from {total_pages} pages...")

        for page_num in range(total_pages):
            print(f"Page {page_num + 1}/{total_pages}...", end="", flush=True)

            page = pdf_doc[page_num]
            mat = fitz.Matrix(2.0, 2.0)  # 2x scaling
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("png")

            try:
                # Extract text using vision
                text = await openai_service.analyze_pdf_page_image(img_data, page_num + 1)

                if text.strip():
                    extracted_pages[page_num + 1] = {
                        'text': text.strip(),
                        'char_count': len(text.strip())
                    }
                    print(f" {len(text)} chars")
                else:
                    print(" (no text)")

            except Exception as e:
                print(f" ERROR: {e}")

        pdf_doc.close()

        # Save extracted text as JSON
        output_file = Path("data/linie1_extracted_text.json")
        output_file.parent.mkdir(exist_ok=True)

        extracted_data = {
            'source_file': str(target_file),
            'total_pages': total_pages,
            'pages_with_text': len(extracted_pages),
            'pages': extracted_pages
        }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(extracted_data, f, indent=2, ensure_ascii=False)

        print(f"\nStep 1 COMPLETED!")
        print(f"Extracted text from {len(extracted_pages)} pages")
        print(f"Saved to: {output_file}")

        return True

    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

async def store_text_in_rag():
    """Step 2: Take extracted text and store in vector store"""

    print("\nStep 2: Storing Text in Vector Store")
    print("=" * 50)

    try:
        from app.services.rag.vector_store import LocalVectorStore
        from app.services.openai_service import OpenAIService
        from app.core.config import settings

        # Load extracted text
        text_file = Path("data/linie1_extracted_text.json")
        if not text_file.exists():
            print("ERROR: No extracted text found. Run step 1 first.")
            return False

        with open(text_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        print(f"Loaded text from {data['pages_with_text']} pages")

        # Create chunks from text
        from app.services.rag.ingest import split_text_to_chunks

        all_chunks = []
        chunk_metadata = []

        for page_num, page_data in data['pages'].items():
            text = page_data['text']

            # Split page into chunks
            page_chunks = split_text_to_chunks(text)

            for chunk_idx, chunk_text in enumerate(page_chunks):
                all_chunks.append(chunk_text)
                chunk_metadata.append({
                    'chunk_id': f"linie1::page-{page_num}-chunk-{chunk_idx}",
                    'text': chunk_text,
                    'source': 'Linie 1 Intensivtrainer A2',
                    'source_type': 'pdf-vision',
                    'page': int(page_num),
                    'page_part': chunk_idx,
                    'extraction_method': 'openai-vision'
                })

        print(f"Created {len(all_chunks)} chunks")

        # Create embeddings
        print("Creating embeddings...")
        openai_service = OpenAIService()
        embeddings = await openai_service.embed_texts(all_chunks)

        print(f"Created {len(embeddings)} embeddings")

        # Store in vector store
        print("Storing in vector store...")
        vector_store = LocalVectorStore(settings.rag_vector_path)
        vector_store.add_embeddings(embeddings, chunk_metadata)

        # Update manifest
        import hashlib
        from datetime import datetime

        source_file = Path(data['source_file'])
        hasher = hashlib.sha256()
        with open(source_file, 'rb') as f:
            for block in iter(lambda: f.read(1024 * 1024), b''):
                hasher.update(block)
        checksum = hasher.hexdigest()

        manifest_path = Path(settings.rag_vector_path) / "manifest.json"

        # Load existing manifest
        manifest = {}
        if manifest_path.exists():
            with open(manifest_path, 'r') as f:
                manifest = json.load(f)

        # Add our entry
        manifest[str(source_file)] = {
            "checksum": checksum,
            "chunk_count": len(all_chunks),
            "updated_at": datetime.utcnow().isoformat() + "Z"
        }

        with open(manifest_path, 'w') as f:
            json.dump(manifest, f, indent=2)

        print(f"\nStep 2 COMPLETED!")
        print(f"Stored {len(all_chunks)} chunks with embeddings")
        print(f"Vector store updated")

        return True

    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Run both steps"""

    print("Simple Text Extraction + RAG Storage")
    print("=" * 60)

    # Step 1: Extract text
    step1_success = await extract_text_only()

    if step1_success:
        # Step 2: Store in RAG
        step2_success = await store_text_in_rag()

        if step2_success:
            print("\n" + "=" * 60)
            print("SUCCESS! Linie 1 textbook is now in RAG system")
            print("You can now ask: 'What can I learn in chapter 9?'")
        else:
            print("\nStep 2 failed")
    else:
        print("\nStep 1 failed")

if __name__ == "__main__":
    asyncio.run(main())