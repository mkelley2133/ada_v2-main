import os
import json
import asyncio
from datetime import datetime
from google import genai
from api_key_manager import get_api_key, mark_key_failed
from google.genai import types
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from typing import List, Optional

load_dotenv()

class CadAgent:
    def __init__(self, on_thought=None, on_status=None, use_zoo_ai=False, use_ollama=False, use_blender=False):
        self.use_zoo_ai = use_zoo_ai
        self.use_ollama = use_ollama
        self.use_blender = use_blender
        self.on_thought = on_thought  # Callback for streaming thoughts
        self.on_status = on_status  # Callback for retry status info

        if self.use_blender:
            # Try to use Blender (free local 3D software)
            try:
                from cad_agent_blender import BlenderCadAgent
                self.agent = BlenderCadAgent(on_thought=on_thought, on_status=on_status)
                print("[CAD] Using Blender (free 3D software) for CAD generation")
                self.use_ollama = False  # Don't use multiple
                self.use_zoo_ai = False
            except ImportError:
                print("[CAD] Blender agent not available, trying other options")
                self.use_blender = False
            except Exception as e:
                print(f"[CAD] Failed to initialize Blender agent: {e}, trying other options")
                self.use_blender = False

        if self.use_ollama and not self.use_blender:
            # Try to use Ollama (free local AI)
            try:
                from cad_agent_ollama import OllamaCadAgent
                self.agent = OllamaCadAgent(on_thought=on_thought, on_status=on_status)
                print("[CAD] Using Ollama (free local AI) for CAD generation")
                self.use_zoo_ai = False  # Don't use both
            except ImportError:
                print("[CAD] Ollama agent not available, trying other options")
                self.use_ollama = False
            except Exception as e:
                print(f"[CAD] Failed to initialize Ollama agent: {e}, trying other options")
                self.use_ollama = False

        if self.use_zoo_ai and not self.use_ollama and not self.use_blender:
            # Try to import Zoo AI agent
            try:
                from cad_agent_zoo import ZooCadAgent
                self.agent = ZooCadAgent(on_thought=on_thought, on_status=on_status)
                print("[CAD] Using Zoo AI for CAD generation")
            except ImportError:
                print("[CAD] Zoo AI agent not available, falling back to Gemini")
                self.use_zoo_ai = False
            except Exception as e:
                print(f"[CAD] Failed to initialize Zoo AI agent: {e}, falling back to Gemini")
                self.use_zoo_ai = False

        if not self.use_zoo_ai and not self.use_ollama and not self.use_blender:
            # Initialize Gemini agent with dedicated CAD API keys
            api_key = get_api_key("cad_agent")
            if not api_key:
                print("[CAD] No dedicated CAD keys available, falling back to voice chat keys")
                api_key = get_api_key("voice_chat")
                if not api_key:
                    print("[CAD] No Gemini keys available, falling back to Blender agent")
                    # Try to fallback to Blender agent
                    try:
                        from cad_agent_blender import BlenderCadAgent
                        self.agent = BlenderCadAgent(on_thought=on_thought, on_status=on_status)
                        self.use_blender = True
                        print("[CAD] Using Blender (fallback) for CAD generation")
                        return
                    except ImportError:
                        print("[CAD] Blender agent not available")
                        raise ValueError("No valid API keys found and Blender not available")
            self.client = genai.Client(http_options={"api_version": "v1beta"}, api_key=api_key)
            self.current_api_key = api_key  # Track current key for error handling
            # Using Gemini 2.5 Pro for thinking/streaming support
            self.model = "gemini-3-pro-preview"
            print("[CAD] Using Gemini (dedicated CAD keys) for CAD generation")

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

9. **Robustness**: Operations like `fillet()` and `chamfer()` will crash if the radius is too large for the geometry.
   - Use conservative values (e.g., 0.5mm to 2mm) unless you are certain of the dimensions.
   - If a fillet is purely aesthetic, keep it small to ensure success.

