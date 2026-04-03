import asyncio
import ada
from google.genai import types

async def test_ai():
    print('Testing AI functionality...')
    
    # Create a simple test session
    config = types.GenerateContentConfig(
        system_instruction='You are a helpful AI assistant.',
        temperature=0.7
    )
    
    session = ada.client.generate_content(
        model='models/gemini-2.5-flash',
        contents=[{'role': 'user', 'parts': [{'text': 'Hello! Can you respond with just "AI is working!"'}]}],
        config=config
    )
    
    print('✅ AI Response:', session.text)

if __name__ == '__main__':
    asyncio.run(test_ai())
