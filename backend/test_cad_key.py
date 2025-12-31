#!/usr/bin/env python3
"""Test CAD key assignment"""

from api_key_manager import get_api_key

def test_cad_key():
    print("🧪 Testing CAD Key Assignment")
    print("=" * 30)

    # Test getting key for CAD service
    cad_key = get_api_key("cad_agent")
    voice_key = get_api_key("voice_chat")

    print(f"CAD Service Key: {cad_key[:20] + '...' if cad_key else 'None'}")
    print(f"Voice Service Key: {voice_key[:20] + '...' if voice_key else 'None'}")

    if cad_key and voice_key:
        if cad_key != voice_key:
            print("✅ SUCCESS: CAD and Voice services use different keys!")
        else:
            print("ℹ️  INFO: Using same key for both services (only 1 valid key available)")
    else:
        print("❌ ERROR: Missing keys. Please check your .env file")

if __name__ == "__main__":
    test_cad_key()
