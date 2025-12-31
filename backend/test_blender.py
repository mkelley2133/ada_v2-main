#!/usr/bin/env python3
"""Test Blender CAD generation"""

import asyncio
import os

async def test_blender_cad():
    """Test Blender CAD generation"""
    print("🔍 Testing Blender CAD Generation")
    print("=" * 40)

    try:
        from cad_agent_blender import BlenderCadAgent

        # Initialize Blender agent
        blender_agent = BlenderCadAgent()
        print("✅ Blender CAD agent initialized")

        # Check if Blender is available
        if not blender_agent.check_blender_available():
            print("❌ Blender is not available")
            print(f"   Expected path: {blender_agent.blender_path}")
            print("   Please install Blender 4.1+ or update the path")
            return

        print("✅ Blender is available")

        # Test CAD generation
        test_prompt = "Create a simple cube with 20mm sides and a cylindrical hole through the center"
        print(f"\n🔨 Testing CAD generation: '{test_prompt}'")

        # Generate the CAD model
        stl_path = await blender_agent.generate_cad(test_prompt)

        if stl_path and os.path.exists(stl_path):
            print("✅ CAD generation successful!")
            print(f"   STL file created: {stl_path}")
            file_size = os.path.getsize(stl_path)
            print(f"   File size: {file_size} bytes")

            # Basic validation - check if it's a valid STL file
            with open(stl_path, 'rb') as f:
                header = f.read(80).decode('ascii', errors='ignore').strip()
                if header.startswith('solid') or b'facet' in f.read(100):
                    print("   ✅ STL file appears valid")
                else:
                    print("   ⚠️ STL file format uncertain")

            print("\n🎉 Blender CAD generation is working!")
            print("💡 You can now generate complex 3D models using Blender's powerful features!")

        else:
            print("❌ CAD generation failed - no STL file created")

    except ImportError:
        print("❌ Could not import Blender CAD agent")
        print("   Make sure Blender is installed and the path is correct")
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_blender_cad())
