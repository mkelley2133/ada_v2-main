#!/usr/bin/env python3
"""Check the status of API keys and their usage"""

from api_key_manager import APIKeyManager

def main():
    manager = APIKeyManager()
    stats = manager.get_key_stats()

    print("🔑 Alfred API Key Status")
    print("=" * 40)
    print(f"Total Keys: {stats['total_keys']}")
    print(f"Available Keys: {stats['available_keys']}")
    print(f"Failed Keys: {stats['failed_keys']}")
    print()

    # Show service assignments
    if manager.service_assignments:
        print("🎯 Service Assignments:")
        for service, key in manager.service_assignments.items():
            masked_key = key[:20] + "..." if len(key) > 20 else key
            print(f"  {service}: {masked_key}")
        print()

    if stats['usage_counts']:
        print("📊 Key Usage Statistics:")
        for key, count in stats['usage_counts'].items():
            masked_key = key[:20] + "..." if len(key) > 20 else key
            status = "❌ FAILED" if key in manager.failed_keys else "✅ ACTIVE"
            assignment = ""
            for service, assigned_key in manager.service_assignments.items():
                if assigned_key == key:
                    assignment = f" [{service}]"
                    break
            print(f"  {masked_key}: {count} requests {status}{assignment}")
    else:
        print("⚠️  No keys loaded. Please check your .env file.")

    print()
    print("💡 Setup Instructions:")
    print("   1. Your .env file should contain:")
    print("      GEMINI_API_KEY_1=your_first_key")
    print("      GEMINI_API_KEY_2=your_second_key  # Used for CAD generation")
    print()
    print("   2. Get API keys from: https://aistudio.google.com/app/apikey")
    print("   3. Replace 'your_second_api_key_here' with your actual second key")

if __name__ == "__main__":
    main()
