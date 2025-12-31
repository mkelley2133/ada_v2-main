#!/usr/bin/env python3
"""Simple test for CAD generation functionality"""

import asyncio
import tempfile
import os
from cad_agent import CadAgent

async def test_cad():
    print("🧪 Testing CAD Generation")
    print("=" * 30)

    # Create a temporary directory for testing
    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"Using temp directory: {temp_dir}")

        # Initialize CAD agent
        print("Initializing CAD Agent...")
        cad_agent = CadAgent()

        # Test prompt
        test_prompt = "Create a simple cube with 20mm sides"
        print(f"Testing with prompt: '{test_prompt}'")

        try:
            # Generate CAD
            print("Generating CAD...")
            result = await cad_agent.generate_prototype(test_prompt, output_dir=temp_dir)

            if result:
                print("✅ CAD Generation Successful!")
                print(f"Result keys: {list(result.keys())}")

                # Check if STL file was created
                stl_files = [f for f in os.listdir(temp_dir) if f.endswith('.stl')]
                if stl_files:
                    print(f"✅ STL file created: {stl_files[0]}")
                    file_path = os.path.join(temp_dir, stl_files[0])
                    file_size = os.path.getsize(file_path)
                    print(f"File size: {file_size} bytes")
                else:
                    print("❌ No STL file found")

                return True
            else:
                print("❌ CAD Generation Failed - No result returned")
                return False

        except Exception as e:
            print(f"❌ CAD Generation Error: {e}")
            import traceback
            traceback.print_exc()
            return False

if __name__ == "__main__":
    success = asyncio.run(test_cad())
    if success:
        print("\n🎉 CAD functionality is working correctly!")
    else:
        print("\n💥 CAD functionality has issues that need fixing.")
