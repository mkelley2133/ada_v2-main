#!/usr/bin/env python3
"""Test Alexa integration functionality"""

import asyncio
import os
from dotenv import load_dotenv
from alexa_agent import get_alexa_agent

load_dotenv()

async def test_alexa_integration():
    print("🤖 Testing Alexa Integration")
    print("=" * 40)

    # Get Alexa agent
    alexa_agent = get_alexa_agent()

    # Check environment variables
    alexa_email = os.getenv('ALEXA_EMAIL')
    alexa_password = os.getenv('ALEXA_PASSWORD')

    if not alexa_email or not alexa_password:
        print("❌ Missing Alexa credentials!")
        print("Please add to your .env file:")
        print("ALEXA_EMAIL=your_amazon_email@example.com")
        print("ALEXA_PASSWORD=your_amazon_password")
        return

    print(f"✅ Found credentials for: {alexa_email}")

    try:
        # Test authentication
        print("\n🔐 Testing authentication...")
        auth_success = await alexa_agent.authenticate(alexa_email, alexa_password)

        if not auth_success:
            print("❌ Authentication failed!")
            return

        print("✅ Authentication successful!")

        # Test device discovery
        print("\n📱 Discovering devices...")
        devices = await alexa_agent.get_devices()

        if devices:
            print(f"✅ Found {len(devices)} controllable devices:")
            for device in devices:
                print(f"   - {device['name']} ({device['type']})")
        else:
            print("⚠️  No controllable devices found.")
            print("   This could mean:")
            print("   - You don't have any Alexa-compatible smart devices")
            print("   - The devices aren't set up in your Alexa app")
            print("   - API authentication succeeded but device discovery failed")
            print("   - Try checking your Alexa app to ensure devices are online")

        # Test device control (if devices exist)
        if devices:
            print("\n🎮 Testing device control...")
            first_device = devices[0]
            device_name = first_device['name']
            print(f"   Testing with device: {device_name}")

            # Test turning off (assuming it's safe)
            result = await alexa_agent.control_device(device_name, "off")
            print(f"   Result: {result}")

            # Wait a moment
            await asyncio.sleep(2)

            # Test turning back on
            result = await alexa_agent.control_device(device_name, "on")
            print(f"   Result: {result}")

        print("\n🎉 Alexa integration test completed!")

    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_alexa_integration())
