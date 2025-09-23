"""Test vision extraction directly"""
import asyncio
from pathlib import Path

async def test_vision_extraction():
    """Test vision extraction on one page"""

    print("Testing Vision Extraction")
    print("=" * 40)

    try:
        from app.services.rag.ingest import extract_pdf_chunks_with_vision
        from app.services.openai_service import OpenAIService

        target_file = Path("resources/Linie 1 Intensivtrainer A2.pdf")
        openai_service = OpenAIService()

        print(f"Processing: {target_file}")
        print("Forcing vision extraction for page 1...")

        # First, let's test just one page with vision
        chunks = await extract_pdf_chunks_with_vision(
            target_file,
            "test_vision",
            openai_service,
            max_pages=1
        )

        print(f"Extracted {len(chunks)} chunks")
        for i, chunk in enumerate(chunks):
            print(f"\nChunk {i}:")
            print(f"  ID: {chunk.chunk_id}")
            print(f"  Text length: {len(chunk.text)}")
            print(f"  Metadata: {chunk.metadata}")
            print(f"  Text preview: {chunk.text[:300]}...")

        return len(chunks) > 0

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_direct_vision():
    """Test vision API directly on one page"""

    print("\nTesting Direct Vision API")
    print("=" * 40)

    try:
        import fitz  # PyMuPDF
        from app.services.openai_service import OpenAIService

        target_file = Path("resources/Linie 1 Intensivtrainer A2.pdf")
        openai_service = OpenAIService()

        # Open PDF and get first page as image
        pdf_doc = fitz.open(str(target_file))
        page = pdf_doc[0]  # First page

        # Convert to image
        mat = fitz.Matrix(2.0, 2.0)  # 2x scaling
        pix = page.get_pixmap(matrix=mat)
        img_data = pix.tobytes("png")

        print(f"Image size: {len(img_data)} bytes")

        # Test vision extraction
        result = await openai_service.analyze_pdf_page_image(img_data, 1)

        print(f"Vision result length: {len(result)}")
        print(f"Vision result preview: {result[:500]}...")

        pdf_doc.close()
        return len(result) > 0

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("Vision Extraction Test")
    print("=" * 50)

    # Test 1: Direct vision API
    success1 = asyncio.run(test_direct_vision())

    # Test 2: Full extraction with vision
    success2 = asyncio.run(test_vision_extraction())

    if success1 and success2:
        print("\nOK Vision extraction working!")
    else:
        print("\nERROR Vision extraction failed!")