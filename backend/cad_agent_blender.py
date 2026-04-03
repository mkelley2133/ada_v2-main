import os
import json
import asyncio
import subprocess
import tempfile
from datetime import datetime
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from typing import List, Optional

load_dotenv()

class BlenderCadAgent:
    def __init__(self, on_thought=None, on_status=None, blender_path=None):
        # Try to find Blender automatically
        self.blender_path = blender_path or self._find_blender()
        self.on_thought = on_thought
        self.on_status = on_status

        # System instruction for Blender CAD generation
        self.system_instruction = """
You are a Blender Python expert. Your task is to write a Python script that creates a 3D model in Blender based on the user's request.

Requirements:
1. The script should work with Blender 4.1+
2. Start with proper imports and scene setup
3. Create 3D geometry using Blender's Python API
4. Apply materials/textures if appropriate
5. Position the model at world origin (0,0,0)
6. The final model should be selected and active
7. End with exporting to STL format: 'output.stl'

**Important Blender API Usage:**
- Use `bpy` for Blender operations
- Use `bmesh` for mesh operations when needed
- Create objects with `bpy.data.objects.new()` and link to scene
- Use `bpy.ops.mesh.primitive_*` for basic shapes
- Use modifiers for complex operations
- Always set object mode: `bpy.ops.object.mode_set(mode='OBJECT')`

**Script Structure:**
```python
import bpy
import bmesh

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Create your 3D model here
# Example: Create a cube
bpy.ops.mesh.primitive_cube_add(size=10, location=(0, 0, 0))

# Apply materials/modifiers as needed

# Export to STL
bpy.ops.export_mesh.stl(filepath='output.stl', use_selection=True)
```

**Best Practices:**
- Use context managers when possible
- Clean up unused objects
- Set proper scale (Blender uses unitless by default, assume 1 unit = 1mm)
- Add subdivisions for smooth surfaces
- Use appropriate primitive operations

**Final Output:**
The script MUST export the final model to 'output.stl' in the current directory.
"""

    def _find_blender(self):
        """Try to find Blender installation"""
        common_paths = [
            "C:\\Program Files\\Blender Foundation\\Blender 4.1\\blender.exe",
            "C:\\Program Files\\Blender Foundation\\Blender 4.2\\blender.exe",
            "C:\\Program Files\\Blender Foundation\\Blender\\blender.exe",
            "/Applications/Blender.app/Contents/MacOS/Blender",  # macOS
            "/usr/bin/blender",  # Linux
            "/opt/blender/blender"  # Linux alternative
        ]

        # Check common paths
        for path in common_paths:
            if os.path.exists(path):
                return path

        # Try to find in PATH
        try:
            result = subprocess.run(['where', 'blender'], capture_output=True, text=True)
            if result.returncode == 0:
                return result.stdout.strip().split('\n')[0]
        except:
            pass

        return "blender"  # Hope it's in PATH

    def check_blender_available(self):
        """Check if Blender is available"""
        try:
            result = subprocess.run([self.blender_path, '--version'],
                                  capture_output=True, text=True, timeout=10)
            return result.returncode == 0 and "Blender" in result.stdout
        except:
            return False

    async def _make_cad_request(self, prompt: str):
        """Generate Blender script using Ollama (free option)"""
        try:
            # Try Ollama first (free)
            try:
                from cad_agent_ollama import OllamaCadAgent
                import os
                ollama_model = os.getenv("OLLAMA_CAD_MODEL", "qwen2.5-coder:7b")
                ollama_agent = OllamaCadAgent(model=ollama_model)

                blender_prompt = f"{self.system_instruction}\n\nCreate a Blender Python script for: {prompt}"
                response = await ollama_agent._make_cad_request(blender_prompt)
                return response

            except Exception as e:
                print(f"[CAD Blender] Ollama not available: {e}")

            # Fallback to Gemini
            try:
                from cad_agent import CadAgent
                gemini_agent = CadAgent()

                blender_prompt = f"""Convert this CAD request to a Blender Python script: {prompt}

{self.system_instruction}

Generate ONLY the Blender Python script, no explanations."""

                # Get the stream from Gemini
                stream = await gemini_agent._make_cad_request(blender_prompt)

                # Consume the stream to get the text
                full_content = ""
                async for chunk in stream:
                    if chunk.text:
                        full_content += chunk.text
                        # Call thought callback if available
                        if self.on_thought and chunk.text:
                            await self.on_thought(chunk.text)

                return full_content

            except Exception as e:
                print(f"[CAD Blender] Gemini fallback failed: {e}")
                # Create a basic fallback script for common requests
                return self._create_fallback_script(prompt)

        except Exception as e:
            print(f"[CAD Blender] Script generation failed: {e}")
            raise e

    def _execute_blender_script(self, script_content: str, output_dir: str) -> str:
        """Execute Blender script and return STL path"""
        # Create a temporary script file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as script_file:
            script_file.write(script_content)
            script_path = script_file.name

        try:
            # Set working directory to output dir
            os.chdir(output_dir)

            # Run Blender with the script
            cmd = [
                self.blender_path,
                "--background",  # Run without UI
                "--python", script_path,  # Execute our script
                "--python-exit-code", "1"  # Exit after script
            ]

            print(f"[CAD Blender] Running: {' '.join(cmd)}")
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)

            if result.returncode == 0:
                stl_path = os.path.join(output_dir, "output.stl")
                if os.path.exists(stl_path):
                    print(f"[CAD Blender] STL exported successfully: {stl_path}")
                    return stl_path
                else:
                    print(f"[CAD Blender] Script ran but no STL found at {stl_path}")
                    # Check for any STL files in the directory
                    for file in os.listdir(output_dir):
                        if file.endswith('.stl'):
                            stl_path = os.path.join(output_dir, file)
                            print(f"[CAD Blender] Found STL: {stl_path}")
                            return stl_path
            else:
                print(f"[CAD Blender] Blender execution failed: {result.stderr}")
                raise Exception(f"Blender execution failed: {result.stderr}")

        except subprocess.TimeoutExpired:
            raise Exception("Blender script execution timed out")
        except Exception as e:
            raise Exception(f"Blender execution error: {str(e)}")
        finally:
            # Clean up temporary script
            try:
                os.unlink(script_path)
            except:
                pass

        return None

    async def generate_cad(self, prompt: str, output_dir: Optional[str] = None) -> str:
        """Generate CAD model using Blender"""
        try:
            print(f"[CAD Blender] Generating CAD for: '{prompt}'")

            # Check if Blender is available
            if not self.check_blender_available():
                raise Exception(f"Blender not found at {self.blender_path}. Please install Blender 4.1+")

            # Update status
            if self.on_status:
                await self.on_status("Generating Blender script with AI...")

            # Generate Blender script using AI
            script_content = await self._make_cad_request(prompt)

            if not script_content:
                raise Exception("Empty script generated")

            # Clean up the script (extract Python code if wrapped in markdown)
            if "```python" in script_content:
                start = script_content.find("```python") + 9
                end = script_content.find("```", start)
                if end == -1:
                    end = len(script_content)
                script_content = script_content[start:end].strip()
            elif "```" in script_content:
                start = script_content.find("```") + 3
                end = script_content.find("```", start)
                if end == -1:
                    end = len(script_content)
                script_content = script_content[start:end].strip()

            print(f"[CAD Blender] Generated script ({len(script_content)} chars)")

            # Set up output directory
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
                work_dir = output_dir
            else:
                work_dir = tempfile.gettempdir()

            # Update status
            if self.on_status:
                await self.on_status("Executing Blender script...")

            # Execute Blender script
            stl_path = self._execute_blender_script(script_content, work_dir)

            if stl_path and os.path.exists(stl_path):
                print(f"[CAD Blender] Success! STL generated: {stl_path}")
                return stl_path
            else:
                raise Exception("Blender script executed but no STL file was generated")

        except Exception as e:
            print(f"[CAD Blender] Error: {e}")
            raise e

    def _create_fallback_script(self, prompt: str) -> str:
        """Create a basic Blender script for common CAD requests when AI is unavailable"""
        prompt_lower = prompt.lower()

        # Check for specific case requests
        if "raspberry pi" in prompt_lower or "pi case" in prompt_lower or "rpi" in prompt_lower:
            return self._raspberry_pi_case_script()
        
        # Basic shape templates
        elif "cube" in prompt_lower:
            if "hole" in prompt_lower or "cylinder" in prompt_lower:
                # Cube with cylindrical hole
                return self._cube_with_hole_script()
            else:
                return self._basic_cube_script()
        elif "sphere" in prompt_lower:
            return self._basic_sphere_script()
        elif "cylinder" in prompt_lower:
            return self._basic_cylinder_script()
        elif "cone" in prompt_lower:
            return self._basic_cone_script()
        else:
            # Default to cube
            return self._basic_cube_script()

    def _basic_cube_script(self) -> str:
        """Basic cube script"""
        return '''import bpy
import os

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Create a cube
bpy.ops.mesh.primitive_cube_add(size=20, location=(0, 0, 0))

# Export to STL
output_path = os.path.join(os.getcwd(), "output.stl")
bpy.ops.export_mesh.stl(filepath=output_path, use_selection=True)

print(f"STL exported to: {output_path}")
'''

    def _cube_with_hole_script(self) -> str:
        """Cube with cylindrical hole"""
        return '''import bpy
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

    def _basic_sphere_script(self) -> str:
        """Basic sphere script"""
        return '''import bpy
