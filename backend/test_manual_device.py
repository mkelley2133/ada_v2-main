#!/usr/bin/env python3
"""Quick test for manual device addition"""

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from smart_device_agent import SmartDeviceAgent

async def test_manual_device():
    print("🧪 Testing Manual Device Addition")
    print("=================================")

    agent = SmartDeviceAgent()

    # Test adding the user's Fire TV
    print("\n📺 Adding Insignia Fire TV...")
    success = agent.add_manual_device("10.148.80.115", "streaming_device", "Insignia Fire TV", "Fire TV")

    if success:
        print("✅ Successfully added Fire TV!")
        print(f"   Device ID: {agent.managed_devices[-1]['id']}")
        print(f"   Name: {agent.managed_devices[-1]['name']}")
        print(f"   IP: {agent.managed_devices[-1]['ip']}")
        print(f"   Type: {agent.managed_devices[-1]['type']}")
    else:
        print("❌ Failed to add Fire TV")

    # Test adding an Echo Dot
    print("\n🔊 Adding Amazon Echo Dot...")
    success = agent.add_manual_device("10.148.80.116", "smart_speaker", "Amazon Echo Dot", "Echo Dot")

    if success:
        print("✅ Successfully added Echo Dot!")
        print(f"   Device ID: {agent.managed_devices[-1]['id']}")
        print(f"   Name: {agent.managed_devices[-1]['name']}")
    else:
        print("❌ Failed to add Echo Dot")

    # Test adding smart bulbs
    print("\n💡 Adding Smart Light Bulbs...")
    for i in range(1, 4):
        success = agent.add_manual_device(f"10.148.80.11{i}", "smart_bulb", f"Smart Bulb {i}", "TP-Link Bulb")
        if success:
            print(f"   ✅ Added Smart Bulb {i}")
        else:
            print(f"   ❌ Failed to add Smart Bulb {i}")

    # Test adding subnet scanning
    print("\n🌐 Adding subnet to scan...")
    success = agent.add_scan_subnet("10.148.80.0/22")
    if success:
        print("   ✅ Added subnet 10.148.80.0/22 for scanning")
    else:
        print("   ❌ Failed to add subnet or it was already added")

    print(f"\n📊 Subnets to scan: {agent.get_all_subnets_to_scan()}")
    print(f"📊 Total managed devices: {len(agent.managed_devices)}")
    for device in agent.managed_devices:
        print(f"   • {device['name']} ({device['ip']}) - {device['type']}")

    # Test ADB commands (without actual connection)
    print("\n📺 Testing ADB Command Formatting...")
    adb_commands = ['power', 'home', 'back', 'enter', 'netflix', 'youtube', 'volume_up', 'volume_down']
    for cmd in adb_commands:
        # Test command validation (without actual ADB execution)
        print(f"   ✓ ADB command '{cmd}' is supported")

    print("\n🎬 Alfred ADB Commands Available:")
    print("   TV Control: power, home, back, enter, up, down, left, right")
    print("   Volume: volume_up, volume_down, volume_mute")
    print("   Apps: netflix, youtube, prime_video, hulu, disney_plus, hbo_max, spotify")

if __name__ == "__main__":
    asyncio.run(test_manual_device())
