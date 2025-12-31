#!/usr/bin/env python3
"""Test OpenRouter API directly"""

import asyncio
import aiohttp
import json

async def test_openrouter():
    api_key = "api-fbafdbd9-4ec0-4991-aa66-e458538b7255"

    print("🔍 Testing OpenRouter API directly")
    print("=" * 40)

    # Test different auth methods
    auth_methods = [
        {"Authorization": f"Bearer {api_key}"},
        {"X-API-Key": api_key},
        {
            "Authorization": f"Bearer {api_key}",
            "X-API-Key": api_key,
            "HTTP-Referer": "https://alfred-ai-assistant.com",
            "X-Title": "Alfred AI Assistant"
        }
    ]

    for i, headers in enumerate(auth_methods, 1):
        print(f"\n🧪 Testing auth method {i}:")
        print(f"   Headers: {list(headers.keys())}")

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={**headers, "Content-Type": "application/json"},
                    json={
                        "model": "anthropic/claude-3.5-sonnet",
                        "messages": [{"role": "user", "content": "Hello, test message"}],
                        "max_tokens": 10
                    }
                ) as response:
                    print(f"   Status: {response.status}")
                    if response.status == 200:
                        result = await response.json()
                        print(f"   ✅ Success! Response: {result}")
                        return True
                    else:
                        error = await response.text()
                        print(f"   ❌ Error: {error[:200]}...")

        except Exception as e:
            print(f"   ❌ Exception: {str(e)}")

    print("\n❌ All auth methods failed")
    return False

if __name__ == "__main__":
    asyncio.run(test_openrouter())
