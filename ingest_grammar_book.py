"""Ingest the grammar book as a dedicated tool book"""
import asyncio
from pathlib import Path

async def ingest_grammar_book():
    """Ingest grammar book into RAG system as a separate category"""

    print("Ingesting Grammar Book into RAG System")
    print("=" * 50)

    try:
        from app.services.rag.ingest import extract_pdf_chunks
        from app.services.rag.vector_store import LocalVectorStore
        from app.services.openai_service import OpenAIService
        from app.core.config import settings

        target_file = Path("resources/edition 2 -2-969.pdf")
        openai_service = OpenAIService()

        print(f"Target: {target_file.name}")
        print(f"Size: {target_file.stat().st_size / (1024*1024):.1f} MB")

        # Extract text using regular PDF extraction (faster)
        print("\n1. Extracting text from PDF...")
        chunks = extract_pdf_chunks(target_file, "grammar_book")

        print(f"Extracted {len(chunks)} chunks")

        # Update metadata to mark as grammar book
        for chunk in chunks:
            chunk.metadata.update({
                'source': 'Grammar Book - Edition 2',
                'source_type': 'grammar_textbook',
                'category': 'grammar_reference'
            })

        # Create embeddings
        print("2. Creating embeddings...")
        texts = [chunk.text for chunk in chunks]
        embeddings = await openai_service.embed_texts(texts)

        print(f"Created {len(embeddings)} embeddings")

        # Prepare metadata for storage
        metadatas = []
        for chunk in chunks:
            metadatas.append({
                'chunk_id': chunk.chunk_id,
                'text': chunk.text,
                **chunk.metadata
            })

        # Store in vector store
        print("3. Storing in vector store...")
        vector_store = LocalVectorStore(settings.rag_vector_path)
        vector_store.add_embeddings(embeddings, metadatas)

        # Update manifest
        import json
        import hashlib
        from datetime import datetime

        # Compute checksum
        hasher = hashlib.sha256()
        with open(target_file, 'rb') as f:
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
        manifest[str(target_file)] = {
            "checksum": checksum,
            "chunk_count": len(chunks),
            "updated_at": datetime.now().isoformat() + "Z",
            "category": "grammar_reference"
        }

        with open(manifest_path, 'w') as f:
            json.dump(manifest, f, indent=2)

        print(f"\nSUCCESS!")
        print(f"Grammar book ingested: {len(chunks)} chunks")
        print(f"Total storage updated")

        # Show storage stats
        storage_path = Path(settings.rag_vector_path)
        if storage_path.exists():
            files = list(storage_path.iterdir())
            total_size = sum(f.stat().st_size for f in files) / (1024 * 1024)
            print(f"Total storage size: {total_size:.1f} MB")

        print(f"\nYou can now ask grammar questions like:")
        print(f"  'German past tense formation'")
        print(f"  'How to use German subjunctive'")
        print(f"  'German word order rules'")

        return True

    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(ingest_grammar_book())

    if success:
        print(f"\nGrammar book is ready for queries!")
    else:
        print(f"\nIngestion failed - check errors above")