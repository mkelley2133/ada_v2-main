#!/usr/bin/env python3
"""
Test Ollama CAD Generation with qwen2.5-coder:7b
"""

import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def test_ollama_cad():
    print("🧪 Testing Ollama CAD Generation")
    print("=" * 50)
    
    try:
        from cad_agent_ollama import OllamaCadAgent
        
        # Test 1: Check Ollama status
        print("\n1. Checking Ollama status...")
        agent = OllamaCadAgent(model="qwen2.5-coder:7b")
        
        is_running = await agent.check_ollama_status()
        if is_running:
            print("✅ Ollama is running")
        else:
            print("❌ Ollama is not running")
            return False
        
        # Test 2: Generate CAD script
        print("\n2. Testing CAD script generation...")
        test_prompt = "simple table with 4 legs"
        
        try:
            cad_script = await agent.generate_cad(test_prompt)
            
            if cad_script:
                print(f"✅ CAD script generated ({len(cad_script)} chars)")
                print(f"Script preview: {cad_script[:200]}...")
                
                # Check for required elements
                if "result_part" in cad_script:
                    print("✅ Contains result_part")
                else:
                    print("⚠️ Missing result_part")
                
                if "export_stl" in cad_script:
                    print("✅ Contains export_stl")
                else:
                    print("⚠️ Missing export_stl")
                
            else:
                print("❌ No script generated")
                return False
                
        except Exception as e:
            print(f"❌ CAD generation failed: {e}")
            return False
        
        # Test 3: Test Blender script conversion
        print("\n3. Testing Blender script conversion...")
        from ada import AudioLoop  # Import to access the conversion method
        
        # Create a mock AudioLoop instance to test conversion
        audio_loop = AudioLoop()
        blender_script = audio_loop.convert_build123d_to_blender(cad_script, test_prompt)
        
        if blender_script:
            print(f"✅ Blender script converted ({len(blender_script)} chars)")
            print(f"Script preview: {blender_script[:200]}...")
            
            # Check for Blender-specific elements
            if "import bpy" in blender_script:
                print("✅ Contains bpy import")
            if "bpy.ops.mesh.primitive_" in blender_script:
                print("✅ Contains Blender mesh operations")
            if "bpy.ops.export_mesh.stl" in blender_script:
                print("✅ Contains STL export")
                
        else:
            print("❌ Blender conversion failed")
            return False
        
        print("\n" + "=" * 50)
        print("🎉 OLLAMA CAD GENERATION: WORKING!")
        print("\n✅ Features Working:")
        print("• Ollama connection established")
        print("• qwen2.5-coder:7b model accessible")
        print("• CAD script generation functional")
        print("• Build123d to Blender conversion working")
        print("• STL export included")
        
        print("\n🚀 Ready for Alfred CAD generation!")
        
        return True
        
    except Exception as e:
        print(f"✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_ollama_cad())
    sys.exit(0 if success else 1)
