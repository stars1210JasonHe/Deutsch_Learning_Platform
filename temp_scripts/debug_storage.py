"""Debug what's actually stored in the RAG system"""
import asyncio
import json
import numpy as np
from pathlib import Path

async def debug_storage():
    """Check what's in the RAG storage"""

    storage_path = Path("data/rag_store")

    # Read manifest
    manifest_file = storage_path / "manifest.json"
    if manifest_file.exists():
        with open(manifest_file, 'r') as f:
            manifest = json.load(f)
        print("Manifest:")
        print(json.dumps(manifest, indent=2))

    # Read metadata
    metadata_file = storage_path / "metadata.json"
    if metadata_file.exists():
        with open(metadata_file, 'r') as f:
            metadata = json.load(f)
        print(f"\nMetadata ({len(metadata)} chunks):")
        for i, chunk_meta in enumerate(metadata):
            print(f"Chunk {i}:")
            print(f"  Source: {chunk_meta.get('source', 'Unknown')}")
            print(f"  Page: {chunk_meta.get('page', 'Unknown')}")
            print(f"  Text length: {len(chunk_meta.get('text', ''))}")
            print(f"  Text preview: {chunk_meta.get('text', '')[:200]}...")
            print()

    # Check embeddings
    embeddings_file = storage_path / "embeddings.npy"
    if embeddings_file.exists():
        embeddings = np.load(embeddings_file)
        print(f"Embeddings shape: {embeddings.shape}")

    return len(metadata) if metadata_file.exists() else 0

if __name__ == "__main__":
    asyncio.run(debug_storage())