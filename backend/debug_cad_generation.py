#!/usr/bin/env python3
"""
Debug Alfred CAD Generation
"""

import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def debug_cad_generation():
    print("🧪 Debugging Alfred CAD Generation")
    print("=" * 60)
    
    try:
        # Import Alfred components
        from ada import AudioLoop
        from project_manager import ProjectManager
        
        # Setup project
        workspace_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        pm = ProjectManager(workspace_root)
        pm.create_project('CAD_Debug_Test')
        pm.switch_project('CAD_Debug_Test')
        print(f"✓ Project ready: {pm.current_project}")
        
        # Create AudioLoop instance
        audio_loop = AudioLoop()
        print("✓ AudioLoop created")
        
        # Test 1: Blender script generation
        print("\n1. Testing Blender script generation...")
        test_prompt = "simple table with 4 legs"
        
        try:
            blender_script = await audio_loop.generate_blender_script_with_ai(test_prompt)
            
            if blender_script:
                print(f"✅ Blender script generated ({len(blender_script)} chars)")
                print(f"Script preview:\n{blender_script[:300]}...")
                
                # Save script to check it
                with open("debug_blender_script.py", "w") as f:
                    f.write(blender_script)
                print("✅ Script saved to debug_blender_script.py")
                
            else:
                print("❌ No Blender script generated")
                return False
                
        except Exception as e:
            print(f"❌ Script generation failed: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Test 2: Blender script execution
        print("\n2. Testing Blender script execution...")
        
        try:
            output_dir = str(pm.get_current_project_path() / "cad")
            os.makedirs(output_dir, exist_ok=True)
            
            stl_path = await audio_loop.execute_blender_script(blender_script, output_dir)
            
            if stl_path and os.path.exists(stl_path):
                stl_size = os.path.getsize(stl_path)
                print(f"✅ STL file created: {os.path.basename(stl_path)} ({stl_size} bytes)")
                
                # Check STL content
                with open(stl_path, "rb") as f:
                    header = f.read(80)
                print(f"STL header: {header.decode('ascii', errors='ignore')}")
                
            else:
                print("❌ No STL file created")
                return False
                
        except Exception as e:
            print(f"❌ Script execution failed: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Test 3: Full CAD generation workflow
        print("\n3. Testing full CAD generation workflow...")
        
        try:
            cad_data = await audio_loop.generate_cad_with_blender(test_prompt, output_dir)
            
            if cad_data and cad_data.get('format') == 'stl':
                print(f"✅ Full workflow successful")
                print(f"Format: {cad_data['format']}")
                print(f"Data size: {len(cad_data.get('data', ''))} chars")
                
            else:
                print(f"❌ Full workflow failed: {cad_data}")
                return False
                
        except Exception as e:
            print(f"❌ Full workflow failed: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        print("\n" + "=" * 60)
        print("🎉 ALFRED CAD GENERATION: WORKING!")
        
        # Clean up
        try:
            os.remove("debug_blender_script.py")
        except:
            pass
        
        return True
        
    except Exception as e:
        print(f"✗ Debug failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(debug_cad_generation())
    sys.exit(0 if success else 1)
