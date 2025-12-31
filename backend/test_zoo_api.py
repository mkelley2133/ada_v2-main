#!/usr/bin/env python3
"""Test Zoo AI API connectivity"""

import os
import asyncio
import aiohttp

async def test_zoo_api():
    # Try both with and without "api-" prefix
    api_keys_to_test = [
        "api-fbafdbd9-4ec0-4991-aa66-e458538b7255",  # Original
        "fbafdbd9-4ec0-4991-aa66-e458538b7255",      # Without api- prefix
    ]

    for api_key in api_keys_to_test:
        print(f"\n🔍 Testing API Key: {api_key[:20]}...")
        print("=" * 40)

        # Test different possible endpoints for various AI services
        endpoints_to_test = [
            # OpenRouter (we know this works for models endpoint)
            ("https://openrouter.ai/api/v1/models", {"Authorization": f"Bearer {api_key}"}),
            ("https://openrouter.ai/api/v1/chat/completions", {"Authorization": f"Bearer {api_key}"}),

            # Together AI
            ("https://api.together.xyz/v1/models", {"Authorization": f"Bearer {api_key}"}),
            ("https://api.together.xyz/v1/chat/completions", {"Authorization": f"Bearer {api_key}"}),

            # Grok via xAI (they use xai- prefix keys usually, but let's check)
            ("https://api.x.ai/v1/models", {"Authorization": f"Bearer {api_key}"}),

            # Anthropic (they use sk-ant- prefix usually)
            ("https://api.anthropic.com/v1/messages", {"x-api-key": api_key, "anthropic-version": "2023-06-01"}),

            # Cohere
            ("https://api.cohere.ai/v1/models", {"Authorization": f"Bearer {api_key}"}),

            # AI21 Labs
            ("https://api.ai21.com/studio/v1/models", {"Authorization": f"Bearer {api_key}"}),
        ]

        for endpoint_data in endpoints_to_test:
            if isinstance(endpoint_data, tuple):
                endpoint, endpoint_headers = endpoint_data
            else:
                endpoint, endpoint_headers = endpoint_data, {"Authorization": f"Bearer {api_key}"}

            print(f"\n🧪 Testing: {endpoint}")
            try:
                async with aiohttp.ClientSession() as session:
                    # Use POST for chat completions, GET for models
                    if "chat/completions" in endpoint or "messages" in endpoint:
                        async with session.post(endpoint,
                                              headers={**endpoint_headers, "Content-Type": "application/json"},
                                              json={"model": "test", "messages": [{"role": "user", "content": "test"}]}) as response:
                            print(f"   Status: {response.status} (POST)")
                    else:
                        async with session.get(endpoint, headers=endpoint_headers) as response:
                            print(f"   Status: {response.status} (GET)")

                    if response.status == 200:
                        text = await response.text()
                        print(f"   ✅ SUCCESS with key: {api_key[:20]}...")
                        print(f"   Endpoint: {endpoint}")
                        print(f"   Response preview: {text[:200]}...")
                        return api_key, endpoint
                    else:
                        error = await response.text()
                        print(f"   ❌ Error: {error[:100]}...")
            except Exception as e:
                print(f"   ❌ Exception: {str(e)[:100]}...")

    print("\n❌ No working endpoints found for either API key format")
    return None, None

if __name__ == "__main__":
    working_key, working_endpoint = asyncio.run(test_zoo_api())
    if working_key:
        print(f"\n🎉 Found working combination!")
        print(f"API Key: {working_key}")
        print(f"Endpoint: {working_endpoint}")
    else:
        print("\n❌ Could not find a working service for this API key")
