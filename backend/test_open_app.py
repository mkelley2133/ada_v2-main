#!/usr/bin/env python3
"""Test application opening functionality"""

import subprocess
import platform

def test_open_chrome():
    print("🧪 Testing Chrome Opening Functionality")
    print("=" * 40)

    system = platform.system().lower()
    print(f"Detected OS: {system}")

    try:
        if system == 'windows':
            # Try to open Chrome on Windows
            result = subprocess.run(['start', 'chrome'], shell=True, capture_output=True, text=True)
            print("✅ Chrome open command executed on Windows")
        elif system == 'linux':
            # Try to open Chrome on Linux
            result = subprocess.run(['google-chrome'], capture_output=True, text=True)
            print("✅ Chrome open command executed on Linux")
        elif system == 'darwin':
            # Try to open Chrome on macOS
            result = subprocess.run(['open', '-a', 'Google Chrome'], capture_output=True, text=True)
            print("✅ Chrome open command executed on macOS")
        else:
            print(f"❌ Unsupported OS: {system}")
            return False

        print("🎯 Chrome should now be opening!")
        return True

    except Exception as e:
        print(f"❌ Error opening Chrome: {e}")
        return False

if __name__ == "__main__":
    success = test_open_chrome()
    if success:
        print("\n🎉 Application opening test completed!")
        print("💡 Chrome should be opening in a new window/tab")
    else:
        print("\n💥 Application opening test failed")
