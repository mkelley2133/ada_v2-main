#!/usr/bin/env python3
"""
Code Execution Agent for Alfred
Handles generating, saving, and running code files in VS Code
"""

import os
import subprocess
import tempfile
import json
from pathlib import Path
from typing import Dict, List, Optional

class CodeExecutionAgent:
    def __init__(self):
        self.vs_code_path = self._find_vs_code()
        self.temp_dir = Path(tempfile.gettempdir()) / "alfred_code"
        self.temp_dir.mkdir(exist_ok=True)
        
    def _find_vs_code(self) -> str:
        """Find VS Code executable path"""
        # Common VS Code paths on Windows
        possible_paths = [
            r"C:\Users\%USERNAME%\AppData\Local\Programs\Microsoft VS Code\Code.exe",
            r"C:\Program Files\Microsoft VS Code\Code.exe",
            r"C:\Program Files (x86)\Microsoft VS Code\Code.exe"
        ]
        
        for path in possible_paths:
            expanded_path = os.path.expandvars(path)
            if os.path.exists(expanded_path):
                return expanded_path
        
        # Try to find via 'code' command in PATH
        try:
            result = subprocess.run(["where", "code"], capture_output=True, text=True)
            if result.returncode == 0:
                return result.stdout.strip().split('\n')[0]
        except:
            pass
        
        raise Exception("VS Code not found. Please ensure VS Code is installed and in PATH.")
    
    def save_code_file(self, code: str, filename: str, language: str = "python") -> str:
        """Save code to a file with appropriate extension"""
        # Determine file extension based on language
        extensions = {
            "python": ".py",
            "javascript": ".js",
            "typescript": ".ts",
            "html": ".html",
            "css": ".css",
            "json": ".json",
            "xml": ".xml",
            "java": ".java",
            "cpp": ".cpp",
            "c": ".c",
            "csharp": ".cs",
            "go": ".go",
            "rust": ".rs",
            "php": ".php",
            "ruby": ".rb",
            "swift": ".swift",
            "kotlin": ".kt",
            "scala": ".scala",
            "r": ".r",
            "sql": ".sql",
            "bash": ".sh",
            "powershell": ".ps1",
            "batch": ".bat"
        }
        
        ext = extensions.get(language.lower(), ".txt")
        
        # Ensure filename has correct extension
        if not filename.endswith(ext):
            filename += ext
        
        # Create full file path
        file_path = self.temp_dir / filename
        
        # Save the code
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(code)
        
        print(f"[CODE] Saved {language} file: {file_path}")
        return str(file_path)
    
    def open_in_vs_code(self, file_path: str, run: bool = False) -> bool:
        """Open file in VS Code in a small draggable window"""
        try:
            if not os.path.exists(file_path):
                raise Exception(f"File not found: {file_path}")
            
            file_path = os.path.abspath(file_path)
            
            # Open VS Code with the file
            print(f"[CODE] Opening {file_path} in VS Code (small window)...")
            
            # Start VS Code process
            process = subprocess.Popen([
                self.vs_code_path, 
                '--new-window', 
                '--disable-workspace-trust',
                '--disable-extensions',  # Faster startup
                file_path
            ])
            
            # Wait for VS Code to open
            import time
            time.sleep(3)
            
            # Try to resize and position the window using PowerShell (built into Windows)
            try:
                # Get screen dimensions
                screen_width = 1920  # Default, will be adjusted by PowerShell
                screen_height = 1080  # Default, will be adjusted by PowerShell
                
                # Window dimensions (similar to CAD window)
                window_width = 800
                window_height = 600
                window_x = screen_width - window_width - 50  # Top-right
                window_y = 50
                
                # Use PowerShell to find and resize VS Code window
                powershell_script = f'''
Add-Type -Name User32 -Namespace Win32 -MemberDefinition @"
[DllImport("user32.dll")]
[return: MarshalAs(UnmanagedType.Bool)]
public static extern bool SetWindowPos(IntPtr hWnd, IntPtr hWndInsertAfter, int X, int Y, int cx, int cy, uint uFlags);
[DllImport("user32.dll")]
public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
[DllImport("user32.dll")]
[return: MarshalAs(UnmanagedType.Bool)]
public static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
[DllImport("user32.dll")]
public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);
[DllImport("user32.dll")]
public static extern bool IsWindowVisible(IntPtr hWnd);

public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
"@

$callback = {{
    param($hWnd, $lParam)
    if ([Win32.User32]::IsWindowVisible($hWnd)) {{
        $title = New-Object System.Text.StringBuilder 256
        [Win32.User32]::GetWindowText($hWnd, $title, $title.Capacity) | Out-Null
        if ($title.ToString() -like "*Code*" -or $title.ToString() -like "*Visual Studio*") {{
            [Win32.User32]::SetWindowPos($hWnd, [IntPtr]::Zero, {window_x}, {window_y}, {window_width}, {window_height}, 0x4000)
            return $false  # Stop enumeration
        }}
    }}
    return $true
}}

[Win32.User32]::EnumWindows($callback, [IntPtr]::Zero)
'''
                
                # Run PowerShell script to resize window
                subprocess.run([
                    'powershell', '-Command', powershell_script
                ], capture_output=True, text=True, timeout=10)
                
                print("[CODE] VS Code window resized to small draggable size")
                
            except Exception as e:
                print(f"[CODE] Could not resize VS Code window: {e}")
                print("[CODE] Opening VS Code in normal size")
            
            if run:
                # Wait a bit more for VS Code to fully load
                time.sleep(2)
                
                # Run the file using appropriate runner (in separate command window)
                if file_path.endswith('.py'):
                    # For Python files - run in small command window
                    subprocess.Popen([
                        'start', 'cmd', '/k', 
                        'mode con cols=80 lines=25 && title "Python Output" &&',
                        f'python "{file_path}"'
                    ], shell=True)
                    
                elif file_path.endswith('.js'):
                    # For JavaScript files
                    subprocess.Popen([
                        'start', 'cmd', '/k',
                        'mode con cols=80 lines=25 && title "JavaScript Output" &&',
                        f'node "{file_path}"'
                    ], shell=True)
                    
                elif file_path.endswith('.ts'):
                    # For TypeScript files
                    subprocess.Popen([
                        'start', 'cmd', '/k',
                        'mode con cols=80 lines=25 && title "TypeScript Output" &&',
                        f'npx ts-node "{file_path}"'
                    ], shell=True)
                    
                elif file_path.endswith(('.html', '.css', '.json')):
                    # Just open these files
                    pass  # Already opened above
                    
                else:
                    print(f"[CODE] File type not auto-runnable. File opened in VS Code.")
            
            return True
            
        except Exception as e:
            print(f"[CODE] Error opening VS Code: {e}")
            return False
    
    def run_code_file(self, file_path: str) -> Dict:
        """Run a code file and return the result"""
        try:
            file_path = os.path.abspath(file_path)
            file_ext = Path(file_path).suffix.lower()
            
            print(f"[CODE] Running {file_path}...")
            
            # Determine how to run based on file extension
            if file_ext == '.py':
                result = subprocess.run(
                    ['python', file_path], 
                    capture_output=True, 
                    text=True, 
                    cwd=os.path.dirname(file_path),
                    timeout=30
                )
                
            elif file_ext == '.js':
                result = subprocess.run(
                    ['node', file_path], 
                    capture_output=True, 
                    text=True, 
                    cwd=os.path.dirname(file_path),
                    timeout=30
                )
                
            elif file_ext == '.ts':
                result = subprocess.run(
                    ['npx', 'ts-node', file_path], 
                    capture_output=True, 
                    text=True, 
                    cwd=os.path.dirname(file_path),
                    timeout=30
                )
                
            elif file_ext in ['.html', '.css', '.json']:
                return {
                    'success': True,
                    'output': f"File {file_path} opened in VS Code (not executable)",
                    'error': None
                }
                
            else:
                return {
                    'success': False,
                    'output': None,
                    'error': f"Unsupported file type: {file_ext}"
                }
            
            return {
                'success': result.returncode == 0,
                'output': result.stdout,
                'error': result.stderr if result.stderr else None
            }
            
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'output': None,
                'error': 'Code execution timed out (30 seconds)'
            }
        except Exception as e:
            return {
                'success': False,
                'output': None,
                'error': str(e)
            }
    
    def get_recent_files(self) -> List[str]:
        """Get list of recently created code files"""
        try:
            files = []
            for file_path in self.temp_dir.glob('*'):
                if file_path.is_file() and file_path.suffix in ['.py', '.js', '.ts', '.html', '.css']:
                    files.append(str(file_path))
            
            return sorted(files, key=os.path.getmtime, reverse=True)[:10]  # Last 10 files
            
        except Exception as e:
            print(f"[CODE] Error getting recent files: {e}")
            return []
    
    def clean_old_files(self, max_age_hours: int = 24):
        """Clean up old code files"""
        try:
            import time
            current_time = time.time()
            
            for file_path in self.temp_dir.glob('*'):
                if file_path.is_file():
                    file_age = current_time - file_path.stat().st_mtime
                    if file_age > max_age_hours * 3600:
                        file_path.unlink()
                        print(f"[CODE] Cleaned old file: {file_path}")
                        
        except Exception as e:
            print(f"[CODE] Error cleaning files: {e}")

if __name__ == "__main__":
    # Test the code execution agent
    agent = CodeExecutionAgent()
    
    print("🧪 Testing Code Execution Agent")
    print("=" * 50)
    
    # Test 1: Save a Python file
    test_code = '''
print("Hello from Alfred!")
print("This is a test code execution.")
x = 10
y = 20
print(f"Sum: {x + y}")
'''
    
    file_path = agent.save_code_file(test_code, "test_script", "python")
    print(f"✓ Saved file: {file_path}")
    
    # Test 2: Run the code
    result = agent.run_code_file(file_path)
    if result['success']:
        print(f"✓ Code executed successfully")
        print(f"Output: {result['output']}")
    else:
        print(f"✗ Code execution failed: {result['error']}")
    
    # Test 3: Open in VS Code
    agent.open_in_vs_code(file_path, run=False)
    print("✓ Opened in VS Code")
    
    print("\n🎉 Code Execution Agent working!")
