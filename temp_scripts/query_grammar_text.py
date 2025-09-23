"""Query grammar book and output result as plain text"""
import asyncio
import sys

async def query_grammar_text(question):
    """Query grammar book and output as plain text"""

    try:
        from app.services.rag.chains import RagChain
        from app.core.config import settings

        # Enable RAG
        settings.rag_enabled = True

        print(f"Question: {question}")
        print("=" * 50)

        # Create RAG chain and get response
        rag_chain = RagChain()
        result = await rag_chain.run(question)

        # Extract answer and sources
        answer = result.get('answer', 'No answer found')
        sources = result.get('sources', [])

        print("ANSWER:")
        print(answer)
        print()

        if sources:
            print(f"SOURCES ({len(sources)} found):")
            for i, source in enumerate(sources, 1):
                source_name = source.get('source', 'Unknown')
                page = source.get('page', 'Unknown')
                score = source.get('score', 0.0)
                print(f"  {i}. {source_name} (page {page}) - Score: {score:.3f}")
        else:
            print("No sources found")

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

    asyncio.run(query_grammar_text(question))