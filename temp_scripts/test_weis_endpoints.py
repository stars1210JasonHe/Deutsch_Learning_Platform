#!/usr/bin/env python3
"""
Test both API endpoints with 'weis' to see which one you're using
"""
import sys
import os
import asyncio
import time
sys.path.append('.')

async def test_weis_endpoints():
    """Test both API endpoints for 'weis' search"""
    print("Testing both API endpoints for 'weis' search")
    print("=" * 50)
    
    try:
        from app.core.deps import get_db
        from app.services.vocabulary_service import VocabularyService
        from app.services.enhanced_search_service import EnhancedSearchService
        
        # Get database session
        db = next(get_db())
        
        # Create test user
        class TestUser:
            def __init__(self):
                self.id = 1
                self.username = 'test_user'
                self.email = 'test@test.com'
        
        test_user = TestUser()
        
        # Create service instances
        vocab_service = VocabularyService()
        enhanced_service = EnhancedSearchService()
        
        print("TEST 1: Enhanced Search Service (Translate Mode Endpoint)")
        print("-" * 60)
        print("This is used by: /words/translate-search")
        
        start_time = time.time()
        result1 = await enhanced_service.comprehensive_german_search(db, 'weis', test_user)
        end_time = time.time()
        
        print(f"Input: 'weis'")
        print(f"Time: {(end_time - start_time)*1000:.0f}ms")
        print(f"Found: {result1.get('found', False)}")
        print(f"Source: {result1.get('source', 'unknown')}")
        
        if result1.get('found'):
            returned_word = result1.get('lemma', result1.get('word', 'unknown'))
            print(f"Returned word: '{returned_word}'")
            print(f"POS: {result1.get('pos', 'unknown')}")
            
            if returned_word.lower() == 'ausweis':
                print("[CORRECT] Returns 'Ausweis'")
            elif returned_word.lower() == 'weis':  
                print("[ISSUE] Returns 'weis' instead of 'Ausweis'")
            else:
                print(f"[UNEXPECTED] Returns '{returned_word}'")
        else:
            print("No direct match found")
            if result1.get('suggestions'):
                print(f"Suggestions: {result1.get('suggestions', [])}")
        
        print()
        
        print("TEST 2: Vocabulary Service Search (Non-translate Mode)")
        print("-" * 60)
        print("This is used by: /words/search-words")
        
        start_time = time.time()
        result2 = await vocab_service.search_words(db, 'weis', test_user)
        end_time = time.time()
        
        print(f"Input: 'weis'")
        print(f"Time: {(end_time - start_time)*1000:.0f}ms")
        print(f"Results count: {len(result2) if isinstance(result2, list) else 1}")
        
        if isinstance(result2, list) and result2:
            first_result = result2[0]
            returned_word = first_result.get('lemma', first_result.get('word', 'unknown'))
            print(f"First result: '{returned_word}'")
            print(f"POS: {first_result.get('pos', 'unknown')}")
            
            if returned_word.lower() == 'ausweis':
                print("[CORRECT] Returns 'Ausweis'")
            elif returned_word.lower() == 'weis':
                print("[ISSUE] Returns 'weis' instead of 'Ausweis'")
            else:
                print(f"[UNEXPECTED] Returns '{returned_word}'")
        elif result2:
            # Single result
            returned_word = result2.get('lemma', result2.get('word', 'unknown'))
            print(f"Returned word: '{returned_word}'")
            if returned_word.lower() == 'ausweis':
                print("✅ CORRECT: Returns 'Ausweis'")
            elif returned_word.lower() == 'weis':
                print("❌ ISSUE: Returns 'weis' instead of 'Ausweis'")
        else:
            print("No results found")
            
        print()
        
        print("TEST 3: Vocabulary Service Get-or-Create (Individual Word)")
        print("-" * 60)
        print("This is used by: /words/{lemma}")
        
        start_time = time.time()
        result3 = await vocab_service.get_or_create_word(db, 'weis', test_user)
        end_time = time.time()
        
        print(f"Input: 'weis'")
        print(f"Time: {(end_time - start_time)*1000:.0f}ms")
        print(f"Found: {result3.get('found', False)}")
        print(f"Source: {result3.get('source', 'unknown')}")
        
        if result3.get('found'):
            returned_word = result3.get('lemma', result3.get('word', 'unknown'))
            print(f"Returned word: '{returned_word}'")
            print(f"POS: {result3.get('pos', 'unknown')}")
            
            if returned_word.lower() == 'ausweis':
                print("[CORRECT] Returns 'Ausweis'")
            elif returned_word.lower() == 'weis':
                print("[ISSUE] Returns 'weis' instead of 'Ausweis'")
            else:
                print(f"[UNEXPECTED] Returns '{returned_word}'")
        else:
            print("No direct match, may create new word via OpenAI")
            if result3.get('suggestions'):
                print(f"Suggestions: {result3.get('suggestions', [])}")
        
        print()
        print("CONCLUSION:")
        print("-" * 30)
        print("Based on the test results above, you can see which endpoint")
        print("is returning 'weis' instead of 'Ausweis'.")
        print("The Enhanced Search Service (translate mode) should be working correctly.")
        
        db.close()
        
    except Exception as e:
        print(f"Test error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_weis_endpoints())