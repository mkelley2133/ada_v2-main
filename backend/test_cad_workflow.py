#!/usr/bin/env python3
"""
Test script to verify CAD functionality works end-to-end
"""

import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from cad_agent import CadAgent

async def test_cad_generation():
    """Test CAD generation with code preview"""
    print("Testing CAD Agent...")
    
    # Create agent with thought callbacks
    thoughts = []
    def on_thought(text):
        thoughts.append(text)
        print(f"Thought: {text[:100]}...")
    
    agent = CadAgent(on_thought=on_thought)
    
    # Test 1: Generate code preview
    print("\n=== Test 1: Code Preview Generation ===")
    result = await agent.generate_prototype("a simple 10mm cube", show_code=True)
    
    if result and result.get('format') == 'code_preview':
        print("✓ Code preview generated successfully")
        print(f"Code length: {len(result.get('code', ''))} chars")
        print(f"First 200 chars: {result.get('code', '')[:200]}...")
    else:
        print("✗ Code preview generation failed")
        return False
    
    # Test 2: Execute the code
    print("\n=== Test 2: Code Execution ===")
    code = result.get('code', '')
    exec_result = await agent.execute_code(code)
    
    if exec_result and exec_result.get('format') == 'stl':
        print("✓ Code executed successfully")
        print(f"STL size: {len(exec_result.get('data', ''))} bytes")
        print(f"File path: {exec_result.get('file_path', '')}")
    else:
        print("✗ Code execution failed")
        return False
    
    # Test 3: Direct generation (without preview)
    print("\n=== Test 3: Direct Generation ===")
    direct_result = await agent.generate_prototype("a 20mm sphere", show_code=False)
    
    if direct_result and direct_result.get('format') == 'stl':
        print("✓ Direct generation successful")
        print(f"STL size: {len(direct_result.get('data', ''))} bytes")
    else:
        print("✗ Direct generation failed")
        return False
    
    print("\n=== All Tests Passed! ===")
    return True

if __name__ == "__main__":
    try:
        success = asyncio.run(test_cad_generation())
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
