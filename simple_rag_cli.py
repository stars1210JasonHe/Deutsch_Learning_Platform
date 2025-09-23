#!/usr/bin/env python3
"""
Simple RAG CLI - Document Q&A without embedding storage
Usage:
  python simple_rag_cli.py query "your question" --file "path/to/document.pdf" [--pages N]
"""
import argparse
import asyncio
import sys
from pathlib import Path

async def extract_and_query(file_path: str, question: str, max_pages: int = 5):
    """Extract text from document and answer question"""
    try:
        from app.services.rag.ingest import extract_pdf_chunks_with_vision
        from app.services.openai_service import OpenAIService

        file_path = Path(file_path)
        if not file_path.exists():
            print(f"ERROR: File not found: {file_path}")
            return False

        print(f"Processing: {file_path.name}")
        print(f"Question: {question}")
        print(f"Extracting text from first {max_pages} pages...")
        print("-" * 50)

        openai_service = OpenAIService()

        # Extract text using vision
        chunks = await extract_pdf_chunks_with_vision(
            file_path,
            "doc",
            openai_service,
            max_pages=max_pages
        )

        if not chunks:
            print("No text extracted from document")
            return False

        print(f"Extracted {len(chunks)} chunks ({sum(len(c.text) for c in chunks)} characters)")

        # Combine extracted text
        extracted_text = "\n\n".join(chunk.text for chunk in chunks)

        # Answer question
        prompt = f"""Based on the following content extracted from the document "{file_path.name}", please answer this question:

Question: {question}

Document content:
{extracted_text}

Please provide a helpful answer based only on the content shown above. If the content doesn't contain enough information to answer the question, please say so and suggest what might help."""

        response = await openai_service.chat_completion(
            messages=[
                {"role": "system", "content": "You are a helpful assistant. Answer questions based only on the provided document content."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
            temperature=0.3
        )

        answer = response.get('content', '') or response.get('choices', [{}])[0].get('message', {}).get('content', '')

        print("\nAnswer:")
        print("-" * 30)
        print(answer)
        print(f"\n[Based on first {max_pages} pages of {file_path.name}]")

        return True

    except Exception as e:
        print(f"Error: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description='Simple RAG CLI - Document Q&A')
    parser.add_argument('query', help='Your question')
    parser.add_argument('--file', required=True, help='Path to document file')
    parser.add_argument('--pages', type=int, default=5, help='Max pages to process (default: 5)')

    args = parser.parse_args()

    success = asyncio.run(extract_and_query(args.file, args.query, args.pages))
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()