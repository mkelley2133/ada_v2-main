#!/usr/bin/env python3
"""
Note Taking Agent for Alfred
Saves notes to Desktop/Notes folder
"""

import os
import json
from datetime import datetime
from pathlib import Path

class NoteTaker:
    def __init__(self):
        self.notes_dir = Path.home() / "Desktop" / "Notes"
        self.notes_dir.mkdir(exist_ok=True)
        self.notes_file = self.notes_dir / "notes.json"
        
    def save_note(self, content: str, category: str = "General") -> str:
        """Save a note with timestamp and category"""
        try:
            # Load existing notes
            notes = []
            if self.notes_file.exists():
                with open(self.notes_file, 'r', encoding='utf-8') as f:
                    notes = json.load(f)
            
            # Create new note
            note = {
                "id": len(notes) + 1,
                "timestamp": datetime.now().isoformat(),
                "content": content,
                "category": category
            }
            
            notes.append(note)
            
            # Save notes
            with open(self.notes_file, 'w', encoding='utf-8') as f:
                json.dump(notes, f, indent=2, ensure_ascii=False)
            
            # Also save as individual text file for easy access
            timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            individual_note_file = self.notes_dir / f"note_{timestamp_str}.txt"
            
            with open(individual_note_file, 'w', encoding='utf-8') as f:
                f.write(f"Category: {category}\n")
                f.write(f"Time: {note['timestamp']}\n")
                f.write(f"{'='*50}\n")
                f.write(f"{content}\n")
                f.write(f"{'='*50}\n")
            
            print(f"[NOTES] Note saved: {individual_note_file.name}")
            return str(individual_note_file)
            
        except Exception as e:
            print(f"[NOTES] Error saving note: {e}")
            return None
    
    def list_notes(self, limit: int = 10) -> list:
        """List recent notes"""
        try:
            if not self.notes_file.exists():
                return []
            
            with open(self.notes_file, 'r', encoding='utf-8') as f:
                notes = json.load(f)
            
            # Sort by timestamp (newest first) and limit
            notes.sort(key=lambda x: x['timestamp'], reverse=True)
            return notes[:limit]
            
        except Exception as e:
            print(f"[NOTES] Error listing notes: {e}")
            return []
    
    def search_notes(self, query: str) -> list:
        """Search notes by content"""
        try:
            if not self.notes_file.exists():
                return []
            
            with open(self.notes_file, 'r', encoding='utf-8') as f:
                notes = json.load(f)
            
            # Simple text search
            query_lower = query.lower()
            results = []
            for note in notes:
                if query_lower in note['content'].lower() or query_lower in note['category'].lower():
                    results.append(note)
            
            return results
            
        except Exception as e:
            print(f"[NOTES] Error searching notes: {e}")
            return []
    
    def get_stats(self) -> dict:
        """Get note statistics"""
        try:
            if not self.notes_file.exists():
                return {"total": 0, "categories": {}}
            
            with open(self.notes_file, 'r', encoding='utf-8') as f:
                notes = json.load(f)
            
            # Count by category
            categories = {}
            for note in notes:
                cat = note['category']
                categories[cat] = categories.get(cat, 0) + 1
            
            return {
                "total": len(notes),
                "categories": categories,
                "latest": notes[-1]['timestamp'] if notes else None
            }
            
        except Exception as e:
            print(f"[NOTES] Error getting stats: {e}")
            return {"total": 0, "categories": {}}
