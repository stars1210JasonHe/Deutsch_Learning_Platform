#!/usr/bin/env python3
"""
Test ALL possible endpoints that could be used for 'weis' search
"""
import sys
import os
import asyncio
sys.path.append('.')

async def test_all_weis_endpoints():
    """Test every possible way a user could search for 'weis'"""
    print("Testing ALL possible weis search endpoints")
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
        vocab_service = VocabularyService()
        enhanced_service = EnhancedSearchService()
        
        print("ENDPOINT 1: /words/search-words (VocabularyService.search_words)")
        print("-" * 60)
        result1 = await vocab_service.search_words(db, 'weis', test_user, limit=3)
        if result1.get('results'):
            first_word = result1['results'][0].get('lemma', 'unknown')
            print(f"First result: {first_word}")
            if first_word.lower() == 'weis':
                print("ISSUE: Returns 'weis' - THIS IS THE PROBLEM")
            elif first_word.lower() == 'ausweis':
                print("CORRECT: Returns 'Ausweis'")
            else:
                print(f"UNEXPECTED: Returns '{first_word}'")
        else:
            print("No results")
        print()
        
        print("ENDPOINT 2: /words/translate-search (EnhancedSearchService)")  
        print("-" * 60)
        result2 = await enhanced_service.comprehensive_german_search(db, 'weis', test_user)
        if result2.get('found'):
            returned_word = result2.get('lemma', result2.get('word', 'unknown'))
            print(f"Returned word: {returned_word}")
            if returned_word.lower() == 'weis':
                print("ISSUE: Returns 'weis' - THIS IS THE PROBLEM")
            elif returned_word.lower() == 'ausweis':
                print("CORRECT: Returns 'Ausweis'")
            else:
                print(f"UNEXPECTED: Returns '{returned_word}'")
        else:
            print("Not found or returned suggestions")
        print()
        
        print("ENDPOINT 3: /words/weis (VocabularyService.get_or_create_word)")
        print("-" * 60)
        result3 = await vocab_service.get_or_create_word(db, 'weis', test_user)
        if result3.get('found'):
            returned_word = result3.get('lemma', result3.get('original', 'unknown'))
            print(f"Returned word: {returned_word}")
            if returned_word.lower() == 'weis':
                print("ISSUE: Returns 'weis' - THIS IS THE PROBLEM")  
            elif returned_word.lower() == 'ausweis':
                print("CORRECT: Returns 'Ausweis'")
            else:
                print(f"UNEXPECTED: Returns '{returned_word}'")
        else:
            print("Not found - this would trigger OpenAI to create 'weis'")
            print("THIS MIGHT BE THE SOURCE OF THE PROBLEM!")
        print()
        
        print("DIAGNOSIS:")
        print("-" * 20)
        print("If endpoint 3 (/words/weis) is not finding 'weis' in database,")
        print("it will call OpenAI to create a new 'weis' entry!")
        print("This could be why you're seeing 'weis' returned.")
        print()
        print("Check which endpoint your frontend is actually calling.")
        
        db.close()
        
    except Exception as e:
        print(f"Test error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_all_weis_endpoints())