import os
import json
import asyncio
import aiohttp
from datetime import datetime
from api_key_manager import get_api_key, mark_key_failed
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from typing import List, Optional

load_dotenv()

class ZooCadAgent:
    def __init__(self, on_thought=None, on_status=None):
        api_key = get_api_key("cad_agent_zoo")
        if not api_key:
            raise ValueError("No valid Zoo AI API keys found for CAD agent")
        self.api_key = api_key
        self.current_api_key = api_key  # Track current key for error handling
        self.on_thought = on_thought  # Callback for streaming thoughts
        self.on_status = on_status  # Callback for retry status info

        # Zoo.dev API endpoint (mechanical CAD platform)
        self.base_url = "https://api.zoo.dev"
        self.api_version = "v1"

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

    async def _make_cad_request(self, prompt: str):
        """Make a request to Zoo AI for CAD generation"""
    headers = {
        "Authorization": f"Bearer {self.current_api_key}",
        "X-API-Key": self.current_api_key,  # Some services require this
        "Content-Type": "application/json",
        "HTTP-Referer": "https://alfred-ai-assistant.com",
        "X-Title": "Alfred AI Assistant"
    }

        # Prepare the messages for Zoo AI
        messages = [
            {"role": "system", "content": self.system_instruction},
            {"role": "user", "content": f"Generate a build123d Python script for: {prompt}"}
        ]

        payload = {
            "model": "anthropic/claude-3.5-sonnet",  # Good for coding/CAD tasks
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 4000,
            "stream": True  # Enable streaming for real-time responses
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/{self.api_version}/chat/completions",
                    headers=headers,
                    json=payload
                ) as response:
                    if response.status == 200:
                        # Handle streaming response
                        full_content = ""
                        async for line in response.content:
                            line = line.decode('utf-8').strip()
                            if line.startswith('data: '):
                                if line == 'data: [DONE]':
                                    break
                                try:
                                    data = json.loads(line[6:])  # Remove 'data: ' prefix
                                    if 'choices' in data and data['choices']:
                                        delta = data['choices'][0].get('delta', {})
                                        if 'content' in delta:
                                            content = delta['content']
                                            full_content += content
                                            # Call thought callback if available
                                            if self.on_thought and content:
                                                await self.on_thought(content)
                                except json.JSONDecodeError:
                                    continue

                        return full_content
                    else:
                        error_text = await response.text()
                        print(f"[CAD Zoo] API Error: {response.status} - {error_text}")

                        # Handle quota/rate limit errors
                        if response.status == 429:
                            print("[CAD Zoo] Rate limit exceeded, marking key as failed")
                            mark_key_failed(self.current_api_key, 429)

                            # Try to get another key
                            new_key = get_api_key("cad_agent_zoo")
                            if new_key and new_key != self.current_api_key:
                                print("[CAD Zoo] Switching to alternative API key")
                                self.current_api_key = new_key
                                # Retry with new key (recursive call with depth limit)
                                return await self._make_cad_request(prompt)
                            else:
                                raise Exception("All available Zoo AI keys have exceeded their quota limits.")

                        raise Exception(f"Zoo AI API error: {response.status}")

        except Exception as e:
            error_str = str(e)
            if "429" in error_str or "quota" in error_str.lower():
                print("[CAD Zoo] Quota exceeded, trying alternative API key...")
                mark_key_failed(self.current_api_key, 429)

                new_key = get_api_key("cad_agent_zoo")
                if new_key and new_key != self.current_api_key:
                    print(f"[CAD Zoo] Switching to alternative API key for continued service...")
                    self.current_api_key = new_key
                    # Retry with new key
                    return await self._make_cad_request(prompt)
                else:
                    raise Exception("Sir, all available Zoo AI keys have exceeded their quota limits. Please add additional keys or wait for quota reset.")
            else:
                raise e

    async def generate_cad(self, prompt: str, on_progress=None) -> str:
        """Generate CAD script from natural language description"""
        try:
            print(f"[CAD Zoo] Generating CAD for: '{prompt}'")

            # Update status if callback available
            if self.on_status:
                await self.on_status("Starting CAD generation with Zoo AI...")

            # Make the API request
            response = await self._make_cad_request(prompt)

            if not response:
                raise Exception("Empty response from Zoo AI")

            # Clean up the response (remove markdown code blocks if present)
            if "```python" in response:
                # Extract code from markdown
                start = response.find("```python") + 9
                end = response.find("```", start)
                if end == -1:
                    end = len(response)
                cad_script = response[start:end].strip()
            elif "```" in response:
                # Generic code block
                start = response.find("```") + 3
                end = response.find("```", start)
                if end == -1:
                    end = len(response)
                cad_script = response[start:end].strip()
            else:
                cad_script = response.strip()

            print(f"[CAD Zoo] Generated CAD script ({len(cad_script)} chars)")

            # Validate the script has required elements
            if "result_part" not in cad_script:
                raise Exception("Generated script missing required 'result_part' variable")

            if "export_stl" not in cad_script:
                # Add STL export if missing
                cad_script += "\nexport_stl(result_part, 'output.stl')\n"

            return cad_script

        except Exception as e:
            print(f"[CAD Zoo] Error generating CAD: {e}")
            raise e
