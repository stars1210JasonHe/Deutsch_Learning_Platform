"""Query your full PDF using vision extraction"""
import asyncio
import sys
from pathlib import Path

async def query_full_pdf(question: str, start_page: int = 1, max_pages: int = 20):
    """Query PDF with vision extraction from specific page range"""

    print(f"Question: {question}")
    print(f"Searching pages {start_page} to {start_page + max_pages - 1}")
    print("=" * 50)

    try:
        from app.services.rag.ingest import extract_pdf_chunks_with_vision
        from app.services.openai_service import OpenAIService

        target_file = Path("resources/Linie 1 Intensivtrainer A2.pdf")
        openai_service = OpenAIService()

        # Extract from specified page range
        chunks = await extract_pdf_chunks_with_vision(
            target_file,
            "linie1",
            openai_service,
            max_pages=max_pages
        )

        if not chunks:
            print("No text extracted from PDF pages")
            return

        # Filter chunks to start from specified page if needed
        relevant_chunks = []
        for chunk in chunks:
            page_num = chunk.metadata.get('page', 1)
            if page_num >= start_page:
                relevant_chunks.append(chunk)

        if not relevant_chunks:
            print(f"No content found starting from page {start_page}")
            return

        print(f"Found {len(relevant_chunks)} chunks from {len(chunks)} total")

        # Combine text
        all_text = "\n\n".join(chunk.text for chunk in relevant_chunks)

        # Answer the question
        prompt = f"""Based on the content from pages {start_page}-{start_page + max_pages - 1} of "Linie 1 Intensivtrainer A2", answer this question:

Question: {question}

Content:
{all_text}

Please provide a helpful answer based on the content shown. If you find Chapter 9 content, focus on that specifically."""

        response = await openai_service.chat_completion(
            messages=[
                {"role": "system", "content": "You are a German language learning assistant. Answer based on the provided textbook content."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=600,
            temperature=0.3
        )

        answer = response.get('content', '') or response.get('choices', [{}])[0].get('message', {}).get('content', '')

        print("Answer:")
        print("-" * 30)
        print(answer)
        print(f"\n[Based on pages {start_page}-{start_page + max_pages - 1} of Linie 1 A2]")

    except Exception as e:
        print(f"Error: {e}")

async def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python query_full_pdf.py 'your question'")
        print("  python query_full_pdf.py 'your question' --pages 30")
        print("  python query_full_pdf.py 'your question' --start 50 --pages 20")
        print()
        print("Examples:")
        print("  python query_full_pdf.py 'What can I learn in chapter 9?'")
        print("  python query_full_pdf.py 'What grammar topics are covered?' --pages 50")
        return

    question = sys.argv[1]

    # Parse optional arguments
    max_pages = 20
    start_page = 1

    for i, arg in enumerate(sys.argv):
        if arg == '--pages' and i + 1 < len(sys.argv):
            max_pages = int(sys.argv[i + 1])
        elif arg == '--start' and i + 1 < len(sys.argv):
            start_page = int(sys.argv[i + 1])

    await query_full_pdf(question, start_page, max_pages)

if __name__ == "__main__":
    asyncio.run(main())