import os

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Create a sphere
bpy.ops.mesh.primitive_uv_sphere_add(radius=10, location=(0, 0, 0))

# Export to STL
output_path = os.path.join(os.getcwd(), "output.stl")
bpy.ops.export_mesh.stl(filepath=output_path, use_selection=True)

print(f"STL exported to: {output_path}")
'''

    def _basic_cylinder_script(self) -> str:
        """Basic cylinder script"""
        return '''import bpy
import os

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Create a cylinder
bpy.ops.mesh.primitive_cylinder_add(radius=10, depth=20, location=(0, 0, 0))

# Export to STL
output_path = os.path.join(os.getcwd(), "output.stl")
bpy.ops.export_mesh.stl(filepath=output_path, use_selection=True)

print(f"STL exported to: {output_path}")
'''

    def _basic_cone_script(self) -> str:
        """Basic cone script"""
        return '''import bpy
import os

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Create a cone
bpy.ops.mesh.primitive_cone_add(radius1=10, radius2=0, depth=20, location=(0, 0, 0))

# Export to STL
output_path = os.path.join(os.getcwd(), "output.stl")
bpy.ops.export_mesh.stl(filepath=output_path, use_selection=True)

print(f"STL exported to: {output_path}")
'''

    def _raspberry_pi_case_script(self) -> str:
        """Raspberry Pi 5 case script - simple box version"""
        return '''import bpy
