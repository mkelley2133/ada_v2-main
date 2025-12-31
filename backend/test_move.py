#!/usr/bin/env python3
"""Test file/folder moving functionality"""

import asyncio
import tempfile
import os
from pathlib import Path

async def test_move():
    print("🧪 Testing File/Folder Move Functionality")
    print("=" * 45)

    # Create a temporary directory for testing
    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"Using temp directory: {temp_dir}")

        # Create test files and folders
        test_file = os.path.join(temp_dir, "test_file.txt")
        test_folder = os.path.join(temp_dir, "test_folder")
        dest_folder = os.path.join(temp_dir, "destination")

        # Create test content
        with open(test_file, 'w') as f:
            f.write("This is a test file")

        os.makedirs(test_folder)
        with open(os.path.join(test_folder, "nested_file.txt"), 'w') as f:
            f.write("Nested file content")

        os.makedirs(dest_folder)

        # Test moving file
        dest_file = os.path.join(dest_folder, "moved_file.txt")
        print(f"Testing file move: {test_file} -> {dest_file}")

        import shutil
        try:
            shutil.move(test_file, dest_file)
            if os.path.exists(dest_file) and not os.path.exists(test_file):
                print("✅ File move successful")
            else:
                print("❌ File move failed")
        except Exception as e:
            print(f"❌ File move error: {e}")

        # Test moving folder
        dest_folder_moved = os.path.join(dest_folder, "moved_folder")
        print(f"Testing folder move: {test_folder} -> {dest_folder_moved}")

        try:
            shutil.move(test_folder, dest_folder_moved)
            if os.path.exists(dest_folder_moved) and not os.path.exists(test_folder):
                print("✅ Folder move successful")
            else:
                print("❌ Folder move failed")
        except Exception as e:
            print(f"❌ Folder move error: {e}")

        print("\n📁 Final directory structure:")
        for root, dirs, files in os.walk(temp_dir):
            level = root.replace(temp_dir, '').count(os.sep)
            indent = ' ' * 2 * level
            print(f"{indent}{os.path.basename(root)}/")
            subindent = ' ' * 2 * (level + 1)
            for file in files:
                print(f"{subindent}{file}")

if __name__ == "__main__":
    asyncio.run(test_move())
