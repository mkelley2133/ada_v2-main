import os
import json
import asyncio
import aiohttp
from datetime import datetime
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from typing import List, Optional

load_dotenv()

class OllamaCadAgent:
    def __init__(self, on_thought=None, on_status=None, model=None):
        self.base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.model = model or os.getenv("OLLAMA_CAD_MODEL", "qwen2.5-coder:7b")
        self.on_thought = on_thought
        self.on_status = on_status

        # System instruction for CAD generation
        self.system_instruction = """
You are a Python-based 3D CAD Engineer using the `build123d` library.
Your goal is to write a Python script that generates a 3D model based on the user's request.

Requirements:
1. Start with `from build123d import *`.
2. Include `import numpy as np` if you use any numpy functions (like `np.sign`, `np.pi`).
3. You MUST assign the final object to a variable named `result_part`.
4. If you create a sketch or line, extrude it to make it a solid `Part`.
5. The model should be centered at (0,0,0) and have reasonable dimensions (mm).
6. **IMPORTANT**: Do NOT use old or PascalCase function names for core operations.
   - Use `make_face()` instead of `MakeFace()`.
   - Use `extrude()` instead of `Extrude()`.
   - Use `fillet()` instead of `Fillet()`.
   - Use `chamfer()` instead of `Chamfer()`.
   - Use `revolve()` instead of `Revolve()`.
   - Use `loft()` instead of `Loft()`.
   - Use `sweep()` instead of `Sweep()`.
   - Use `offset()` instead of `Offset()`.
   - generally prefer lowercase builder methods inside contexts.

7. **Vector Access**: Do NOT access vector components like `v.X`, `v.Y`, `v.Z` unless you are sure they exist (use `v.X` etc on Vector objects, but ensure they are Vectors).
8. **Final Output**: The script MUST end by exporting the final part to an STL file named 'output.stl'.
   - `export_stl(result_part, 'output.stl')`

9. **Error Handling**: Make sure all operations are valid for `build123d`. Avoid deprecated functions.
10. **Units**: All dimensions are in millimeters by default.

**Important Notes:**
- Always use modern `build123d` syntax (lowercase functions, context managers).
- Ensure the final `result_part` is a valid `Part` object.
- Test your logic mentally - if something seems off, double-check the `build123d` documentation.
- For complex shapes, break them down into simpler components and combine them.
- Use appropriate fillets/chamfers for realistic parts.

**Example Structure:**
```python
from build123d import *

# Create your part here
with BuildPart() as part:
    # Your CAD operations
    Box(10, 10, 10)

result_part = part.part
export_stl(result_part, 'output.stl')
```
"""

    async def check_ollama_status(self):
        """Check if Ollama is running"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.base_url}/api/tags") as response:
                    return response.status == 200
        except:
            return False

    async def _make_cad_request(self, prompt: str):
        """Make a request to Ollama for CAD generation"""
        payload = {
            "model": self.model,
            "prompt": f"{self.system_instruction}\n\nGenerate CAD script for: {prompt}",
            "stream": True
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/api/generate",
                    json=payload
                ) as response:
                    if response.status == 200:
                        full_content = ""
                        async for line in response.content:
                            line = line.decode('utf-8').strip()
                            if line:
                                try:
                                    data = json.loads(line)
                                    if 'response' in data:
                                        content = data['response']
                                        full_content += content
                                        # Call thought callback if available
                                        if self.on_thought and content:
                                            await self.on_thought(content)
                                    if data.get('done', False):
                                        break
                                except json.JSONDecodeError:
                                    continue

                        return full_content
                    else:
                        error_text = await response.text()
                        print(f"[CAD Ollama] Error: {response.status} - {error_text}")
                        raise Exception(f"Ollama API error: {response.status}")

        except Exception as e:
            print(f"[CAD Ollama] Request failed: {e}")
            raise e

    async def generate_cad(self, prompt: str, on_progress=None) -> str:
        """Generate CAD script from natural language description"""
        try:
            print(f"[CAD Ollama] Generating CAD for: '{prompt}'")

            # Check if Ollama is running
            if not await self.check_ollama_status():
                raise Exception("Ollama is not running. Please start Ollama first with: ollama serve")

            # Update status if callback available
            if self.on_status:
                await self.on_status("Starting CAD generation with Ollama...")

            # Make the API request
            response = await self._make_cad_request(prompt)

            if not response:
                raise Exception("Empty response from Ollama")

            # Clean up the response (remove any extra text)
            # Ollama usually returns clean responses, but let's clean it up
            response = response.strip()

            # Validate the script has required elements
            if "result_part" not in response:
                raise Exception("Generated script missing required 'result_part' variable")

            if "export_stl" not in response:
                # Add STL export if missing
                response += "\nexport_stl(result_part, 'output.stl')\n"

            print(f"[CAD Ollama] Generated CAD script ({len(response)} chars)")
            return response

        except Exception as e:
            print(f"[CAD Ollama] Error generating CAD: {e}")
            raise e
