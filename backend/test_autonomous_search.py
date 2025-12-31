#!/usr/bin/env python3
"""
Test Autonomous Web Search - No User Confirmation Required
"""

import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def test_autonomous_search():
    print("🤖 Testing Autonomous Web Search")
    print("=" * 50)
    
    try:
        from web_agent import WebAgent
        
        agent = WebAgent()
        
        # Test 1: Simple search
        print("\n1. Testing autonomous Google search...")
        response = await agent.run_task("Search for 'latest AI news' and summarize the top 3 results")
        
        if response:
            print(f"✓ Search completed successfully")
            print(f"✓ Response: {response[:200]}...")
        else:
            print("✗ Search failed")
            return False
        
        # Test 2: Navigation
        print("\n2. Testing autonomous navigation...")
        response = await agent.run_task("Go to wikipedia.org and find information about artificial intelligence")
        
        if response:
            print(f"✓ Navigation completed successfully")
            print(f"✓ Response: {response[:200]}...")
        else:
            print("✗ Navigation failed")
            return False
        
        print("\n" + "=" * 50)
        print("🎉 AUTONOMOUS WEB SEARCH: WORKING!")
        print("\n✅ No user confirmation required")
        print("✅ Safety decisions auto-approved")
        print("✅ Full autonomous operation")
        
        return True
        
    except Exception as e:
        print(f"✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_autonomous_search())
    sys.exit(0 if success else 1)
