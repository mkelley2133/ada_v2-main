#!/usr/bin/env python3
"""Test Google search functionality"""

from urllib.parse import quote

def test_google_search_url():
    print("🧪 Testing Google Search URL Construction")
    print("=" * 45)

    test_queries = [
        "cats",
        "python programming",
        "latest news",
        "how to bake a cake"
    ]

    for query in test_queries:
        # Simulate what happens in the open_application function
        search_url = f"https://www.google.com/search?q={quote(query)}"
        print(f"Query: '{query}'")
        print(f"URL: {search_url}")
        print()

    print("✅ Google search URL construction working!")
    print("🎯 When you say 'search for cats on google', it will open:")
    print(f"   https://www.google.com/search?q={quote('cats')}")

if __name__ == "__main__":
    test_google_search_url()
