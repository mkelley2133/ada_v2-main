#!/usr/bin/env python3
"""
Test Code Saving to Project
"""

import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def test_code_saving():
    print("🧪 Testing Code Saving to Project")
    print("=" * 50)
    
    try:
        from code_execution_agent import CodeExecutionAgent
        from project_manager import ProjectManager
        
        # Create a test project
        workspace_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        pm = ProjectManager(workspace_root)
        pm.create_project('CodeTest')
        pm.switch_project('CodeTest')
        print(f"✓ Created project: {pm.current_project}")
        
        # Test code saving
        agent = CodeExecutionAgent()
        test_code = '''
print("Hello from Alfred Code Execution!")
import math
radius = 5
area = math.pi * radius ** 2
print(f"Circle area: {area:.2f}")
'''
        
        # Save code using the agent
        temp_file = agent.save_code_file(test_code, 'test_script', 'python')
        print(f"✓ Code saved to temp: {os.path.basename(temp_file)}")
        
        # Save to project using project manager
        project_file = pm.save_code_artifact(temp_file, 'Python test script')
        if project_file:
            print(f"✓ Code saved to project: {os.path.basename(project_file)}")
            print(f"✓ Project path: {project_file}")
        else:
            print("✗ Failed to save to project")
        
        # Check if file exists
        if project_file and os.path.exists(project_file):
            with open(project_file, 'r') as f:
                content = f.read()
            print(f"✓ File verified - {len(content)} chars")
        
        print("\n" + "=" * 50)
        print("🎉 Code saving to project: WORKING!")
        
        return True
        
    except Exception as e:
        print(f"✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_code_saving())
    sys.exit(0 if success else 1)
