"""Test if we can extract text directly from the grammar book PDF"""
import asyncio
from pathlib import Path

async def test_pdf_text_extraction():
    """Test regular PDF text extraction vs vision extraction"""

    print("Testing PDF Text Extraction")
    print("=" * 40)

    try:
        from app.services.rag.ingest import extract_pdf_chunks

        target_file = Path("resources/edition 2 -2-969.pdf")

        print(f"Testing: {target_file.name}")
        print(f"Size: {target_file.stat().st_size / (1024*1024):.1f} MB")

        # Test regular text extraction first
        print("\n1. Testing regular PDF text extraction...")
        regular_chunks = extract_pdf_chunks(target_file, "grammar_book_test")

        print(f"Regular extraction: {len(regular_chunks)} chunks")

        if regular_chunks:
            total_text = ''.join(chunk.text for chunk in regular_chunks)
            print(f"Total text length: {len(total_text)} characters")

            # Show sample from first few chunks
            for i, chunk in enumerate(regular_chunks[:3]):
                print(f"\nChunk {i+1} preview:")
                print(f"  Text length: {len(chunk.text)}")
                print(f"  Preview: {chunk.text[:200]}...")

        # Check if we got meaningful text
        if regular_chunks:
            total_text = ''.join(chunk.text for chunk in regular_chunks)
            if len(total_text.strip()) > 1000:  # If we got substantial text
                print(f"\n✅ SUCCESS: Regular PDF extraction works!")
                print(f"   Can extract text directly - no vision needed")
                return True, "regular"

        print(f"\n⚠️  Regular extraction insufficient - will need vision")
        return False, "vision_needed"

    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False, "error"

if __name__ == "__main__":
    success, method = asyncio.run(test_pdf_text_extraction())

    if success:
        print(f"\n🎉 Ready to ingest grammar book using {method} extraction!")
    else:
        print(f"\n📝 Will need to use vision extraction method")