#!/usr/bin/env python3
"""Test AI21 Labs API specifically"""

import asyncio
import aiohttp
import json

async def test_ai21():
    # Try both key formats
    api_keys = [
        "api-fbafdbd9-4ec0-4991-aa66-e458538b7255",  # Original
        "fbafdbd9-4ec0-4991-aa66-e458538b7255",      # Without api-
    ]

    for api_key in api_keys:
        print(f"\n🔍 Testing AI21 with key: {api_key[:20]}...")
        print("=" * 50)

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        # Test models endpoint
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get("https://api.ai21.com/studio/v1/models", headers=headers) as response:
                    print(f"Models endpoint: {response.status}")
                    if response.status == 200:
                        text = await response.text()
                        print(f"✅ Models response: {text[:300]}...")

                        # Test completion endpoint with correct AI21 format
                        completion_payload = {
                            "prompt": "Hello, this is a test",
                            "maxTokens": 10,
                            "temperature": 0.7
                        }

                        # Try the correct AI21 endpoint format
                        async with session.post("https://api.ai21.com/studio/v1/jamba-instruct/complete",
                                              headers=headers, json=completion_payload) as comp_response:
                            print(f"Completion endpoint: {comp_response.status}")
                            if comp_response.status == 200:
                                comp_text = await comp_response.text()
                                print(f"✅ Completion response: {comp_text[:200]}...")
                                print(f"\n🎉 AI21 WORKS with key: {api_key}")
                                return api_key
                            else:
                                comp_error = await comp_response.text()
                                print(f"❌ Completion error: {comp_error[:100]}...")

        except Exception as e:
            print(f"❌ Exception: {str(e)}")

    print("\n❌ AI21 doesn't work with this API key")
    return None

if __name__ == "__main__":
    working_key = asyncio.run(test_ai21())
    if working_key:
        print(f"\n✅ AI21 API key confirmed: {working_key}")
    else:
        print("\n❌ This API key doesn't work with AI21")
