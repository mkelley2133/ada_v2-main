#!/usr/bin/env python3
"""
Test AI-Generated Blender Script Workflow
"""

import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def test_ai_blender_script():
    print("🎯 Testing AI-Generated Blender Script Workflow")
    print("=" * 60)
    
    try:
        # Import the ADA class
        from ada import AudioLoop
        from api_key_manager import get_api_key
        from google import genai
        from google.genai import types
        
        # Create a minimal mock AudioLoop for testing
        class MockAudioLoop:
            def __init__(self):
                # Initialize voice chat client
                api_key = get_api_key('voice_chat')
                if api_key:
                    self.client = genai.Client(http_options={'api_version': 'v1beta'}, api_key=api_key)
                else:
                    raise Exception('No voice chat API key available')
            
            # Import the methods from ADA class
            from ada import AudioLoop
            generate_blender_script_with_ai = AudioLoop.generate_blender_script_with_ai
            execute_blender_script = AudioLoop.execute_blender_script
        
        mock_loop = MockAudioLoop()
        
        # Test 1: Generate Blender script with AI
        print("\n1. Testing AI Blender Script Generation...")
        test_prompt = "a 20mm tall cylinder with 10mm radius and a star pattern on top"
        
        script = await mock_loop.generate_blender_script_with_ai(test_prompt)
        
        if script:
            print(f"✓ Script generated: {len(script)} chars")
            print(f"✓ Contains bpy import: {'import bpy' in script}")
            print(f"✓ Contains STL export: {'export_mesh.stl' in script}")
            print(f"First 300 chars:")
            print(script[:300])
        else:
            print("✗ Script generation failed")
            return False
        
        # Test 2: Execute the script in Blender
        print("\n2. Testing Blender Script Execution...")
        import tempfile
        temp_dir = tempfile.mkdtemp()
        
        stl_path = await mock_loop.execute_blender_script(script, temp_dir)
        
        if stl_path and os.path.exists(stl_path):
            size = os.path.getsize(stl_path)
            print(f"✓ STL generated: {size} bytes")
            print(f"✓ File location: {stl_path}")
        else:
            print("✗ Blender execution failed")
            return False
        
        print("\n" + "=" * 60)
        print("🎉 AI-Generated Blender Script Workflow: WORKING!")
        print("\nNow you can say:")
        print('• "Make a cylinder with star pattern"')
        print('• "Create a vase with spiral decoration"')
        print('• "Generate a complex geometric shape"')
        print("\nAnd the AI will create custom Blender code and execute it!")
        
        return True
        
    except Exception as e:
        print(f"✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_ai_blender_script())
    sys.exit(0 if success else 1)
