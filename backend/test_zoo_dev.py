#!/usr/bin/env python3
"""Test Zoo.dev API"""

import asyncio
import aiohttp
import json

async def test_zoo_dev():
    api_key = "api-fbafdbd9-4ec0-4991-aa66-e458538b7255"

    print("🔍 Testing Zoo.dev API")
    print("=" * 40)
    print(f"API Key: {api_key[:20]}...")

    # Try different possible Zoo.dev API endpoints
    endpoints_to_test = [
        # Common API endpoints
        ("https://api.zoo.dev/v1/models", "GET"),
        ("https://api.zoo.dev/v1/projects", "GET"),
        ("https://api.zoo.dev/v1/designs", "GET"),
        ("https://api.zoo.dev/v1/cad", "GET"),

        # Try creating a design (based on the URL format)
        ("https://api.zoo.dev/v1/designs", "POST"),
    ]

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "Alfred-CAD/1.0"
    }

    for endpoint, method in endpoints_to_test:
        print(f"\n🧪 Testing: {method} {endpoint}")

        try:
            async with aiohttp.ClientSession() as session:
                if method == "GET":
                    async with session.get(endpoint, headers=headers) as response:
                        print(f"   Status: {response.status}")
                        if response.status == 200:
                            text = await response.text()
                            print(f"   ✅ Success! Response: {text[:300]}...")
                        elif response.status == 401:
                            print("   ❌ 401 Unauthorized - check API key")
                        elif response.status == 404:
                            print("   ❌ 404 Not Found - endpoint doesn't exist")
                        else:
                            error = await response.text()
                            print(f"   ❌ Error {response.status}: {error[:100]}...")
                elif method == "POST":
                    # Try creating a simple CAD design
                    payload = {
                        "prompt": "A simple cube with 10mm sides",
                        "format": "stl"
                    }
                    async with session.post(endpoint, headers=headers, json=payload) as response:
                        print(f"   Status: {response.status}")
                        if response.status in [200, 201]:
                            text = await response.text()
                            print(f"   ✅ Design created! Response: {text[:200]}...")
                        else:
                            error = await response.text()
                            print(f"   ❌ Error: {error[:100]}...")

        except Exception as e:
            print(f"   ❌ Exception: {str(e)[:100]}...")

    print("\n🔍 Checking if Zoo.dev has public API documentation...")

if __name__ == "__main__":
    asyncio.run(test_zoo_dev())