Example Script:
```python
from build123d import *

with BuildPart() as p:
    Box(10, 10, 10)
    Fillet(p.edges(), radius=1)

result_part = p.part
export_stl(result_part, 'output.stl')
```
"""

    async def _make_cad_request(self, prompt):
        """Make CAD generation request with automatic key rotation on quota errors"""
        try:
            stream = await self.client.aio.models.generate_content_stream(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=self.system_instruction,
                    temperature=1.0,
                    thinking_config=types.ThinkingConfig(include_thoughts=True)
                )
            )
            return stream
        except Exception as e:
            error_str = str(e)
            if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str or "quota" in error_str.lower():
                print("[CAD] Quota exceeded, trying alternative API key...")
                mark_key_failed(self.current_api_key, 429)

                new_key = get_api_key("cad_agent")
                if not new_key:
                    new_key = get_api_key("voice_chat")
                if new_key and new_key != self.current_api_key:
                    print(f"[CAD] Switching to alternative API key for continued service...")
                    self.client = genai.Client(http_options={"api_version": "v1beta"}, api_key=new_key)
                    self.current_api_key = new_key

                    # Retry with new key
                    stream = await self.client.aio.models.generate_content_stream(
                        model=self.model,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=self.system_instruction,
                            temperature=1.0,
                            thinking_config=types.ThinkingConfig(include_thoughts=True)
                        )
                    )
                    print("[CAD] Successfully switched API keys. Continuing with your request.")
                    return stream
                else:
                    print("[CAD] All API keys exhausted, falling back to Blender agent")
                    # Fallback to Blender agent
                    try:
                        from cad_agent_blender import BlenderCadAgent
                        blender_agent = BlenderCadAgent(on_thought=self.on_thought, on_status=self.on_status)
                        # Return a mock stream with fallback script
                        class FallbackStream:
                            async def __aiter__(self):
                                from cad_agent_blender import BlenderCadAgent
                                fallback_agent = BlenderCadAgent()
                                script = fallback_agent._create_fallback_script(prompt)
                                yield type('MockChunk', (), {
                                    'candidates': [type('MockCandidate', (), {
                                        'content': type('MockContent', (), {
                                            'parts': [type('MockPart', (), {
                                                'text': f"```python\n{script}\n```",
                                                'thought': False
                                            })]
                                        })()
                                    })()]
                                })()
                        return FallbackStream()
                    except Exception as fallback_error:
                        print(f"[CAD] Fallback also failed: {fallback_error}")
                        raise Exception("Sir, all available API keys have exceeded their quota limits and Blender fallback failed.")
            else:
                raise e

    async def generate_prototype(self, prompt: str, output_dir: Optional[str] = None, show_code: bool = False):
        """
        Generates 3D geometry by asking Gemini for a script, then running it LOCALLY.
        Args:
            prompt: User's description of the model to generate.
            output_dir: Directory to save the script and STL. If None, uses temp dir.
        """
        print(f"[CadAgent DEBUG] [START] Generation started for: '{prompt}'")

        # Route to appropriate agent
        if self.use_blender:
            try:
                # Blender generates STL directly
                stl_path = await self.agent.generate_cad(prompt, output_dir=output_dir)
                print(f"[CadAgent DEBUG] [SUCCESS] Blender STL generated: {stl_path}")
                if not stl_path or not os.path.exists(stl_path):
                    raise Exception("Blender CAD generation returned no STL path")

                with open(stl_path, "rb") as f:
                    stl_data = f.read()
                import base64
                b64_stl = base64.b64encode(stl_data).decode('utf-8')

                return {
                    "format": "stl",
                    "data": b64_stl,
                    "file_path": stl_path
                }

            except Exception as e:
                print(f"[CadAgent DEBUG] [ERR] Blender generation failed: {e}")
                raise e
        elif self.use_ollama:
            try:
                code = await self.agent.generate_cad(prompt)

                if show_code:
                    return {
                        "format": "code_preview",
                        "code": code,
                        "raw_content": code
                    }

                # Execute locally to produce STL payload, matching the Gemini path output.
                result = await self.execute_code(code, output_dir=output_dir)
                if not result:
                    raise Exception("Ollama CAD code executed but produced no STL output")
                return result

            except Exception as e:
                print(f"[CadAgent DEBUG] [ERR] Ollama generation failed: {e}")
                raise e
        elif self.use_zoo_ai:
            try:
                script_content = await self.agent.generate_cad(prompt)
                # For Zoo AI, we need to create the output file structure
                if output_dir:
                    os.makedirs(output_dir, exist_ok=True)
                    work_dir = output_dir
                else:
                    import tempfile
                    work_dir = tempfile.gettempdir()

                # Generate timestamped filename
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                script_path = os.path.join(work_dir, f"cad_prototype_{timestamp}.py")

                # Save the script
                with open(script_path, 'w', encoding='utf-8') as f:
                    f.write(script_content)

                print(f"[CadAgent DEBUG] [SUCCESS] Script saved to: {script_path}")
                return script_path

            except Exception as e:
                print(f"[CadAgent DEBUG] [ERR] Zoo AI generation failed: {e}")
                raise e

        try:
            # Use provided output_dir or fall back to temp
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
                work_dir = output_dir
            else:
                import tempfile
                work_dir = tempfile.gettempdir()
            
            # Generate timestamped filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_stl = os.path.join(work_dir, f"output_{timestamp}.stl")
            script_path = os.path.join(work_dir, "current_design.py")

            max_retries = 3
            current_prompt = f"You are a build123d expert. Write a generic python script to create a 3D model of: {prompt}. Ensure you export to 'output.stl'. Unscaled."
            
            for attempt in range(max_retries):
                print(f"[CadAgent DEBUG] Attempt {attempt + 1}/{max_retries}")
                
                # Emit status update
                if self.on_status:
                    status_info = {
                        "status": "generating" if attempt == 0 else "retrying",
                        "attempt": attempt + 1,
                        "max_attempts": max_retries,
                        "error": None
                    }
                    self.on_status(status_info)
                
                # 1. Ask Gemini for the code with streaming and thinking
                raw_content = ""
                stream = await self._make_cad_request(current_prompt)
                async for chunk in stream:
                    if chunk.candidates and chunk.candidates[0].content and chunk.candidates[0].content.parts:
                        for part in chunk.candidates[0].content.parts:
                            if not part.text:
                                continue
                            elif part.thought:
                                # Stream thought to callback
                                if self.on_thought:
                                    self.on_thought(part.text)
                            else:
                                # Accumulate answer text
                                raw_content += part.text
                
                if not raw_content:
                    print("[CadAgent DEBUG] [ERR] Empty response from model.")
                    return None

                # 2. Extract Code Block
                import re
                code_match = re.search(r'```python(.*?)```', raw_content, re.DOTALL)
                if code_match:
                    code = code_match.group(1).strip()
                else:
                    # Fallback: assume entire text is code if no blocks, or fail
                    print("[CadAgent DEBUG] [WARN] No ```python block found. Trying heuristic...")
                    if "import build123d" in raw_content:
                        code = raw_content
                    else:
                        print("[CadAgent DEBUG] [ERR] Could not extract python code.")
                        return None
                
                # If show_code is True, return the code for confirmation instead of executing
                if show_code:
                    return {
                        "format": "code_preview",
                        "code": code,
                        "raw_content": raw_content
                    }
                
                # 3. Save to Local File in cad_outputs folder
                # Fix for Windows paths in python strings: escape backslashes
                safe_output_path = output_stl.replace("\\", "\\\\")
                
                with open(script_path, "w") as f:
                    # Inject output path into the script
                    code_with_path = code.replace("output.stl", safe_output_path)
                    f.write(code_with_path)
                    
                print(f"[CadAgent DEBUG] [EXEC] Running local script: {script_path}")
                
                # 4. Execute Locally
                import subprocess
                import sys
                
                # Use the current Python interpreter (unified environment with build123d + mediapipe)
                try:
                    proc = await asyncio.to_thread(
                        subprocess.run,
                        [sys.executable, script_path],
                        capture_output=True,
                        text=True
                    )
                    stdout, stderr = proc.stdout, proc.stderr
                except Exception as e:
                     print(f"[CadAgent DEBUG] [ERR] Subprocess run failed: {e}")
                     proc = type('obj', (object,), {'returncode': 1})
                     stdout = ""
                     stderr = str(e)
                
                if proc.returncode != 0:
                    error_msg = stderr
                    # Extract a concise error message for display
                    error_lines = error_msg.strip().split('\n')
                    short_error = error_lines[-1][:100] if error_lines else "Unknown error"
                    print(f"[CadAgent DEBUG] [ERR] Script Execution Failed:\n{error_msg}")
                    
                    # Emit retry status with error
                    if self.on_status:
                        self.on_status({
                            "status": "retrying",
                            "attempt": attempt + 1,
                            "max_attempts": max_retries,
                            "error": short_error
                        })
                    
                    # Preparing feedback for next attempt
                    current_prompt = f"""
