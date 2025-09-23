"""Search and save results to text file"""
import asyncio
import sys

async def search_and_save(question):
    """Search and save results to text file"""

    try:
        from app.services.rag.vector_store import LocalVectorStore
        from app.services.openai_service import OpenAIService
        from app.core.config import settings

        # Initialize services
        vector_store = LocalVectorStore(settings.rag_vector_path)
        openai_service = OpenAIService()

        # Create embedding for the question
        question_embeddings = await openai_service.embed_texts([question])
        question_embedding = question_embeddings[0]

        # Search for similar chunks
        results = vector_store.similarity_search(question_embedding, top_k=3)

        # Write results to file
        output_file = "grammar_search_results.txt"

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(f"Question: {question}\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Found {len(results)} results from {vector_store.count} total chunks\n\n")

            for i, result in enumerate(results, 1):
                if isinstance(result, tuple) and len(result) == 2:
                    metadata, similarity = result  # metadata first, then similarity
                else:
                    similarity = "unknown"
                    metadata = result if isinstance(result, dict) else {}

                f.write(f"Result {i} (Similarity: {similarity})\n")
                f.write(f"Source: {metadata.get('source', 'Unknown')}\n")
                f.write(f"Page: {metadata.get('page', 'Unknown')}\n")
                f.write(f"Category: {metadata.get('category', 'Unknown')}\n")
                f.write(f"Text length: {len(metadata.get('text', ''))}\n")

                # Write text content
                text = metadata.get('text', '')
                if text:
                    f.write("Text content:\n")
                    f.write(text + "\n")
                f.write("-" * 50 + "\n\n")

        print(f"Results saved to: {output_file}")
        print(f"Found {len(results)} results from {vector_store.count} total chunks")

        return True

    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    question = "German word order rules"
    if len(sys.argv) > 1:
        question = " ".join(sys.argv[1:])

    asyncio.run(search_and_save(question))