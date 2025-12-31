#!/usr/bin/env python3
"""
Test AI-Generated Blender Script Workflow - Simple Version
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
        # Import required modules
        from api_key_manager import get_api_key
        from google import genai
        from google.genai import types
        
        # Initialize voice chat client
        api_key = get_api_key('voice_chat')
        if not api_key:
            print("✗ No voice chat API key available")
            return False
        
        client = genai.Client(http_options={'api_version': 'v1beta'}, api_key=api_key)
        
        # Test 1: Generate Blender script with AI
        print("\n1. Testing AI Blender Script Generation...")
        test_prompt = "a 20mm tall cylinder with 10mm radius and a star pattern on top"
        
        # Create the system instruction for Blender script generation
        system_instruction = """
You are a Blender Python script expert. Generate a complete Python script that creates a 3D model in Blender based on the user's request.

Requirements:
1. Start with "import bpy" and "import os"
2. Clear the scene: bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
3. Create the 3D geometry using bpy.ops.mesh.primitive_* functions
4. Position objects appropriately
5. Select all objects before export: bpy.ops.object.select_all(action='SELECT')
6. Export to STL: bpy.ops.export_mesh.stl(filepath=output_path, use_selection=True)
7. End with print statement showing the export path

The script should be complete and runnable in Blender with --background mode.
Only return the Python code, no explanations or markdown formatting.
"""
        
        # Create the prompt for AI
        ai_prompt = f"Generate a Blender Python script to create: {test_prompt}"
        
        print(f"[AI] Requesting Blender script for: '{test_prompt}'")
        
        # Use the voice chat client to generate the script
        response = await client.aio.models.generate_content(
            model="gemini-3-pro-preview",
            contents=ai_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.7
            )
        )
        
        if response and response.text:
            script = response.text.strip()
            
            # Clean up any markdown formatting
            if script.startswith("```python"):
                script = script[9:]
            if script.startswith("```"):
                script = script[3:]
            if script.endswith("```"):
                script = script[:-3]
            
            script = script.strip()
            
            # Add output path definition if not present
            if "output_path" not in script:
                script = script.replace("bpy.ops.export_mesh.stl(", "output_path = os.path.join(os.getcwd(), \"output.stl\")\n    bpy.ops.export_mesh.stl(")
            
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
        import subprocess
        
        temp_dir = tempfile.mkdtemp()
        
        # Create temporary script file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(script)
            script_path = f.name
        
        print(f"[BLENDER] Executing script: {script_path}")
        
        # Execute Blender with the script
        blender_path = r"C:\Program Files\Blender Foundation\Blender 4.1\blender.exe"
        cmd = [
            blender_path,
            "--background",
            "--python", script_path,
            "--python-exit-code", "1"
        ]
        
        process = subprocess.run(
            cmd,
            cwd=temp_dir,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        # Clean up script file
        try:
            os.unlink(script_path)
        except:
            pass
        
        if process.returncode == 0:
            stl_path = os.path.join(temp_dir, "output.stl")
            if os.path.exists(stl_path):
                size = os.path.getsize(stl_path)
                print(f"✓ STL generated: {size} bytes")
                print(f"✓ File location: {stl_path}")
            else:
                print("✗ Script ran but no STL found")
                return False
        else:
            print(f"✗ Blender execution failed: {process.stderr}")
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