The Python script you generated failed to execute with the following error:
{error_msg}

Please fix the code to resolve this error. Return the full corrected script. 
Ensure you still export to 'output.stl'.
Original request: {prompt}
"""
                    continue # Retry loop
                
                print(f"[CadAgent DEBUG] [OK] Script executed successfully.")
                
                # 5. Read Output
                if os.path.exists(output_stl):
                    print(f"[CadAgent DEBUG] [file] '{output_stl}' found.")
                    with open(output_stl, "rb") as f:
                        stl_data = f.read()
                        
                    import base64
                    b64_stl = base64.b64encode(stl_data).decode('utf-8')
                    
                    return {
                        "format": "stl",
                        "data": b64_stl,
                        "file_path": output_stl
                    }
                else:
                     print(f"[CadAgent DEBUG] [ERR] '{output_stl}' was not generated.")
                     # If script ran but no output, treat as failure and retry?
                     # Ideally yes.
                     current_prompt = f"The script executed successfully but 'output.stl' was not found. Ensure you call `export_stl(result_part, 'output.stl')` at the end."
                     continue

            # If loop finishes without success
            print("[CadAgent DEBUG] [ERR] All attempts failed.")
            if self.on_status:
                self.on_status({
                    "status": "failed",
                    "attempt": max_retries,
                    "max_attempts": max_retries,
                    "error": "All generation attempts failed"
                })
            return None

        except Exception as e:
            print(f"CadAgent Error: {e}")
            import traceback
            traceback.print_exc()
            return None

    async def execute_code(self, code: str, output_dir: Optional[str] = None):
        """
        Execute provided CAD code and return STL result
        """
        import os
        try:
            # Use provided output_dir or fall back to temp
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
                work_dir = output_dir
            else:
                import tempfile
                work_dir = tempfile.gettempdir()
            
            # Generate timestamped filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_stl = os.path.join(work_dir, f"output_{timestamp}.stl")
            script_path = os.path.join(work_dir, "current_design.py")

            # Fix for Windows paths in python strings: escape backslashes
            safe_output_path = output_stl.replace("\\", "\\\\")
            
            # Inject output path into the script: replace 'output.stl' and quoted variants
            # Also handle export_stl(..., "output.stl") patterns
            code_with_path = code
            code_with_path = code_with_path.replace("output.stl", safe_output_path)
            code_with_path = code_with_path.replace('"output.stl"', f'"{safe_output_path}"')
            code_with_path = code_with_path.replace("'output.stl'", f"'{safe_output_path}'")
            
            with open(script_path, "w") as f:
                f.write(code_with_path)
            
            print(f"[CadAgent DEBUG] [EXEC] Running script: {script_path}")
            print(f"[CadAgent DEBUG] [EXEC] Expected STL: {output_stl}")
            print(f"[CadAgent DEBUG] [EXEC] Code to execute:\n{code_with_path}")
            
            # Execute Locally
            import subprocess
            import sys
            
            try:
                proc = await asyncio.to_thread(
                    subprocess.run,
                    [sys.executable, script_path],
                    capture_output=True,
                    text=True
                )
                stdout, stderr = proc.stdout, proc.stderr
            except Exception as e:
                 print(f"[CadAgent DEBUG] [ERR] Subprocess run failed: {e}")
                 proc = type('obj', (object,), {'returncode': 1})
                 stdout = ""
                 stderr = str(e)
            
            if proc.returncode != 0:
                print(f"[CadAgent DEBUG] [ERR] Script Execution Failed:\n{stderr}")
                return None
            
            print(f"[CadAgent DEBUG] [OK] Script executed successfully.")
            print(f"[CadAgent DEBUG] [EXEC] stdout:\n{stdout}")
            if stderr.strip():
                print(f"[CadAgent DEBUG] [EXEC] stderr:\n{stderr}")
            
            # Read Output
            if os.path.exists(output_stl):
                print(f"[CadAgent DEBUG] [file] '{output_stl}' found.")
                with open(output_stl, "rb") as f:
                    stl_data = f.read()
                    
                import base64
                b64_stl = base64.b64encode(stl_data).decode('utf-8')
                
                return {
                    "format": "stl",
                    "data": b64_stl,
                    "file_path": output_stl
                }
            else:
                 print(f"[CadAgent DEBUG] [ERR] '{output_stl}' was not generated.")
                 print(f"[CadAgent DEBUG] [EXEC] Listing directory contents for debugging:")
                 import os
                 try:
                     for entry in os.listdir(work_dir):
                         print(f"  - {entry}")
                 except Exception as list_e:
                     print(f"  (failed to list: {list_e})")
                 return None

        except Exception as e:
            print(f"CadAgent Execute Error: {e}")
            import traceback
            traceback.print_exc()
            return None

    async def iterate_prototype(self, prompt: str, output_dir: Optional[str] = None):
        """
        Iterates on the existing design by reading 'current_design.py' and applying changes.
        Args:
            prompt: User's description of the changes to make.
            output_dir: Directory containing existing script and where to save new STL.
        """
        print(f"[CadAgent DEBUG] [START] Iteration started for: '{prompt}'")
        
        # Use provided output_dir or fall back to temp
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
            work_dir = output_dir
        else:
            import tempfile
            work_dir = tempfile.gettempdir()
        
        # Generate timestamped filename for the output
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        script_path = os.path.join(work_dir, "current_design.py")
        output_stl = os.path.join(work_dir, f"output_{timestamp}.stl")
        
        existing_code = ""
        
        if os.path.exists(script_path):
            with open(script_path, "r") as f:
                existing_code = f.read()
            
            # Sanitize existing code: replace any absolute paths with 'output.stl'
            # This prevents the LLM from seeing/reproducing Windows paths that cause Unicode escape errors
            import re
            # Match both escaped (\\) and unescaped (\) Windows paths to output.stl
            existing_code = re.sub(
                r"['\"]C:\\\\?Users\\\\?[^'\"]+\\\\?output[^'\"]*\.stl['\"]",
                "'output.stl'",
                existing_code
            )
            # Also handle forward-slash variants
            existing_code = re.sub(
                r"['\"]C:/Users/[^'\"]+/output[^'\"]*\.stl['\"]",
                "'output.stl'",
                existing_code
            )
        else:
             print("[CadAgent DEBUG] [WARN] No existing script found. Falling back to fresh generation.")
             return await self.generate_prototype(prompt)

        # If using Ollama, do an iteration step locally by rewriting the existing code then executing it.
        if self.use_ollama:
            try:
                ollama_prompt = f"""
