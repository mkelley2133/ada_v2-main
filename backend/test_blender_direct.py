#!/usr/bin/env python3
"""Test Blender execution directly with a pre-written script"""

import os
import tempfile
import subprocess

def test_blender_direct():
    """Test Blender execution with a simple pre-written script"""
    print("🔍 Testing Blender Direct Execution")
    print("=" * 40)

    # Find Blender
    blender_paths = [
        "C:\\Program Files\\Blender Foundation\\Blender 4.1\\blender.exe",
        "C:\\Program Files\\Blender Foundation\\Blender 4.2\\blender.exe",
        "C:\\Program Files\\Blender Foundation\\Blender\\blender.exe",
    ]

    blender_path = None
    for path in blender_paths:
        if os.path.exists(path):
            blender_path = path
            break

    if not blender_path:
        # Try in PATH
        try:
            result = subprocess.run(['where', 'blender'], capture_output=True, text=True)
            if result.returncode == 0:
                blender_path = result.stdout.strip().split('\n')[0]
        except:
            pass

    if not blender_path:
        print("❌ Blender not found. Please install Blender 4.1+")
        return

    print(f"✅ Found Blender at: {blender_path}")

    # Create a simple Blender script
    blender_script = '''
import bpy
import os

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Create a cube
bpy.ops.mesh.primitive_cube_add(size=20, location=(0, 0, 0))

# Create a cylinder for the hole
bpy.ops.mesh.primitive_cylinder_add(radius=5, depth=30, location=(0, 0, 0))

# Enter edit mode for boolean operation
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')

# Add boolean modifier to cube
cube = bpy.data.objects["Cube"]
cylinder = bpy.data.objects["Cylinder"]

# Select cube
bpy.context.view_layer.objects.active = cube
bpy.ops.object.modifier_add(type='BOOLEAN')
modifier = cube.modifiers[-1]
modifier.object = cylinder
modifier.operation = 'DIFFERENCE'

# Apply modifier
bpy.ops.object.modifier_apply(modifier=modifier.name)

# Delete cylinder
bpy.data.objects.remove(cylinder)

# Export to STL
output_path = os.path.join(os.getcwd(), "output.stl")
bpy.ops.export_mesh.stl(filepath=output_path, use_selection=True)

print(f"STL exported to: {output_path}")
'''

    # Save script to temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
        f.write(blender_script)
        script_path = f.name

    try:
        # Create output directory
        output_dir = tempfile.gettempdir()
        os.chdir(output_dir)

        # Run Blender
        cmd = [
            blender_path,
            "--background",  # No UI
            "--python", script_path,  # Execute script
            "--python-exit-code", "1"  # Exit after script
        ]

        print("🔨 Running Blender script...")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)

        if result.returncode == 0:
            stl_path = os.path.join(output_dir, "output.stl")
            if os.path.exists(stl_path):
                file_size = os.path.getsize(stl_path)
                print("✅ Blender execution successful!")
                print(f"   STL file: {stl_path}")
                print(f"   File size: {file_size} bytes")
                print("🎉 Blender CAD generation is working!")
                return True
            else:
                print("❌ Script ran but no STL file created")
                print(f"   Blender output: {result.stdout}")
                if result.stderr:
                    print(f"   Errors: {result.stderr}")
        else:
            print("❌ Blender execution failed")
            print(f"   Return code: {result.returncode}")
            print(f"   stdout: {result.stdout}")
            print(f"   stderr: {result.stderr}")

    except subprocess.TimeoutExpired:
        print("❌ Blender execution timed out")
    except Exception as e:
        print(f"❌ Test failed: {e}")
    finally:
        # Clean up
        try:
            os.unlink(script_path)
        except:
            pass

    return False

if __name__ == "__main__":
    success = test_blender_direct()
    if success:
        print("\n🚀 Blender integration is ready for Alfred!")
        print("💡 Now Alfred can generate 3D models using Blender + AI!")
    else:
        print("\n❌ Blender integration needs troubleshooting")
