#!/usr/bin/env python3
"""Test Smart Device discovery and control"""

import asyncio
import os
from smart_device_agent import get_smart_device_agent

async def test_smart_devices():
    print("🏠 Testing Smart Device Discovery & Control")
    print("=" * 55)

    # Get smart device agent
    agent = get_smart_device_agent()

    try:
        # Show network information first
        network_info = agent.get_network_info()
        print(f"🌐 Network: {network_info['network_name']}")
        print(f"📍 Local IP: {network_info['ip']}")
        print(f"🏠 Network Range: {network_info['network_range']}")
        print()

        print("🎯 Looking for your devices:")
        print("   • Insignia Fire TV")
        print("   • Amazon Echo Dot")
        print("   • 3 Smart Light Bulbs")
        print()

        # Test network scanning
        print("🔍 Scanning network for your devices...")
        devices = await agent.scan_network_devices(force_scan=True)

        if devices:
            print(f"\n✅ Found {len(devices)} devices on '{network_info['network_name']}' network:")
            print("-" * 60)

            # Categorize devices
            fire_tvs = []
            echo_dots = []
            smart_bulbs = []
            other_devices = []

            for device in devices:
                device_type = device.get('type', '').lower()
                device_name = device.get('name', '').lower()
                protocol = device.get('protocol', '')

                if 'fire' in device_type or 'fire' in device_name:
                    fire_tvs.append(device)
                elif 'echo' in device_type or 'echo' in device_name:
                    echo_dots.append(device)
                elif 'light' in device_type or 'bulb' in device_type or 'kasa' in protocol or 'hue' in protocol:
                    smart_bulbs.append(device)
                else:
                    other_devices.append(device)

            # Display categorized results
            if fire_tvs:
                print(f"📺 FIRE TV DEVICES ({len(fire_tvs)}):")
                for device in fire_tvs:
                    print(f"   • {device['name']} - {device['ip']} ({device.get('protocol', 'unknown')})")

            if echo_dots:
                print(f"\n🎙️ ECHO DOT DEVICES ({len(echo_dots)}):")
                for device in echo_dots:
                    print(f"   • {device['name']} - {device['ip']} ({device.get('protocol', 'unknown')})")

            if smart_bulbs:
                print(f"\n💡 SMART BULBS ({len(smart_bulbs)}):")
                for device in smart_bulbs:
                    print(f"   • {device['name']} - {device['ip']} ({device.get('protocol', 'unknown')})")

            if other_devices:
                print(f"\n📱 OTHER DEVICES ({len(other_devices)}):")
                for device in other_devices[:5]:  # Show first 5
                    print(f"   • {device['name']} - {device['ip']} ({device.get('protocol', 'unknown')})")
                if len(other_devices) > 5:
                    print(f"   ... and {len(other_devices) - 5} more devices")

            print("-" * 60)

            # Summary
            found_fire_tv = len(fire_tvs) > 0
            found_echo_dot = len(echo_dots) > 0
            found_bulbs = len(smart_bulbs) >= 3

            print("📊 SCAN SUMMARY:")
            print(f"   Fire TV: {'✅ FOUND' if found_fire_tv else '❌ NOT FOUND'}")
            print(f"   Echo Dot: {'✅ FOUND' if found_echo_dot else '❌ NOT FOUND'}")
            print(f"   Smart Bulbs (3+): {'✅ FOUND' if found_bulbs else '❌ NOT FOUND'}")

        else:
            print("❌ No devices found on network")
            print("   Possible issues:")
            print("   • Devices might be turned off")
            print("   • Devices might be on a different network segment")
            print("   • Firewall blocking discovery")
            print("   • Try running as administrator (Windows)")

        # Test device listing (should include discovered devices)
        print("\n📋 Testing device listing...")
        all_devices = await agent.get_devices()
        print(f"   Total devices available: {len(all_devices)}")

        # Test device control (if devices exist)
        if devices:
            print("\n🎮 Testing device control simulation...")
            # Try to control the first discovered device
            test_device = devices[0]
            device_id = test_device['id']

            print(f"   Attempting to control: {test_device['name']}")
            result = await agent.control_device(device_id, "status")
            print(f"   Result: {result}")

        # Test device management
        if devices:
            print("\n➕ Testing device management...")
            test_device = devices[0]
            device_id = test_device['id']

            print(f"   Adding device to managed list: {test_device['name']}")
            success = agent.add_managed_device(device_id)
            if success:
                print("   ✅ Device added successfully")

                # Check managed devices
                managed_count = len(agent.managed_devices)
                print(f"   📊 Now managing {managed_count} device(s)")
            else:
                print("   ❌ Failed to add device")

        print("\n➕ Testing manual device addition...")
        print("   Adding Insignia Fire TV at 10.148.80.115")
        success = agent.add_manual_device("10.148.80.115", "streaming_device", "Insignia Fire TV", "Fire TV")
        if success:
            print("   ✅ Manual device added successfully")
            print(f"   📊 Now managing {len(agent.managed_devices)} device(s)")
        else:
            print("   ❌ Failed to add manual device")

        print("\n🎉 Smart device testing complete!")
        print("\n💡 How to use in Alfred:")
        print("   Say: 'scan network for devices' - Discovers devices")
        print("   Say: 'list my smart devices' - Shows discovered devices")
        print("   Say: 'add device [device_id]' - Adds device for control")
        print("   Say: 'turn on [device_name]' - Controls managed devices")

    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_smart_devices())