You are iterating on an existing 3D model script.

Current Python Code:
```python
{existing_code}
```

User Request: {prompt}

Task: Rewrite the code to satisfy the user's request while maintaining the rest of the model structure.
Ensure you still export to 'output.stl'.
"""

                updated_code = await self.agent.generate_cad(ollama_prompt)
                result = await self.execute_code(updated_code, output_dir=output_dir)
                return result
            except Exception as e:
                print(f"[CadAgent DEBUG] [ERR] Ollama iteration failed: {e}")
                raise e

        try:

            max_retries = 3
            current_prompt = f"""
You are iterating on an existing 3D model script.

Current Python Code:
```python
{existing_code}
```

User Request: {prompt}

Task: Rewrite the code to satisfy the user's request while maintaining the rest of the model structure.
Ensure you still export to 'output.stl'.
"""
            
            for attempt in range(max_retries):
                print(f"[CadAgent DEBUG] Iteration Attempt {attempt + 1}/{max_retries}")
                
                # Emit status update
                if self.on_status:
                    status_info = {
                        "status": "generating" if attempt == 0 else "retrying",
                        "attempt": attempt + 1,
                        "max_attempts": max_retries,
                        "error": None
                    }
                    self.on_status(status_info)
                
                # 1. Ask Gemini for the code with streaming and thinking
                raw_content = ""
                stream = await self._make_cad_request(current_prompt)
                async for chunk in stream:
                    if chunk.candidates and chunk.candidates[0].content and chunk.candidates[0].content.parts:
                        for part in chunk.candidates[0].content.parts:
                            if not part.text:
                                continue
                            elif part.thought:
                                # Stream thought to callback
                                if self.on_thought:
                                    self.on_thought(part.text)
                            else:
                                # Accumulate answer text
                                raw_content += part.text
                
                if not raw_content:
                    print("[CadAgent DEBUG] [ERR] Empty response from model.")
                    return None

                # 2. Extract Code Block
                import re
                code_match = re.search(r'```python(.*?)```', raw_content, re.DOTALL)
                if code_match:
                    code = code_match.group(1).strip()
                else:
                    # Fallback: assume entire text is code if no blocks, or fail
                    print("[CadAgent DEBUG] [WARN] No ```python block found. Trying heuristic...")
                    if "import build123d" in raw_content:
                        code = raw_content
                    else:
                        print("[CadAgent DEBUG] [ERR] Could not extract python code.")
                        return None
                
                # If show_code is True, return the code for confirmation instead of executing
                if show_code:
                    return {
                        "format": "code_preview",
                        "code": code,
                        "raw_content": raw_content
                    }
                
                # 3. Save to Local File in cad_outputs folder
                # Overwrite the script so the next iteration builds on this one
                
                # Fix for Windows paths in python strings: escape backslashes
                safe_output_path = output_stl.replace("\\", "\\\\")
                
                with open(script_path, "w") as f:
                    # Inject output path into the script
                    code_with_path = code.replace("output.stl", safe_output_path)
                    f.write(code_with_path)
                    
                print(f"[CadAgent DEBUG] [EXEC] Running local script: {script_path}")
                
                # 4. Execute Locally
                import subprocess
                import sys
                
                # Use asyncio.to_thread for Windows compatibility (asyncio.create_subprocess_exec
                # throws NotImplementedError on Windows with certain event loop policies)
                try:
                    proc = await asyncio.to_thread(
                        subprocess.run,
                        [sys.executable, script_path],
                        capture_output=True,
                        text=True
                    )
                    stdout, stderr = proc.stdout, proc.stderr
                except Exception as e:
                    print(f"[CadAgent DEBUG] [ERR] Subprocess run failed: {e}")
                    proc = type('obj', (object,), {'returncode': 1})()
                    stdout = ""
                    stderr = str(e)
                
                if proc.returncode != 0:
                    error_msg = stderr
                    print(f"[CadAgent DEBUG] [ERR] Script Execution Failed:\n{error_msg}")
                    
                    # Preparing feedback for next attempt
                    current_prompt = f"""
