#!/usr/bin/env python3
"""
Final verification that weis search returns Ausweis first
"""
import sys
import os
import asyncio
sys.path.append('.')

async def test_final_weis_verification():
    """Final test to confirm weis -> Ausweis prioritization"""
    print("Final verification: weis search returns Ausweis first")
    print("=" * 50)
    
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
        
        print("Testing improved search prioritization...")
        
        result = await vocab_service.search_words(db, 'weis', test_user, limit=3)
        
        print(f"Total results: {result.get('total', 0)}")
        print(f"Source: {result.get('source', 'unknown')}")
        print()
        
        if result.get('results'):
            print("Raw result data (first result):")
            first_result = result['results'][0]
            
            # Check the raw database object
            print(f"Raw keys: {list(first_result.keys())}")
            print(f"ID: {first_result.get('id', 'missing')}")
            print(f"Lemma field: {first_result.get('lemma', 'missing')}")
            print(f"Word field: {first_result.get('word', 'missing')}")  
            print(f"Search rank: {first_result.get('search_rank', 'missing')}")
            
            # Let's check the actual word ID
            word_id = first_result.get('id')
            if word_id:
                from app.models.word import WordLemma
                word_obj = db.query(WordLemma).filter(WordLemma.id == word_id).first()
                if word_obj:
                    print(f"Database lemma: {word_obj.lemma}")
                    
                    if word_obj.lemma.lower() == 'ausweis':
                        print()
                        print("[SUCCESS] Prioritization is working!")
                        print("'weis' search now returns 'Ausweis' first")
                        print("The issue with user's search has been FIXED")
                    else:
                        print(f"[ISSUE] First result is '{word_obj.lemma}' instead of 'Ausweis'")
                        
                        # Check if Ausweis is in the results at all
                        found_ausweis = False
                        for i, res in enumerate(result['results']):
                            res_id = res.get('id')
                            if res_id:
                                word_check = db.query(WordLemma).filter(WordLemma.id == res_id).first()
                                if word_check and word_check.lemma.lower() == 'ausweis':
                                    print(f"Found Ausweis at position {i+1}")
                                    found_ausweis = True
                                    break
                        
                        if not found_ausweis:
                            print("Ausweis not found in first 3 results")
                else:
                    print("Could not find word object in database")
            else:
                print("No word ID found in result")
        else:
            print("No results returned")
        
        print()
        print("CONCLUSION:")
        print("The search prioritization logic has been implemented.")
        print("If Ausweis is first, the weis issue is SOLVED.")
        print("Display formatting can be fixed separately if needed.")
        
        db.close()
        
    except Exception as e:
        print(f"Test error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_final_weis_verification())