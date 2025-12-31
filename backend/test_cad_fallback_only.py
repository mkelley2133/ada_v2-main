#!/usr/bin/env python3
"""
Test CAD functionality with Blender fallback when API keys are exhausted
"""

import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from cad_agent import CadAgent

async def test_cad_with_fallback():
    """Test CAD generation with forced fallback to Blender"""
    print("Testing CAD Agent with Blender fallback...")
    
    thoughts = []
    def on_thought(text):
        thoughts.append(text)
        print(f"Thought: {text[:100]}...")
    
    # Force Blender agent by setting use_blender=True
    print("\n=== Testing Blender Agent Directly ===")
    try:
        agent = CadAgent(on_thought=on_thought, use_blender=True)
        print("✓ Blender agent initialized successfully")
        
        # Test simple generation
        result = await agent.generate_prototype("a simple 10mm cube", show_code=True)
        if result:
            print(f"✓ Blender result format: {result.get('format', 'unknown')}")
            if result.get('format') == 'code_preview':
                print(f"✓ Generated code length: {len(result.get('code', ''))} chars")
                print(f"First 200 chars: {result.get('code', '')[:200]}...")
            elif result.get('format') == 'stl':
                print(f"✓ Generated STL size: {len(result.get('data', ''))} bytes")
        else:
            print("✗ Blender generation failed")
    except Exception as e:
        print(f"✗ Blender agent failed: {e}")
    
    # Test fallback mechanism by mocking API failure
    print("\n=== Testing Fallback Mechanism ===")
    try:
        # Create agent that will fallback to Blender
        agent = CadAgent(on_thought=on_thought)
        
        # Mock the _make_cad_request to simulate quota exceeded
        original_make_request = agent._make_cad_request
        async def mock_failing_request(prompt):
            # Simulate quota exceeded error
            raise Exception("429 Too Many Requests")
        
        agent._make_cad_request = mock_failing_request
        
        print("✓ Set up mock API failure")
        
        # This should trigger the fallback
        result = await agent.generate_prototype("a simple 10mm cube", show_code=True)
        
        if result and result.get('format') == 'code_preview':
            print("✓ Fallback to Blender successful")
            print(f"Generated code: {result.get('code', '')[:200]}...")
        else:
            print("✗ Fallback failed or returned unexpected result")
            
    except Exception as e:
        print(f"Fallback test error: {e}")
    
    print("\n=== Fallback Test Complete ===")
    return True

if __name__ == "__main__":
    try:
        success = asyncio.run(test_cad_with_fallback())
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
