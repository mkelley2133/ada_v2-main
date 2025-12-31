#!/usr/bin/env python3
"""Test Ollama CAD generation"""

import asyncio
import subprocess
import sys
import os

def check_ollama_installed():
    """Check if Ollama is installed"""
    try:
        result = subprocess.run(['ollama', '--version'],
                              capture_output=True, text=True, timeout=5)
        return result.returncode == 0, result.stdout.strip()
    except:
        return False, None

def install_ollama_instructions():
    """Provide installation instructions"""
    print("🚀 Ollama Installation Instructions:")
    print("=" * 50)
    print("1. Download from: https://ollama.ai/download")
    print("2. Install the Windows version")
    print("3. Run: ollama serve")
    print("4. Pull a coding model: ollama pull codellama")
    print("5. Run this test again")
    print()
    print("💡 Ollama runs AI models locally - completely free and private!")

async def test_ollama_cad():
    """Test Ollama CAD generation"""
    print("🔍 Testing Ollama CAD Generation")
    print("=" * 40)

    # Check if Ollama is installed
    installed, version = check_ollama_installed()
    if not installed:
        print("❌ Ollama is not installed")
        install_ollama_instructions()
        return

    print(f"✅ Ollama installed: {version}")

    # Import and test the CAD agent
    try:
        from cad_agent_ollama import OllamaCadAgent

        # Initialize with a coding model
        cad_agent = OllamaCadAgent(model="codellama")

        # Check if Ollama service is running
        is_running = await cad_agent.check_ollama_status()
        if not is_running:
            print("❌ Ollama service is not running")
            print("💡 Start Ollama with: ollama serve")
            print("💡 Make sure you have a coding model: ollama pull codellama")
            return

        print("✅ Ollama service is running")

        # Test CAD generation
        test_prompt = "Create a simple cube with 10mm sides"
        print(f"\n🔨 Testing CAD generation: '{test_prompt}'")

        result = await cad_agent.generate_cad(test_prompt)
        if result and len(result) > 100:
            print("✅ CAD script generated successfully!")
            print(f"Script length: {len(result)} characters")
            print("Script preview:")
            print(result[:500] + "..." if len(result) > 500 else result)

            # Check for required elements
            has_build123d = "from build123d import" in result
            has_result_part = "result_part" in result
            has_export = "export_stl" in result

            print("
📋 Validation:"            print(f"   ✅ build123d import: {has_build123d}")
            print(f"   ✅ result_part variable: {has_result_part}")
            print(f"   ✅ STL export: {has_export}")

            if all([has_build123d, has_result_part, has_export]):
                print("\n🎉 Ollama CAD generation is working perfectly!")
                print("💡 This is completely FREE and runs locally!")
            else:
                print("\n⚠️ Script generated but may need refinement")
        else:
            print("❌ CAD generation failed or returned empty result")

    except ImportError:
        print("❌ Could not import Ollama CAD agent")
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_ollama_cad())