import os

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Raspberry Pi 5 dimensions (mm) - simple box case
pi_length = 85.0
pi_width = 56.0
pi_height = 17.0
wall_thickness = 2.0
margin = 2.0

# Create outer box
outer_length = pi_length + (2 * margin) + (2 * wall_thickness)
outer_width = pi_width + (2 * margin) + (2 * wall_thickness)
outer_height = pi_height + (2 * wall_thickness) + 5.0

bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
case_box = bpy.context.active_object
case_box.scale = (outer_length/2, outer_width/2, outer_height/2)

# Add some simple mounting holes as cylinders (no boolean operations)
hole_positions = [
    (pi_length/2 - 3.5, pi_width/2 - 3.5, -outer_height/2 + wall_thickness),
    (-pi_length/2 + 3.5, pi_width/2 - 3.5, -outer_height/2 + wall_thickness),
    (pi_length/2 - 3.5, -pi_width/2 + 3.5, -outer_height/2 + wall_thickness),
    (-pi_length/2 + 3.5, -pi_width/2 + 3.5, -outer_height/2 + wall_thickness)
]

for pos in hole_positions:
    bpy.ops.mesh.primitive_cylinder_add(radius=1.5, depth=wall_thickness*2, location=pos)

# Add ventilation slots on top (separate objects, no boolean)
for i in range(3):
    x_pos = -outer_width/4 + i * (outer_width/8)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, x_pos, outer_height/2))
    vent = bpy.context.active_object
    vent.scale = (outer_length/4, 1, 1)

# Select all objects for export
bpy.ops.object.select_all(action='SELECT')

# Export to STL
output_path = os.path.join(os.getcwd(), "output.stl")
bpy.ops.export_mesh.stl(filepath=output_path, use_selection=True)

print(f"Raspberry Pi 5 case STL exported to: {output_path}")
'''
