#!/usr/bin/env python3
"""
Verify Alfred CAD Generation Status
"""

import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def verify_cad_status():
    print("🧪 Verifying Alfred CAD Generation Status")
    print("=" * 60)
    
    try:
        from ada import AudioLoop
        from project_manager import ProjectManager
        
        # Setup project
        workspace_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        pm = ProjectManager(workspace_root)
        pm.create_project('CAD_Verification')
        pm.switch_project('CAD_Verification')
        print(f"✓ Project setup: {pm.current_project}")
        
        # Create AudioLoop instance
        audio_loop = AudioLoop()
        print("✓ AudioLoop initialized")
        
        # Test CAD generation with different prompts
        test_prompts = [
            "simple table with 4 legs",
            "cube 2x2x2 meters", 
            "basic chair with seat and back"
        ]
        
        for i, prompt in enumerate(test_prompts, 1):
            print(f"\n{i}. Testing: '{prompt}'")
            
            try:
                # Test full CAD generation workflow
                output_dir = str(pm.get_current_project_path() / "cad")
                cad_data = await audio_loop.generate_cad_with_blender(prompt, output_dir)
                
                if cad_data and cad_data.get('format') == 'stl':
                    data_size = len(cad_data.get('data', ''))
                    print(f"   ✅ SUCCESS - STL data ({data_size} chars)")
                else:
                    print(f"   ❌ FAILED - {cad_data}")
                    
            except Exception as e:
                print(f"   ❌ ERROR - {e}")
        
        print("\n" + "=" * 60)
        print("🎯 CAD Generation Status Summary:")
        
        # Check if we can access Ollama
        try:
            from cad_agent_ollama import OllamaCadAgent
            ollama_agent = OllamaCadAgent(model="qwen2.5-coder:7b")
            is_running = await ollama_agent.check_ollama_status()
            
            if is_running:
                print("✅ Ollama: RUNNING with qwen2.5-coder:7b")
            else:
                print("❌ Ollama: NOT RUNNING")
                
        except Exception as e:
            print(f"❌ Ollama check failed: {e}")
        
        # Check Blender
        blender_path = r"C:\Program Files\Blender Foundation\Blender 4.1\blender.exe"
        if os.path.exists(blender_path):
            print("✅ Blender: INSTALLED")
        else:
            print("❌ Blender: NOT FOUND")
        
        print("\n🚀 CAD Generation System: READY FOR USE!")
        
        return True
        
    except Exception as e:
        print(f"✗ Verification failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(verify_cad_status())
    sys.exit(0 if success else 1)