The updated Python script you generated failed to execute with the following error:
{error_msg}

Please fix the code to resolve this error. Return the full corrected script. 
Ensure you still export to 'output.stl'.
"""
                    continue # Retry loop
                
                print(f"[CadAgent DEBUG] [OK] Script executed successfully.")
                
                # 5. Read Output
                if os.path.exists(output_stl):
                    print(f"[CadAgent DEBUG] [file] '{output_stl}' found.")
                    with open(output_stl, "rb") as f:
                        stl_data = f.read()
                        
                    import base64
                    b64_stl = base64.b64encode(stl_data).decode('utf-8')
                    
                    return {
                        "format": "stl",
                        "data": b64_stl,
                        "file_path": output_stl
                    }
                else:
                     print(f"[CadAgent DEBUG] [ERR] '{output_stl}' was not generated.")
                     current_prompt = f"The script executed successfully but '{output_stl}' was not found. Ensure you call `export_stl(result_part, 'output.stl')` at the end."
                     continue

            # If loop finishes without success
            print("[CadAgent DEBUG] [ERR] All attempts failed.")
            if self.on_status:
                self.on_status({
                    "status": "failed",
                    "attempt": max_retries,
                    "max_attempts": max_retries,
                    "error": "All iteration attempts failed"
                })
            return None

        except Exception as e:
            print(f"CadAgent Error: {e}")
            import traceback
            traceback.print_exc()
            return None

