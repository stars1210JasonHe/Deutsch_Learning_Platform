"""Direct search in vector store for German word order rules"""
import asyncio
import sys

async def direct_search(question):
    """Search directly in vector store and show results"""

    try:
        from app.services.rag.vector_store import LocalVectorStore
        from app.services.openai_service import OpenAIService
        from app.core.config import settings

        print(f"Question: {question}")
        print("=" * 50)

        # Initialize services
        vector_store = LocalVectorStore(settings.rag_vector_path)
        openai_service = OpenAIService()

        print(f"Vector store has {vector_store.count} chunks")

        # Create embedding for the question
        print("Creating question embedding...")
        question_embeddings = await openai_service.embed_texts([question])
        question_embedding = question_embeddings[0]

        # Search for similar chunks
        print("Searching for similar content...")
        results = vector_store.similarity_search(question_embedding, top_k=3)

        print(f"\nFound {len(results)} results:")
        print("=" * 50)

        for i, result in enumerate(results, 1):
            if isinstance(result, tuple) and len(result) == 2:
                similarity, metadata = result
            else:
                similarity = "unknown"
                metadata = result

            print(f"\nResult {i} (Similarity: {similarity}):")
            print(f"Source: {metadata.get('source', 'Unknown')}")
            print(f"Page: {metadata.get('page', 'Unknown')}")
            print(f"Category: {metadata.get('category', 'Unknown')}")
            print(f"Text length: {len(metadata.get('text', ''))}")

            # Show text content (first 500 chars)
            text = metadata.get('text', '')
            if text:
                print("Text preview:")
                # Replace problematic Unicode characters
                clean_text = text.encode('ascii', 'replace').decode('ascii')
                print(clean_text[:500] + "..." if len(clean_text) > 500 else clean_text)
            print("-" * 30)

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

    asyncio.run(direct_search(question))