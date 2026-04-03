#!/usr/bin/env python3
"""
CLI helper: generate CAD from a prompt using Ollama, open the script in VS Code,
wait for you to run it, then open the resulting STL in the Alfred CAD viewer.
Usage: python cad_cli.py "a phone stand with a 15 degree tilt and a cable slot"
"""
import os
import sys
import asyncio
import base64
import time
import subprocess
from datetime import datetime
from pathlib import Path

# Add backend to path so we can import agents
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

from cad_agent_ollama import OllamaCadAgent
from project_manager import ProjectManager

def get_project_root():
    """Detect the repo root (projects/ folder lives here)"""
    return Path(__file__).parent

def get_ollama_model():
    return os.getenv("OLLAMA_CAD_MODEL", "qwen2.5-coder:7b")

def open_in_vscode(file_path: Path):
    """Open a file in VS Code"""
    try:
        subprocess.run(["code", str(file_path)], check=True)
        print(f"[CLI] Opened in VS Code: {file_path}")
    except Exception as e:
        print(f"[CLI] [WARN] Could not open VS Code: {e}")
        print(f"[CLI] Please open manually: {file_path}")

def wait_for_stl(output_dir: Path, timeout_seconds=120):
    """Wait until an STL file appears or timeout"""
    print(f"[CLI] Waiting for STL file in {output_dir} (timeout {timeout_seconds}s)...")
    start = time.time()
    while time.time() - start < timeout_seconds:
        stl_files = list(output_dir.glob("*.stl"))
        if stl_files:
            # Pick the newest
            newest = max(stl_files, key=lambda p: p.stat().st_mtime)
            print(f"[CLI] Detected STL: {newest}")
            return newest
        time.sleep(2)
    print(f"[CLI] [ERR] No STL file detected within {timeout_seconds}s.")
    return None

async def generate_cad_and_view(prompt: str):
    project_root = get_project_root()
    project_manager = ProjectManager(str(project_root))
    cad_output_dir = project_manager.get_current_project_path() / "cad"
    cad_output_dir.mkdir(parents=True, exist_ok=True)

    print(f"[CLI] Using Ollama model: {get_ollama_model()}")
    print(f"[CLI] Output dir: {cad_output_dir}")

    try:
        # 1) Generate code with Ollama
        agent = OllamaCadAgent(model=get_ollama_model())
        print("[CLI] Generating CAD code with Ollama...")
        code = await agent.generate_cad(prompt)
        if not code:
            print("[CLI] [ERR] Ollama returned empty code.")
            return
        print("[CLI] Code generated. Opening in VS Code...")

        # 2) Write script to a temp file and open in VS Code
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        script_path = cad_output_dir / f"cad_script_{ts}.py"
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(code)
        open_in_vscode(script_path)

        # 3) Instruct user to run the script
        print("[CLI] Please run the script in VS Code (Ctrl+F5 or 'python cad_script_....py').")
        print("[CLI] The script should create an STL file in this same folder.")

        # 4) Wait for STL file to appear
        stl_path = wait_for_stl(cad_output_dir)
        if not stl_path:
            print("[CLI] [ERR] No STL produced. Aborting.")
            return

        # 5) Copy to project cad folder with a friendly name (if not already there)
        safe_prompt = "".join(c for c in prompt if c.isalnum() or c in (' ', '-', '_'))[:30].strip().replace(" ", "_")
        final_name = f"{ts}_{safe_prompt}.stl"
        final_path = cad_output_dir / final_name
        if stl_path != final_path:
            import shutil
            shutil.copy2(stl_path, final_path)
            print(f"[CLI] Copied to project: {final_path}")

        # 6) Tell user to view in Alfred UI
        print("[CLI] Done! Open the CAD window in Alfred UI to view the model.")
        print(f"[CLI] STL path: {final_path}")

    except Exception as e:
        print(f"[CLI] [ERR] {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python cad_cli.py \"your prompt here\"")
        sys.exit(1)
    prompt = " ".join(sys.argv[1:])
    asyncio.run(generate_cad_and_view(prompt))
