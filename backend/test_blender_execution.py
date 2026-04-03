#!/usr/bin/env python3
"""
Debug Blender Script Execution
"""

import asyncio
import sys
import os
import tempfile
import subprocess

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def test_blender_execution():
    print("🧪 Testing Blender Script Execution")
    print("=" * 50)
    
    try:
        # Test 1: Check Blender installation
        print("\n1. Checking Blender installation...")
        blender_path = r"C:\Program Files\Blender Foundation\Blender 4.1\blender.exe"
        
        if os.path.exists(blender_path):
            print(f"✅ Blender found at: {blender_path}")
        else:
            print(f"❌ Blender not found at: {blender_path}")
            return False
        
        # Test 2: Create a simple test script
        print("\n2. Creating test script...")
        test_script = '''
import bpy
import os

print("Blender script started")

# Clear the scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Create a simple cube
bpy.ops.mesh.primitive_cube_add(size=1)
cube = bpy.context.active_object
cube.name = "TestCube"
cube.scale = (1.0, 1.0, 1.0)
cube.location = (0, 0, 0.5)

print("Cube created")

# Select all objects
bpy.ops.object.select_all(action='SELECT')

# Export to STL
output_path = os.path.join(os.getcwd(), "test_output.stl")
bpy.ops.export_mesh.stl(filepath=output_path, use_selection=True)

print(f"STL exported to: {output_path}")
'''
        
        # Save script to temp file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(test_script)
            script_path = f.name
        
        print(f"✅ Test script saved: {os.path.basename(script_path)}")
        
        # Test 3: Execute Blender with the script
        print("\n3. Executing Blender script...")
        
        # Create output directory
        output_dir = tempfile.mkdtemp()
        print(f"Output directory: {output_dir}")
        
        # Execute Blender
        cmd = [
            blender_path,
            "--background",
            "--python", script_path,
            "--python-exit-code", "1"
        ]
        
        print(f"Command: {' '.join(cmd)}")
        
        process = subprocess.run(
            cmd,
            cwd=output_dir,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        print(f"Return code: {process.returncode}")
        
        if process.stdout:
            print(f"STDOUT:\n{process.stdout}")
        
        if process.stderr:
            print(f"STDERR:\n{process.stderr}")
        
        # Test 4: Check if STL was created
        print("\n4. Checking STL output...")
        stl_path = os.path.join(output_dir, "test_output.stl")
        
        if os.path.exists(stl_path):
            stl_size = os.path.getsize(stl_path)
            print(f"✅ STL file created: {os.path.basename(stl_path)} ({stl_size} bytes)")
            
            if stl_size > 0:
                print("✅ STL file has content")
            else:
                print("⚠️ STL file is empty")
        else:
            print("❌ STL file not found")
            
            # List all files in output directory
            files = os.listdir(output_dir)
            print(f"Files in output directory: {files}")
        
        # Clean up
        try:
            os.unlink(script_path)
            if os.path.exists(stl_path):
                os.unlink(stl_path)
            os.rmdir(output_dir)
        except:
            pass
        
        print("\n" + "=" * 50)
        if process.returncode == 0 and os.path.exists(stl_path):
            print("🎉 BLENDER EXECUTION: WORKING!")
            return True
        else:
            print("❌ BLENDER EXECUTION: FAILED!")
            return False
        
    except Exception as e:
        print(f"✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_blender_execution())
    sys.exit(0 if success else 1)
