#!/usr/bin/env python3
"""
Test the improved 'weis' search with smart prioritization
"""
import sys
import os
import asyncio
import time
sys.path.append('.')

async def test_improved_weis_search():
    """Test the improved search functionality"""
    print("Testing improved 'weis' search with smart prioritization")
    print("=" * 60)
    
    try:
        from app.core.deps import get_db
        from app.services.vocabulary_service import VocabularyService
        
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
        
        print("TEST: Improved Vocabulary Service Search")
        print("-" * 40)
        
        start_time = time.time()
        result = await vocab_service.search_words(db, 'weis', test_user, limit=5)
        end_time = time.time()
        
        print(f"Input: 'weis'")
        print(f"Time: {(end_time - start_time)*1000:.0f}ms")
        print(f"Total results: {result.get('total', 0)}")
        print(f"Source: {result.get('source', 'unknown')}")
        print()
        
        if result.get('results'):
            print("Search Results (prioritized):")
            print("-" * 30)
            for i, word_result in enumerate(result['results'], 1):
                lemma = word_result.get('lemma', 'unknown')
                pos = word_result.get('pos', 'unknown')
                rank = word_result.get('search_rank', 'unknown')
                
                print(f"{i}. '{lemma}' ({pos}) - Rank: {rank}")
                
                # Check if Ausweis is first
                if i == 1:
                    if lemma.lower() == 'ausweis':
                        print("   [SUCCESS] Ausweis is ranked first!")
                    else:
                        print(f"   [ISSUE] '{lemma}' is first instead of 'Ausweis'")
            
            print()
            
            # Additional test cases
            test_cases = [
                ('bahn', 'Should prioritize compound words ending with "bahn"'),
                ('haus', 'Should prioritize compound words ending with "haus"'),
                ('auto', 'Should prioritize words starting with "auto"')
            ]
            
            for test_query, description in test_cases:
                print(f"TEST: '{test_query}' - {description}")
                print("-" * 50)
                
                start_time = time.time()
                test_result = await vocab_service.search_words(db, test_query, test_user, limit=3)
                end_time = time.time()
                
                print(f"Time: {(end_time - start_time)*1000:.0f}ms, Results: {test_result.get('total', 0)}")
                
                if test_result.get('results'):
                    for i, word_result in enumerate(test_result['results'], 1):
                        lemma = word_result.get('lemma', 'unknown')
                        rank = word_result.get('search_rank', 'unknown')
                        print(f"  {i}. '{lemma}' - {rank}")
                
                print()
        else:
            print("No results found")
        
        print("CONCLUSION:")
        print("-" * 20)
        print("The improved search should now prioritize:")
        print("1. Exact matches")
        print("2. Compound words ending with search term (weis -> Ausweis)")  
        print("3. Words starting with search term")
        print("4. Words containing search term")
        
        db.close()
        
    except Exception as e:
        print(f"Test error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_improved_weis_search())