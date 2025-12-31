#!/usr/bin/env python3
"""Test Alexa web-based integration"""

import asyncio
import os
from dotenv import load_dotenv
from alexa_agent import get_alexa_agent

load_dotenv()

async def test_alexa_web_integration():
    print("🌐 Testing Alexa Web-Based Integration")
    print("=" * 50)

    # Get Alexa agent
    alexa_agent = get_alexa_agent()

    print("🔧 Testing web-based Alexa control...")

    try:
        # Test authentication setup
        print("\n🔐 Setting up web authentication...")
        alexa_email = os.getenv('ALEXA_EMAIL')
        auth_success = await alexa_agent.authenticate(alexa_email, os.getenv('ALEXA_PASSWORD'))

        if auth_success:
            print("✅ Web authentication setup successful!")
            if alexa_email:
                print(f"   📧 Credentials configured for: {alexa_email}")
            else:
                print("   ⚠️  No credentials - manual login required through browser")
        else:
            print("❌ Authentication setup failed!")
            return

        # Test device discovery
        print("\n📱 Testing device type discovery...")
        devices = await alexa_agent.get_devices()

        if devices:
            print(f"✅ Found {len(devices)} device types:")
            categories = {}
            for device in devices:
                cat = device['category']
                if cat not in categories:
                    categories[cat] = []
                categories[cat].append(device['name'])

            for category, device_names in categories.items():
                print(f"   {category.title()}: {', '.join(device_names[:3])}{'...' if len(device_names) > 3 else ''}")
        else:
            print("❌ No device types found!")

        # Test device registration
        print("\n📝 Testing device registration...")
        test_device_names = ["Living Room Light", "Kitchen Lamp", "Bedroom Fan", "Thermostat"]
        alexa_agent.add_user_devices(test_device_names)
        print(f"   ✅ Registered {len(test_device_names)} user devices")

        # Refresh device list to show registered devices
        devices = await alexa_agent.get_devices(force_refresh=True)
        print(f"   📱 Now showing {len(devices)} registered devices:")
        for device in devices[:5]:  # Show first 5
            if device['provider'] == 'alexa_user_defined':
                print(f"      - {device['name']} ({device['category']})")

        # Test device control simulation
        if devices:
            print("\n🎮 Testing device control simulation...")
            # Find a user-registered device
            test_device = None
            for device in devices:
                if device['provider'] == 'alexa_user_defined':
                    test_device = device
                    break

            if test_device:
                device_name = test_device['name']
                print(f"   Testing with device: {device_name}")

                # Test turning off
                result = await alexa_agent.control_device(device_name, "off")
                print(f"   📝 Generated command: {result.split('.')[0]}")

                # Test getting status
                print(f"\n📊 Testing device status for {device_name}...")
                status = await alexa_agent.get_device_status(device_name)
                print("   📋 Status information provided")

        print("\n🎉 Alexa web integration test completed!")
        print("\n💡 How it works:")
        print("   1. Voice commands generate Alexa voice instructions")
        print("   2. Alfred can open Alexa web interface")
        print("   3. You speak the generated command to your Alexa device")
        print("   4. No complex API authentication required!")
        print("   5. Works with any Alexa-compatible devices")

        print("\n🎤 Example voice commands:")
        print("   'turn on living room light' → Opens web + gives voice command")
        print("   'set bedroom lamp brightness to 50' → Opens web + gives voice command")
        print("   'list my alexa devices' → Shows available device types")

    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_alexa_web_integration())
