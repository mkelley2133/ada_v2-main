#!/usr/bin/env python3
"""Test Together AI for CAD generation"""

import asyncio
import aiohttp
import json
import os

async def test_together():
    api_key = os.getenv("ZOO_API_KEY", "api-fbafdbd9-4ec0-4991-aa66-e458538b7255")

    print("🔍 Testing Together AI for CAD")
    print("=" * 40)
    print(f"API Key: {api_key[:20]}...")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    try:
        async with aiohttp.ClientSession() as session:
            # Test models endpoint
            async with session.get("https://api.together.xyz/v1/models", headers=headers) as response:
                print(f"Models endpoint: {response.status}")
                if response.status == 200:
                    models_text = await response.text()
                    models_data = json.loads(models_text)

                    # Look for coding/models that could do CAD
                    coding_models = []
                    for model in models_data:
                        model_id = model.get("id", "").lower()
                        if any(keyword in model_id for keyword in ["codellama", "code", "starcoder", "wizardcoder", "deepseek", "llama", "mixtral"]):
                            coding_models.append(model["id"])

                    print(f"💻 Found {len(coding_models)} coding models:")
                    for model in coding_models[:5]:
                        print(f"   • {model}")

                    # Test a coding model for CAD generation
                    if coding_models:
                        test_model = coding_models[0]  # Use first available
                        print(f"\n🧪 Testing CAD generation with: {test_model}")

                        cad_prompt = """You are a Python CAD expert using build123d. Generate a Python script for a simple cube.

Requirements:
- Use `from build123d import *`
- Create a 10mm x 10mm x 10mm cube
- Export to STL as 'output.stl'
- Use modern build123d syntax

Script:"""

                        payload = {
                            "model": test_model,
                            "messages": [{"role": "user", "content": cad_prompt}],
                            "max_tokens": 1000,
                            "temperature": 0.7
                        }

                        async with session.post("https://api.together.xyz/v1/chat/completions",
                                              headers=headers, json=payload) as chat_response:
                            print(f"Chat completion: {chat_response.status}")
                            if chat_response.status == 200:
                                chat_data = await chat_response.json()
                                content = chat_data["choices"][0]["message"]["content"]
                                print("✅ CAD script generated!")
                                print(f"Script preview: {content[:300]}...")

                                # Check if it looks like valid Python CAD code
                                if "from build123d import" in content and "export_stl" in content:
                                    print("🎉 Valid CAD script generated!")
                                    return test_model, content
                                else:
                                    print("⚠️ Generated content doesn't look like CAD code")
                            else:
                                error = await chat_response.text()
                                print(f"❌ Chat error: {error[:100]}...")

                else:
                    error = await response.text()
                    print(f"❌ Models error: {error[:100]}...")

    except Exception as e:
        print(f"❌ Exception: {str(e)}")

    return None, None

if __name__ == "__main__":
    model, script = asyncio.run(test_together())
    if model:
        print(f"\n✅ Together AI works! Model: {model}")
        print("CAD generation is possible with this service!")
    else:
        print("\n❌ Together AI doesn't work with this API key")
