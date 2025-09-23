#!/usr/bin/env python3
"""
RAG CLI - Command line interface for document Q&A
Usage:
  python rag_cli.py ingest <file_path> [--pages N]
  python rag_cli.py query "your question here"
  python rag_cli.py status
"""
import argparse
import asyncio
import sys
from pathlib import Path

async def ingest_document(file_path: str, max_pages: int = None):
    """Ingest a document into the RAG system"""
    try:
        from app.services.rag.ingest import ingest_sources_with_vision
        from app.core.config import settings

        # Enable RAG
        settings.rag_enabled = True

        file_path = Path(file_path)
        if not file_path.exists():
            print(f"ERROR: File not found: {file_path}")
            return False

        print(f"Ingesting: {file_path.name}")
        if max_pages:
            print(f"Processing max {max_pages} pages")

        # Use vision-enhanced ingestion for PDFs
        summary = await ingest_sources_with_vision(
            sources=[file_path],
            use_vision_for_pdfs=True,
            max_pdf_pages=max_pages
        )

        print("Ingestion completed!")
        print(f"  Files indexed: {summary.get('indexed_files', 0)}")
        print(f"  Vision PDFs: {summary.get('vision_processed_pdfs', 0)}")
        print(f"  Chunks created: {summary.get('chunks_indexed', 0)}")
        print(f"  Total chunks: {summary.get('total_chunks', 0)}")

        return summary.get('chunks_indexed', 0) > 0

    except Exception as e:
        print(f"Ingestion error: {e}")
        return False

async def query_documents(question: str):
    """Query the ingested documents"""
    try:
        from app.services.rag.chains import RagChain
        from app.services.rag.retriever import RagRetriever
        from app.core.config import settings

        # Enable RAG
        settings.rag_enabled = True

        # Check if we have any documents
        retriever = RagRetriever()
        status = retriever.status()

        if status['chunk_count'] == 0:
            print("No documents in RAG system. Please ingest documents first.")
            print("Usage: python rag_cli.py ingest <file_path>")
            return False

        print(f"Question: {question}")
        print("-" * 50)

        # Query the RAG chain
        chain = RagChain()
        result = await chain.run(question=question, top_k=3, score_threshold=0.3)

        answer = result.get('answer', '')
        sources = result.get('sources', [])

        print(f"Answer: {answer}")

        if sources:
            print(f"\nSources ({len(sources)} found):")
            for i, source in enumerate(sources[:3], 1):
                page = source.get('metadata', {}).get('page', '?')
                score = source['score']
                source_name = source['source']
                print(f"  {i}. {source_name} (page {page}) - Score: {score:.3f}")
        else:
            print("\nNo sources found.")

        return True

    except Exception as e:
        print(f"Query error: {e}")
        return False

def show_status():
    """Show RAG system status"""
    try:
        from app.services.rag.retriever import RagRetriever
        from app.core.config import settings

        # Enable RAG
        settings.rag_enabled = True

        retriever = RagRetriever()
        status = retriever.status()

        print("RAG System Status")
        print("=" * 30)
        print(f"Vector store path: {status['vector_path']}")
        print(f"Documents: {status['document_count']}")
        print(f"Chunks: {status['chunk_count']}")
        print(f"RAG enabled: {settings.rag_enabled}")

        if status['document_count'] > 0:
            print("\nIngested documents:")
            manifest = status['manifest']
            for doc_name, info in manifest.items():
                chunk_count = info.get('chunk_count', 0)
                updated = info.get('updated_at', 'Unknown')
                print(f"  - {doc_name}: {chunk_count} chunks (updated: {updated[:10]})")
        else:
            print("\nNo documents ingested yet.")

        return True

    except Exception as e:
        print(f"Status error: {e}")
        return False

async def main():
    parser = argparse.ArgumentParser(description='RAG CLI - Document Q&A system')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Ingest command
    ingest_parser = subparsers.add_parser('ingest', help='Ingest a document')
    ingest_parser.add_argument('file_path', help='Path to document file')
    ingest_parser.add_argument('--pages', type=int, help='Max pages to process (for PDFs)')

    # Query command
    query_parser = subparsers.add_parser('query', help='Ask a question')
    query_parser.add_argument('question', help='Your question')

    # Status command
    status_parser = subparsers.add_parser('status', help='Show system status')

    args = parser.parse_args()

    if args.command == 'ingest':
        success = await ingest_document(args.file_path, args.pages)
        sys.exit(0 if success else 1)

    elif args.command == 'query':
        success = await query_documents(args.question)
        sys.exit(0 if success else 1)

    elif args.command == 'status':
        success = show_status()
        sys.exit(0 if success else 1)

    else:
        parser.print_help()
        print("\nExamples:")
        print("  python rag_cli.py ingest 'resources/Linie 1 Intensivtrainer A2.pdf' --pages 10")
        print("  python rag_cli.py query 'What can I learn in chapter 9?'")
        print("  python rag_cli.py status")

if __name__ == "__main__":
    asyncio.run(main())