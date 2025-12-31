#!/usr/bin/env python3
"""Test Zoo AI CAD generation"""

import os
import asyncio
import sys

# Set the Zoo AI key for testing
os.environ["ZOO_API_KEY"] = "api-fbafdbd9-4ec0-4991-aa66-e458538b7255"

try:
    from cad_agent import CadAgent
    from api_key_manager import get_api_key

    async def test_zoo_cad():
        print("🧪 Testing Zoo AI CAD Generation")
        print("=" * 40)

        # Check if Zoo AI key is available
        zoo_key = get_api_key("cad_agent_zoo")
        if not zoo_key:
            print("❌ No Zoo AI key found")
            # Check environment variables
            import os
            env_keys = [k for k in os.environ.keys() if 'ZOO' in k.upper() or 'API' in k.upper()]
            print(f"🔍 Available env vars with ZOO/API: {env_keys}")
            for key in env_keys:
                print(f"   {key} = {os.environ.get(key)[:20]}...")
            return

        print(f"✅ Zoo AI key found: {zoo_key[:15]}...")
        print(f"🔑 Full key starts with: {zoo_key[:25]}...")

        # Initialize CAD agent with Zoo AI
        try:
            cad_agent = CadAgent(use_zoo_ai=True)
            print("✅ Zoo AI CAD agent initialized")
        except Exception as e:
            print(f"❌ Failed to initialize Zoo AI agent: {e}")
            return

        # Test a simple CAD generation
        test_prompt = "Create a simple cube with 10mm sides"
        print(f"\n🔨 Testing CAD generation: '{test_prompt}'")

        try:
            result = await cad_agent.generate_prototype(test_prompt)
            if result and os.path.exists(result):
                print(f"✅ CAD script generated successfully: {result}")

                # Read and display a bit of the generated script
                with open(result, 'r') as f:
                    content = f.read()
                    print(f"📝 Generated script preview ({len(content)} chars):")
                    print(content[:300] + "..." if len(content) > 300 else content)

            else:
                print("❌ CAD generation failed - no script returned")

        except Exception as e:
            print(f"❌ CAD generation error: {e}")
            import traceback
            traceback.print_exc()

    if __name__ == "__main__":
        asyncio.run(test_zoo_cad())

except ImportError as e:
    print(f"❌ Import error: {e}")
    print("💡 Make sure all dependencies are installed")
