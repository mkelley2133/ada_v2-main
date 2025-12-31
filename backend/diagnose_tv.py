#!/usr/bin/env python3
"""Diagnose TV connectivity issues"""

import socket
import subprocess
import platform
import asyncio

def get_local_ip():
    """Get local IP address"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except:
        return "Unable to determine"

def test_ping(ip):
    """Test ping to IP"""
    try:
        if platform.system() == "Windows":
            result = subprocess.run(['ping', '-n', '1', '-w', '1000', ip],
                                  capture_output=True, text=True, timeout=2)
        else:
            result = subprocess.run(['ping', '-c', '1', '-W', '1', ip],
                                  capture_output=True, text=True, timeout=2)
        return result.returncode == 0
    except:
        return False

async def test_port(ip, port):
    """Test TCP connection to port"""
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(ip, port), timeout=2.0)
        writer.close()
        await writer.wait_closed()
        return True
    except:
        return False

async def diagnose_tv():
    print("🔍 TV Connectivity Diagnosis")
    print("=" * 40)

    # Get network info
    local_ip = get_local_ip()
    print(f"📍 Your computer's IP: {local_ip}")
    print(f"🌐 Your network: {'.'.join(local_ip.split('.')[:3])}.x")
    print()

    # Test different possible TV IPs
    possible_ips = [
        "10.148.80.115",    # Original IP
        "192.168.1.115",    # Common home network
        "192.168.0.115",    # Common home network
        "10.0.0.115",       # Common network
        "172.16.0.115",     # Common network
    ]

    print("🔎 Testing possible TV IPs:")
    print("-" * 30)

    for ip in possible_ips:
        print(f"\n📺 Testing {ip}:")

        # Test ping
        ping_ok = test_ping(ip)
        print(f"   Ping: {'✅' if ping_ok else '❌'}")

        if ping_ok:
            # Test ADB port
            port_ok = await test_port(ip, 5555)
            print(f"   ADB Port (5555): {'✅' if port_ok else '❌'}")

            if port_ok:
                print(f"   🎉 TV FOUND at {ip}!")
                print("   ADB debugging appears to be enabled!")
                return ip

    print("\n❌ No TVs found on tested IPs")
    print("\n🔧 Troubleshooting steps:")
    print("1. Check TV Settings → My Fire TV → About → Network")
    print("2. Note the exact IP address shown on TV")
    print("3. Enable ADB: Settings → My Fire TV → Developer Options → ADB Debugging")
    print("4. Make sure TV and computer are on the same WiFi network")
    print("5. Try restarting both TV and computer")
    print("6. Check if TV IP changed (common after router reboot)")

    return None

if __name__ == "__main__":
    found_ip = asyncio.run(diagnose_tv())
    if found_ip:
        print(f"\n🎯 Use this IP in Alfred: {found_ip}")
    else:
        print("\n💡 Run this script again after checking TV settings")
