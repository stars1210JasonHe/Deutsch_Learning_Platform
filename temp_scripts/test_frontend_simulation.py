#!/usr/bin/env python3
"""
Simulate exactly what the frontend would get from backend endpoints
"""
import asyncio
import sys
import json
sys.path.append('.')

async def simulate_frontend_requests():
    """Simulate what frontend gets when searching 'weis'"""
    print("Simulating Frontend Backend Requests for 'weis'")
    print("=" * 50)
    
    try:
        from app.core.deps import get_db
        from app.services.vocabulary_service import VocabularyService
        from app.services.enhanced_search_service import EnhancedSearchService
        
        # Get database session
        db = next(get_db())
        
        # Create test user (simulating authenticated user)
        class TestUser:
            def __init__(self):
                self.id = 1
                self.username = 'frontend_user'
                self.email = 'frontend@test.com'
        
        test_user = TestUser()
        vocab_service = VocabularyService()
        enhanced_service = EnhancedSearchService()
        
        print("SIMULATION 1: GET /words/?q=weis (Search words endpoint)")
        print("-" * 60)
        
        result1 = await vocab_service.search_words(db, 'weis', test_user, limit=10)
        print(f"Response structure: {type(result1)}")
        print(f"Found results: {len(result1.get('results', []))}")
        print(f"Total: {result1.get('total', 0)}")
        print(f"Source: {result1.get('source', 'unknown')}")
        
        if result1.get('results'):
            print("First 3 results:")
            for i, res in enumerate(result1['results'][:3], 1):
                lemma = res.get('lemma', 'missing_lemma')
                pos = res.get('pos', 'unknown')
                search_rank = res.get('search_rank', 'no_rank')
                print(f"  {i}. {lemma} ({pos}) - rank: {search_rank}")
                
                if lemma.lower() == 'weis':
                    print("     *** PROBLEM: 'weis' found in results! ***")
                elif lemma.lower() == 'ausweis':
                    print("     *** GOOD: 'Ausweis' found in results ***")
        print()
        
        print("SIMULATION 2: GET /words/weis (Individual word lookup)")
        print("-" * 60)
        
        result2 = await vocab_service.get_or_create_word(db, 'weis', test_user)
        print(f"Found: {result2.get('found', False)}")
        print(f"Source: {result2.get('source', 'unknown')}")
        
        if result2.get('found'):
            lemma = result2.get('lemma', result2.get('original', 'missing'))
            pos = result2.get('pos', 'unknown')
            print(f"Returned: {lemma} ({pos})")
            
            if lemma.lower() == 'weis':
                print("*** PROBLEM: Individual lookup returns 'weis' as valid word! ***")
            else:
                print(f"*** UNEXPECTED: Returns '{lemma}' instead of rejecting ***")
        else:
            print("GOOD: Individual lookup correctly rejects 'weis'")
            suggestions = result2.get('suggestions', [])
            print(f"Suggestions provided: {len(suggestions)}")
        print()
        
        print("SIMULATION 3: POST /words/translate-search")
        print("-" * 60)
        
        # This simulates the translate search request
        result3 = await enhanced_service.comprehensive_german_search(db, 'weis', test_user)
        print(f"Found: {result3.get('found', False)}")
        print(f"Source: {result3.get('source', 'unknown')}")
        
        if result3.get('found'):
            lemma = result3.get('lemma', result3.get('word', 'missing'))
            pos = result3.get('pos', 'unknown')
            print(f"Returned: {lemma} ({pos})")
            
            if lemma.lower() == 'weis':
                print("*** PROBLEM: Translate search returns 'weis'! ***")
            elif lemma.lower() == 'ausweis':
                print("*** GOOD: Translate search returns 'Ausweis' ***")
        else:
            print("No direct match found")
            if result3.get('suggestions'):
                print(f"Suggestions: {len(result3.get('suggestions', []))}")
        print()
        
        print("DIAGNOSIS:")
        print("-" * 20)
        print("Check above for any '*** PROBLEM ***' messages.")
        print("Those indicate which endpoint is still returning 'weis' incorrectly.")
        print("If no problems found, the issue might be:")
        print("1. Frontend caching")  
        print("2. Different API endpoints not tested")
        print("3. Database has old 'weis' entries (but we checked - none found)")
        
        db.close()
        
    except Exception as e:
        print(f"Simulation error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(simulate_frontend_requests())