#!/usr/bin/env python3
"""Test Replicate API for CAD generation"""

import asyncio
import aiohttp
import json
import os

# Set API key if available
os.environ["REPLICATE_API_KEY"] = os.getenv("ZOO_API_KEY", "api-fbafdbd9-4ec0-4991-aa66-e458538b7255")

async def test_replicate():
    api_key = os.getenv("REPLICATE_API_KEY", "api-fbafdbd9-4ec0-4991-aa66-e458538b7255")

    print("🔍 Testing Replicate API for CAD")
    print("=" * 40)
    print(f"API Key: {api_key[:20]}...")

    headers = {
        "Authorization": f"Token {api_key}",
        "Content-Type": "application/json"
    }

    # Test Replicate API
    try:
        async with aiohttp.ClientSession() as session:
            # Test models endpoint
            async with session.get("https://api.replicate.com/v1/models", headers=headers) as response:
                print(f"Models endpoint: {response.status}")
                if response.status == 200:
                    models_text = await response.text()
                    print(f"✅ Models accessible: {models_text[:200]}...")

                    # Look for CAD-related models
                    models_data = json.loads(models_text)
                    cad_models = []

                    for model in models_data.get("results", []):
                        name = model.get("name", "").lower()
                        owner = model.get("owner", "").lower()
                        if any(keyword in f"{owner}/{name}" for keyword in ["cad", "3d", "design", "geometry", "mesh", "stl"]):
                            cad_models.append(f"{owner}/{name}")

                    print(f"🎨 Found {len(cad_models)} potential CAD models:")
                    for model in cad_models[:5]:  # Show first 5
                        print(f"   • {model}")

                    # Test a CAD model if available
                    if cad_models:
                        test_model = cad_models[0]
                        print(f"\n🧪 Testing CAD model: {test_model}")

                        payload = {
                            "version": "latest",  # Will need actual version
                            "input": {
                                "prompt": "Create a simple cube with 10mm sides in STL format"
                            }
                        }

                        # Note: This might not work without the correct model version
                        # But it shows the API structure

                else:
                    error = await response.text()
                    print(f"❌ Models error: {error[:100]}...")

    except Exception as e:
        print(f"❌ Exception: {str(e)}")

if __name__ == "__main__":
    asyncio.run(test_replicate())
