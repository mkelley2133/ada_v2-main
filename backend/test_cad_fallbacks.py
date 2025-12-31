#!/usr/bin/env python3
"""
Test script to verify CAD functionality works with fallback options
"""

import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from cad_agent import CadAgent

async def test_cad_fallbacks():
    """Test CAD generation with fallback options"""
    print("Testing CAD Agent with fallbacks...")
    
    thoughts = []
    def on_thought(text):
        thoughts.append(text)
        print(f"Thought: {text[:100]}...")
    
    # Test 1: Try Ollama (free local AI)
    print("\n=== Test 1: Ollama Agent ===")
    try:
        agent = CadAgent(on_thought=on_thought, use_ollama=True)
        print("✓ Ollama agent initialized successfully")
        
        # Test simple generation
        result = await agent.generate_prototype("a simple 10mm cube", show_code=True)
        if result:
            print(f"✓ Ollama result: {result.get('format', 'unknown')}")
        else:
            print("✗ Ollama generation failed")
    except Exception as e:
        print(f"✗ Ollama not available: {e}")
    
    # Test 2: Try Blender agent
    print("\n=== Test 2: Blender Agent ===")
    try:
        agent = CadAgent(on_thought=on_thought, use_blender=True)
        print("✓ Blender agent initialized successfully")
        
        # Test simple generation
        result = await agent.generate_prototype("a simple 10mm cube", show_code=True)
        if result:
            print(f"✓ Blender result: {result.get('format', 'unknown')}")
        else:
            print("✗ Blender generation failed")
    except Exception as e:
        print(f"✗ Blender not available: {e}")
    
    # Test 3: Try Zoo AI
    print("\n=== Test 3: Zoo AI Agent ===")
    try:
        agent = CadAgent(on_thought=on_thought, use_zoo_ai=True)
        print("✓ Zoo AI agent initialized successfully")
        
        # Test simple generation
        result = await agent.generate_prototype("a simple 10mm cube", show_code=True)
        if result:
            print(f"✓ Zoo AI result: {result.get('format', 'unknown')}")
        else:
            print("✗ Zoo AI generation failed")
    except Exception as e:
        print(f"✗ Zoo AI not available: {e}")
    
    print("\n=== Fallback Tests Complete ===")
    return True

if __name__ == "__main__":
    try:
        success = asyncio.run(test_cad_fallbacks())
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
