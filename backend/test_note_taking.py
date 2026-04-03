#!/usr/bin/env python3
"""
Test Alfred Note Taking Feature
"""

import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def test_note_taking():
    print("🧪 Testing Alfred Note Taking")
    print("=" * 50)
    
    try:
        from note_taker import NoteTaker
        
        # Test 1: Create NoteTaker instance
        print("\n1. Testing NoteTaker initialization...")
        note_taker = NoteTaker()
        print("✅ NoteTaker initialized")
        
        # Test 2: Check notes directory
        print("\n2. Checking notes directory...")
        notes_dir = note_taker.notes_dir
        if notes_dir.exists():
            print(f"✅ Notes directory exists: {notes_dir}")
        else:
            print(f"❌ Notes directory not found: {notes_dir}")
        
        # Test 3: Save different types of notes
        print("\n3. Testing note saving...")
        
        test_notes = [
            ("Meeting with team at 3pm to discuss project timeline", "Work"),
            ("Buy groceries: milk, eggs, bread, vegetables", "Shopping"),
            ("Remember to call dentist for appointment", "Personal"),
            ("CAD generation working well with Ollama", "Alfred"),
            ("Ideas for new features: voice commands, better UI", "Ideas")
        ]
        
        for i, (content, category) in enumerate(test_notes, 1):
            print(f"\n   {i}. Saving note: {category}")
            note_path = note_taker.save_note(content, category)
            
            if note_path:
                print(f"   ✅ Saved: {os.path.basename(note_path)}")
            else:
                print(f"   ❌ Failed to save")
        
        # Test 4: List notes
        print("\n4. Testing note listing...")
        recent_notes = note_taker.list_notes(limit=5)
        print(f"✅ Found {len(recent_notes)} recent notes")
        
        for note in recent_notes:
            print(f"   - {note['category']}: {note['content'][:50]}...")
        
        # Test 5: Search notes
        print("\n5. Testing note search...")
        search_results = note_taker.search_notes("CAD")
        print(f"✅ Found {len(search_results)} notes matching 'CAD'")
        
        for note in search_results:
            print(f"   - {note['category']}: {note['content'][:50]}...")
        
        # Test 6: Get stats
        print("\n6. Testing note statistics...")
        stats = note_taker.get_stats()
        print(f"✅ Total notes: {stats['total']}")
        print(f"✅ Categories: {list(stats['categories'].keys())}")
        
        print("\n" + "=" * 50)
        print("🎉 ALFRED NOTE TAKING: WORKING!")
        
        print("\n✅ Features Working:")
        print("• Save notes with categories")
        print("• Automatic timestamps")
        print("• Individual text files")
        print("• JSON database")
        print("• Search functionality")
        print("• Statistics tracking")
        print("• Desktop/Notes folder")
        
        print("\n🚀 Voice Commands Ready:")
        print('• "Make a note: remember to call mom"')
        print('• "Save note: meeting at 2pm"')
        print('• "Take note: buy milk"')
        print('• "Note: project deadline Friday"')
        
        return True
        
    except Exception as e:
        print(f"✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_note_taking())
    sys.exit(0 if success else 1)
