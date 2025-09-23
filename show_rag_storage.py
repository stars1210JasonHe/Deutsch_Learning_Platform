"""Show exactly where RAG data is stored"""
from pathlib import Path
import os

def show_rag_storage():
    """Explain RAG storage locations"""

    print("RAG Data Storage Locations")
    print("=" * 50)

    # 1. Configuration
    from app.core.config import settings
    configured_path = settings.rag_vector_path
    print(f"1. CONFIGURED PATH: {configured_path}")

    # 2. Absolute path
    abs_path = Path(configured_path).resolve()
    print(f"2. ABSOLUTE PATH: {abs_path}")

    # 3. Directory structure
    print(f"\n3. DIRECTORY STRUCTURE:")
    print(f"   Your project: E:\\LanguageLearning\\")
    print(f"   RAG storage:  E:\\rag_store\\")
    print(f"   (Outside your project folder)")

    # 4. What gets stored
    print(f"\n4. WHAT GETS STORED IN {abs_path}:")
    print(f"   📁 rag_store/")
    print(f"   ├── embeddings.npy      (Vector embeddings)")
    print(f"   ├── metadata.json       (Chunk metadata)")
    print(f"   └── manifest.json       (File tracking)")

    # 5. Current status
    print(f"\n5. CURRENT STATUS:")
    if abs_path.exists():
        files = list(abs_path.iterdir())
        print(f"   Directory exists: ✅")
        print(f"   Files inside: {len(files)}")

        if files:
            for file in files:
                size = file.stat().st_size
                print(f"     - {file.name} ({size:,} bytes)")
        else:
            print(f"     (Empty - no documents ingested yet)")
    else:
        print(f"   Directory exists: ❌ (will be created when first document is ingested)")

    # 6. How it works
    print(f"\n6. HOW IT WORKS:")
    print(f"   When you ingest 'Linie 1 A2.pdf':")
    print(f"   1. PDF pages → OpenAI Vision → Text chunks")
    print(f"   2. Text chunks → OpenAI Embeddings → Vector numbers")
    print(f"   3. Vectors saved to: {abs_path}/embeddings.npy")
    print(f"   4. Text + metadata saved to: {abs_path}/metadata.json")
    print(f"   5. File tracking saved to: {abs_path}/manifest.json")

    # 7. Benefits
    print(f"\n7. BENEFITS OF STORAGE:")
    print(f"   ✅ One-time processing (expensive vision API calls)")
    print(f"   ✅ Fast queries afterward (no re-processing)")
    print(f"   ✅ Persistent across restarts")
    print(f"   ✅ Incremental updates (only process changed files)")

    # 8. Commands
    print(f"\n8. USEFUL COMMANDS:")
    print(f"   Check status:     python rag_cli.py status")
    print(f"   View directory:   ls -la {abs_path}")
    print(f"   Clear storage:    rm -rf {abs_path}")

if __name__ == "__main__":
    show_rag_storage()