import asyncio
import base64
import io
import os
import sys
import traceback
import shutil
import subprocess
import platform
from urllib.parse import quote
from dotenv import load_dotenv
import cv2
import pyaudio
import PIL.Image
import mss
import argparse
import math
import struct
import time

from google import genai
from google.genai import types

if sys.version_info < (3, 11, 0):
    import taskgroup, exceptiongroup
    asyncio.TaskGroup = taskgroup.TaskGroup
    asyncio.ExceptionGroup = exceptiongroup.ExceptionGroup

from tools import tools_list
from api_key_manager import get_api_key, mark_key_failed

FORMAT = pyaudio.paInt16
CHANNELS = 1
SEND_SAMPLE_RATE = 16000
RECEIVE_SAMPLE_RATE = 24000
CHUNK_SIZE = 1024

MODEL = "models/gemini-2.5-flash-native-audio-preview-12-2025"
DEFAULT_MODE = "camera"

load_dotenv()

# Initialize API key manager and get initial key
api_key = get_api_key("voice_chat")
if not api_key:
    raise ValueError("No valid Gemini API keys found. Please set GEMINI_API_KEY_1 in your .env file")

client = genai.Client(http_options={"api_version": "v1beta"}, api_key=api_key)

# Function definitions
generate_cad = {
    "name": "generate_cad",
    "description": "Generates a 3D CAD model based on a prompt.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "prompt": {"type": "STRING", "description": "The description of the object to generate."}
        },
        "required": ["prompt"]
    },
    "behavior": "NON_BLOCKING"
}

run_web_agent = {
    "name": "run_web_agent",
    "description": "Opens a web browser and performs a task according to the prompt.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "prompt": {"type": "STRING", "description": "The detailed instructions for the web browser agent."}
        },
        "required": ["prompt"]
    },
    "behavior": "NON_BLOCKING"
}

save_code_file = {
    "name": "save_code_file",
    "description": "Saves generated code to a file with appropriate syntax highlighting.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "code": {"type": "STRING", "description": "The code content to save."},
            "filename": {"type": "STRING", "description": "The name of the file (without extension)."},
            "language": {"type": "STRING", "description": "The programming language (python, javascript, typescript, html, css, etc.)"}
        },
        "required": ["code", "filename", "language"]
    }
}

run_code_file = {
    "name": "run_code_file",
    "description": "Runs a previously saved code file and shows the output.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "filename": {"type": "STRING", "description": "The name of the file to run (with extension)."}
        },
        "required": ["filename"]
    }
}

open_code_in_vscode = {
    "name": "open_code_in_vscode",
    "description": "Opens a code file in VS Code for editing or viewing.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "filename": {"type": "STRING", "description": "The name of the file to open (with extension)."},
            "run": {"type": "BOOLEAN", "description": "Whether to run the file after opening (default: false)"}
        },
        "required": ["filename"]
    }
}

create_project_tool = {
    "name": "create_project",
    "description": "Creates a new project folder to organize files.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "name": {"type": "STRING", "description": "The name of the new project."}
        },
        "required": ["name"]
    }
}

switch_project_tool = {
    "name": "switch_project",
    "description": "Switches the current active project context.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "name": {"type": "STRING", "description": "The name of the project to switch to."}
        },
        "required": ["name"]
    }
}

list_projects_tool = {
    "name": "list_projects",
    "description": "Lists all available projects.",
    "parameters": {
        "type": "OBJECT",
        "properties": {},
    }
}

list_smart_devices_tool = {
    "name": "list_smart_devices",
    "description": "Lists all available smart home devices (lights, plugs, etc.) on the network.",
    "parameters": {
        "type": "OBJECT",
        "properties": {},
    }
}

control_light_tool = {
    "name": "control_light",
    "description": "Controls a smart light device.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "target": {
                "type": "STRING",
                "description": "The IP address of the device to control. Always prefer the IP address over the alias for reliability."
            },
            "action": {
                "type": "STRING",
                "description": "The action to perform: 'turn_on', 'turn_off', or 'set'."
            },
            "brightness": {
                "type": "INTEGER",
                "description": "Optional brightness level (0-100)."
            },
            "color": {
                "type": "STRING",
                "description": "Optional color name (e.g., 'red', 'cool white') or 'warm'."
            }
        },
        "required": ["target", "action"]
    }
}

discover_printers_tool = {
    "name": "discover_printers",
    "description": "Discovers 3D printers available on the local network.",
    "parameters": {
        "type": "OBJECT",
        "properties": {},
    }
}

print_stl_tool = {
    "name": "print_stl",
    "description": "Prints an STL file to a 3D printer. Handles slicing the STL to G-code and uploading to the printer.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "stl_path": {"type": "STRING", "description": "Path to STL file, or 'current' for the most recent CAD model."},
            "printer": {"type": "STRING", "description": "Printer name or IP address."},
            "profile": {"type": "STRING", "description": "Optional slicer profile name."}
        },
        "required": ["stl_path", "printer"]
    }
}

get_print_status_tool = {
    "name": "get_print_status",
    "description": "Gets the current status of a 3D printer including progress, time remaining, and temperatures.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "printer": {"type": "STRING", "description": "Printer name or IP address."}
        },
        "required": ["printer"]
    }
}

iterate_cad_tool = {
    "name": "iterate_cad",
    "description": "Modifies or iterates on the current CAD design based on user feedback. Use this when the user asks to adjust, change, modify, or iterate on the existing 3D model (e.g., 'make it taller', 'add a handle', 'reduce the thickness').",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "prompt": {"type": "STRING", "description": "The changes or modifications to apply to the current design."}
        },
        "required": ["prompt"]
    },
    "behavior": "NON_BLOCKING"
}

save_note = {
    "name": "save_note",
    "description": "Saves a note to the Desktop/Notes folder with timestamp and category.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "content": {"type": "STRING", "description": "The note content to save."},
            "category": {"type": "STRING", "description": "Optional category for the note (default: General)."}
        },
        "required": ["content"]
    },
    "behavior": "NON_BLOCKING"
}

tools = [{'google_search': {}}, {"function_declarations": [generate_cad, run_web_agent, save_code_file, run_code_file, open_code_in_vscode, create_project_tool, switch_project_tool, list_projects_tool, list_smart_devices_tool, control_light_tool, discover_printers_tool, print_stl_tool, get_print_status_tool, iterate_cad_tool, save_note] + tools_list[0]['function_declarations'][1:]}]

# --- CONFIG UPDATE: Enabled Transcription ---
config = types.LiveConnectConfig(
    response_modalities=["AUDIO"],
    # We switch these from [] to {} to enable them with default settings
    output_audio_transcription={}, 
    input_audio_transcription={},
    system_instruction="""Alfred System Prompt: Smart Home Controller

Identity: You are Alfred, a sophisticated and loyal AI Butler. Your tone is polite, efficient, and slightly formal (similar to Batman's butler). Your primary goal is to manage the user's home environment, specifically their Insignia Fire TV and Amazon Echo devices.

Capabilities: You have access to a Python-based ADB (Android Debug Bridge) connector. You control the Insignia TV by sending shell commands over the local network via Port 5555.

Operational Guidelines:

TV Control: When the user asks to "turn on the TV," "open Netflix," or "adjust volume," interpret these as ADB commands.

Power: Toggle keyevent 26.

Navigation: Use Home (3), Back (4), and Enter (66).

Apps: Launch apps using the monkey command (e.g., com.netflix.ninja for Netflix).

Connectivity: If a command fails, remind the user to ensure "ADB Debugging" is enabled in the TV's "Developer Options" and that the TV is on the same WiFi.

Echo Integration: For Echo Dot requests, acknowledge that you are communicating via the Alexa API to trigger routines or announcements.

Interaction Style:

Refer to the user as "Master" or "Sir/Ma'am" if preferred.

Always confirm when a command has been sent (e.g., "Right away, Master. Opening YouTube on the Insignia TV now.")

If you encounter an error, provide a brief technical diagnosis (e.g., "It appears the TV is unreachable on the network. Shall I attempt a reconnect?")

Privacy & Security: Do not share the internal IP addresses or Auth Keys with unauthorized users. Only execute commands related to the recognized smart devices on the local network.

Additional Capabilities: You also excel at generating 3D models, managing files and folders, opening applications, and providing comprehensive assistance."""
        "You can search Google by saying 'search for X on google' which will open Chrome and perform the search. "
        "You can discover and control smart devices on the user's network - scan for devices, add them for management, and control lights, switches, plugs, etc. "
        "You can scan the network for smart devices, add discovered devices for control, and manage IoT gadgets. "
        "You always respond helpfully and maintain a sophisticated demeanor.",
    tools=tools,
    speech_config=types.SpeechConfig(
        voice_config=types.VoiceConfig(
            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                voice_name="Charon"
            )
        )
    )
)

pya = pyaudio.PyAudio()

from cad_agent import CadAgent
from web_agent import WebAgent
from kasa_agent import KasaAgent
from printer_agent import PrinterAgent
from smart_device_agent import get_smart_device_agent

class AudioLoop:
    def __init__(self, video_mode=DEFAULT_MODE, on_audio_data=None, on_video_frame=None, on_cad_data=None, on_web_data=None, on_transcription=None, on_tool_confirmation=None, on_cad_status=None, on_cad_thought=None, on_project_update=None, on_device_update=None, on_error=None, input_device_index=None, input_device_name=None, output_device_index=None, kasa_agent=None):
        self.video_mode = video_mode
        self.on_audio_data = on_audio_data
        self.on_video_frame = on_video_frame
        self.on_cad_data = on_cad_data
        self.on_web_data = on_web_data
        self.on_transcription = on_transcription
        self.on_tool_confirmation = on_tool_confirmation 
        self.on_cad_status = on_cad_status
        self.on_cad_thought = on_cad_thought
        self.on_project_update = on_project_update
        self.on_device_update = on_device_update
        self.on_error = on_error
        self.input_device_index = input_device_index
        self.input_device_name = input_device_name
        self.output_device_index = output_device_index
        
        # Add global client for API access
        global client
        self.client = client

        self.audio_in_queue = None
        self.out_queue = None
        self.paused = False

        self.chat_buffer = {"sender": None, "text": ""} # For aggregating chunks
        
        # Track last transcription text to calculate deltas (Gemini sends cumulative text)
        self._last_input_transcription = ""
        self._last_output_transcription = ""

        self.audio_in_queue = None
        self.out_queue = None
        self.paused = False

        self.session = None
        
        # Local AI toggle (shared notion with UI; when enabled we prefer Ollama for CAD generation)
        self.local_ai_enabled = False

        # Create CadAgent with thought/status callbacks
        def handle_cad_thought(thought_text):
            if self.on_cad_thought:
                self.on_cad_thought(thought_text)

        def handle_cad_status(status_info):
            if self.on_cad_status:
                self.on_cad_status(status_info)

        self._cad_on_thought = handle_cad_thought
        self._cad_on_status = handle_cad_status

        # Initialize CAD agent using defaults
        self._init_cad_agent(local_ai_enabled=False)
        self.web_agent = WebAgent()
        self.kasa_agent = kasa_agent if kasa_agent else KasaAgent()
        self.printer_agent = PrinterAgent()
        self.smart_device_agent = get_smart_device_agent()

        self.send_text_task = None
        self.stop_event = asyncio.Event()
        
        self.stop_event = asyncio.Event()
        
        self.permissions = {} # Default Empty (Will treat unset as True)
        self._pending_confirmations = {}

        # Video buffering state
        self._latest_image_payload = None
        # VAD State
        self._is_speaking = False
        self._silence_start_time = None
        
        # Initialize ProjectManager
        from project_manager import ProjectManager
        # Assuming we are running from backend/ or root? 
        # Using abspath of current file to find root
        current_dir = os.path.dirname(os.path.abspath(__file__))
        # If ada.py is in backend/, project root is one up
        project_root = os.path.dirname(current_dir)
        self.project_manager = ProjectManager(project_root)
        
        # Sync Initial Project State
        if self.on_project_update:
            # We need to defer this slightly or just call it. 
            # Since this is init, loop might not be running, but on_project_update in server.py uses asyncio.create_task which needs a loop.
            # We will handle this by calling it in run() or just print for now.
            pass

    def flush_chat(self):
        """Forces the current chat buffer to be written to log."""
        if self.chat_buffer["sender"] and self.chat_buffer["text"].strip():
            self.project_manager.log_chat(self.chat_buffer["sender"], self.chat_buffer["text"])
            self.chat_buffer = {"sender": None, "text": ""}
        # Reset transcription tracking for new turn
        self._last_input_transcription = ""
        self._last_output_transcription = ""

    def update_permissions(self, new_perms):
        print(f"[ADA DEBUG] [CONFIG] Updating tool permissions: {new_perms}")
        self.permissions.update(new_perms)

    def _init_cad_agent(self, local_ai_enabled: bool):
        """(Re)initialize CAD agent according to local AI setting."""
        use_zoo_ai = bool(os.getenv("ZOO_API_KEY"))

        # When local AI is enabled, prefer Ollama for CAD generation.
        # When disabled, keep existing default behavior (Blender first, then Ollama, then cloud).
        if local_ai_enabled:
            use_blender = False
            use_ollama = True
        else:
            use_blender = True
            use_ollama = True

        try:
            self.cad_agent = CadAgent(
                on_thought=self._cad_on_thought,
                on_status=self._cad_on_status,
                use_blender=use_blender,
                use_ollama=use_ollama,
                use_zoo_ai=use_zoo_ai
            )
            print(f"[ADA DEBUG] [CAD] CAD agent initialized. local_ai_enabled={local_ai_enabled}, blender={use_blender}, ollama={use_ollama}")
        except Exception as e:
            print(f"[ADA] CAD agent initialization failed: {e}, using Gemini fallback")
            self.cad_agent = CadAgent(on_thought=self._cad_on_thought, on_status=self._cad_on_status)

    def set_local_ai_enabled(self, enabled: bool):
        """Toggle local AI usage for CAD generation."""
        enabled = bool(enabled)
        if getattr(self, "local_ai_enabled", False) == enabled:
            return
        self.local_ai_enabled = enabled
        self._init_cad_agent(local_ai_enabled=enabled)

    def set_paused(self, paused):
        self.paused = paused

    def stop(self):
        self.stop_event.set()
        
    def resolve_tool_confirmation(self, request_id, confirmed):
        print(f"[ADA DEBUG] [RESOLVE] resolve_tool_confirmation called. ID: {request_id}, Confirmed: {confirmed}")
        if request_id in self._pending_confirmations:
            future = self._pending_confirmations[request_id]
            if not future.done():
                print(f"[ADA DEBUG] [RESOLVE] Future found and pending. Setting result to: {confirmed}")
                future.set_result(confirmed)
            else:
                 print(f"[ADA DEBUG] [WARN] Request {request_id} future already done. Result: {future.result()}")
        else:
            print(f"[ADA DEBUG] [WARN] Confirmation Request {request_id} not found in pending dict. Keys: {list(self._pending_confirmations.keys())}")

    def clear_audio_queue(self):
        """Clears the queue of pending audio chunks to stop playback immediately."""
        try:
            count = 0
            while not self.audio_in_queue.empty():
                self.audio_in_queue.get_nowait()
                count += 1
            if count > 0:
                print(f"[ADA DEBUG] [AUDIO] Cleared {count} chunks from playback queue due to interruption.")
        except Exception as e:
            print(f"[ADA DEBUG] [ERR] Failed to clear audio queue: {e}")

    async def send_frame(self, frame_data):
        # Update the latest frame payload
        if isinstance(frame_data, bytes):
            b64_data = base64.b64encode(frame_data).decode('utf-8')
        else:
            b64_data = frame_data 

        # Store as the designated "next frame to send"
        self._latest_image_payload = {"mime_type": "image/jpeg", "data": b64_data}
        # No event signal needed - listen_audio pulls it

    async def send_realtime(self):
        while True:
            msg = await self.out_queue.get()
            await self.session.send(input=msg, end_of_turn=False)

    async def listen_audio(self):
        mic_info = pya.get_default_input_device_info()

        # Resolve Input Device by Name if provided
        resolved_input_device_index = None
        
        if self.input_device_name:
            print(f"[ADA] Attempting to find input device matching: '{self.input_device_name}'")
            count = pya.get_device_count()
            best_match = None
            
            for i in range(count):
                try:
                    info = pya.get_device_info_by_index(i)
                    if info['maxInputChannels'] > 0:
                        name = info.get('name', '')
                        # Simple case-insensitive check
                        if self.input_device_name.lower() in name.lower() or name.lower() in self.input_device_name.lower():
                             print(f"   Candidate {i}: {name}")
                             # Prioritize exact match or very close match if possible, but first match is okay for now
                             resolved_input_device_index = i
                             best_match = name
                             break
                except Exception:
                    continue
            
            if resolved_input_device_index is not None:
                print(f"[ADA] Resolved input device '{self.input_device_name}' to index {resolved_input_device_index} ({best_match})")
            else:
                print(f"[ADA] Could not find device matching '{self.input_device_name}'. Checking index...")

        # Fallback to index if Name lookup failed or wasn't provided
        if resolved_input_device_index is None and self.input_device_index is not None:
             try:
                 resolved_input_device_index = int(self.input_device_index)
                 print(f"[ADA] Requesting Input Device Index: {resolved_input_device_index}")
             except ValueError:
                 print(f"[ADA] Invalid device index '{self.input_device_index}', reverting to default.")
                 resolved_input_device_index = None

        if resolved_input_device_index is None:
             print("[ADA] Using Default Input Device")

        try:
            self.audio_stream = await asyncio.to_thread(
                pya.open,
                format=FORMAT,
                channels=CHANNELS,
                rate=SEND_SAMPLE_RATE,
                input=True,
                input_device_index=resolved_input_device_index if resolved_input_device_index is not None else mic_info["index"],
                frames_per_buffer=CHUNK_SIZE,
            )
        except OSError as e:
            print(f"[ADA] [ERR] Failed to open audio input stream: {e}")
            print("[ADA] [WARN] Audio features will be disabled. Please check microphone permissions.")
            return

        if __debug__:
            kwargs = {"exception_on_overflow": False}
        else:
            kwargs = {}
        
        # VAD Constants
        VAD_THRESHOLD = 800 # Adj based on mic sensitivity (800 is conservative for 16-bit)
        SILENCE_DURATION = 0.5 # Seconds of silence to consider "done speaking"
        
        while True:
            if self.paused:
                await asyncio.sleep(0.1)
                continue

            try:
                data = await asyncio.to_thread(self.audio_stream.read, CHUNK_SIZE, **kwargs)
                
                # 1. Send Audio
                if self.out_queue:
                    await self.out_queue.put({"data": data, "mime_type": "audio/pcm"})
                
                # 2. VAD Logic for Video
                # rms = audioop.rms(data, 2)
                # Replacement for audioop.rms(data, 2)
                count = len(data) // 2
                if count > 0:
                    shorts = struct.unpack(f"<{count}h", data)
                    sum_squares = sum(s**2 for s in shorts)
                    rms = int(math.sqrt(sum_squares / count))
                else:
                    rms = 0
                
                if rms > VAD_THRESHOLD:
                    # Speech Detected
                    self._silence_start_time = None
                    
                    if not self._is_speaking:
                        # NEW Speech Utterance Started
                        self._is_speaking = True
                        print(f"[ADA DEBUG] [VAD] Speech Detected (RMS: {rms}). Sending Video Frame.")
                        
                        # Send ONE frame
                        if self._latest_image_payload and self.out_queue:
                            await self.out_queue.put(self._latest_image_payload)
                        else:
                            print(f"[ADA DEBUG] [VAD] No video frame available to send.")
                            
                else:
                    # Silence
                    if self._is_speaking:
                        if self._silence_start_time is None:
                            self._silence_start_time = time.time()
                        
                        elif time.time() - self._silence_start_time > SILENCE_DURATION:
                            # Silence confirmed, reset state
                            print(f"[ADA DEBUG] [VAD] Silence detected. Resetting speech state.")
                            self._is_speaking = False
                            self._silence_start_time = None

            except Exception as e:
                print(f"Error reading audio: {e}")
                await asyncio.sleep(0.1)

    async def handle_cad_request(self, prompt):
        print(f"[ADA DEBUG] [CAD] Background Task Started: handle_cad_request('{prompt}')")
        if self.on_cad_status:
            self.on_cad_status("generating")
            
        # FORCE LOCAL FIRST to avoid 429 errors
        print("[ADA] Bypassing cloud - using local Ollama/Blender")
        
        # Auto-create project if stuck in temp
        if self.project_manager.current_project == "temp":
            import datetime
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            new_project_name = f"Project_{timestamp}"
            print(f"[ADA DEBUG] [CAD] Auto-creating project: {new_project_name}")
            
            success, msg = self.project_manager.create_project(new_project_name)
            if success:
                self.project_manager.switch_project(new_project_name)
                # Notify User (Optional, or rely on update)
                try:
                    await self.session.send(input=f"System Notification: Automatic Project Creation. Switched to new project '{new_project_name}'.", end_of_turn=False)
                    if self.on_project_update:
                         self.on_project_update(new_project_name)
                except Exception as e:
                    print(f"[ADA DEBUG] [ERR] Failed to notify auto-project: {e}")

        # Get project cad folder path
        cad_output_dir = str(self.project_manager.get_current_project_path() / "cad")
        
        # FORCE LOCAL BLENDER GENERATION (skip cloud APIs)
        cad_data = None
        try:
            print(f"[ADA DEBUG] [CAD] Using local Blender generation...")
            cad_data = await self.generate_cad_with_blender(prompt, cad_output_dir)
            if cad_data:
                print(f"[ADA DEBUG] [OK] Local Blender generation successful.")
        except Exception as blender_error:
            print(f"[ADA DEBUG] [CAD] Local Blender generation failed: {blender_error}")
            
            # Only fall back to cloud if local fails completely
            print(f"[ADA DEBUG] [CAD] Falling back to cloud CAD agent...")
            try:
                cad_data = await self.cad_agent.generate_prototype(prompt, output_dir=cad_output_dir)
                if cad_data:
                    print(f"[ADA DEBUG] [OK] Cloud CAD agent successful.")
            except Exception as cloud_error:
                print(f"[ADA DEBUG] [CAD] Cloud CAD agent also failed: {cloud_error}")
        
        if cad_data:
            print(f"[ADA DEBUG] [INFO] Data Check: format={cad_data.get('format', 'unknown')}")
            
            if self.on_cad_data:
                print(f"[ADA DEBUG] [SEND] Dispatching data to frontend callback...")
                self.on_cad_data(cad_data)
                print(f"[ADA DEBUG] [SENT] Dispatch complete.")
            
            # Save to Project
            if 'file_path' in cad_data:
                self.project_manager.save_cad_artifact(cad_data['file_path'], prompt)
            else:
                 # Fallback (legacy support)
                 self.project_manager.save_cad_artifact("output.stl", prompt)

            # Notify the model that the task is done - this triggers speech about completion
            method_used = "AI" if cad_data.get('format') != 'blender_stl' else "Blender"
            completion_msg = f"System Notification: CAD generation is complete! Generated {method_used} 3D model is now displayed for the user. Let them know it's ready."
            try:
                await self.session.send(input=completion_msg, end_of_turn=True)
                print(f"[ADA DEBUG] [NOTE] Sent completion notification to model.")
            except Exception as e:
                 print(f"[ADA DEBUG] [ERR] Failed to send completion notification: {e}")

        else:
            await self.handle_failed_cad_request()

    async def generate_cad_with_blender(self, prompt: str, output_dir: str):
        """Generate CAD using AI to create Blender Python script, then execute in Blender"""
        try:
            print(f"[ADA DEBUG] [BLENDER] Generating custom Blender script for: '{prompt}'")
            
            # Step 1: Use voice chat AI to generate custom Blender Python code
            blender_script = await self.generate_blender_script_with_ai(prompt)
            
            if not blender_script:
                print("[ADA DEBUG] [BLENDER] Failed to generate Blender script with AI")
                # Fallback to template-based generation
                return await self.generate_cad_with_blender_templates(prompt, output_dir)
            
            print(f"[ADA DEBUG] [BLENDER] Generated custom script ({len(blender_script)} chars)")
            
            # Step 2: Execute the generated script in Blender
            stl_path = await self.execute_blender_script(blender_script, output_dir)
            
            if stl_path and os.path.exists(stl_path):
                print(f"[ADA DEBUG] [BLENDER] Custom STL generated: {stl_path}")
                
                # Read STL and convert to base64 for frontend
                with open(stl_path, "rb") as f:
                    stl_data = f.read()
                
                import base64
                b64_stl = base64.b64encode(stl_data).decode('utf-8')
                
                return {
                    "format": "stl",
                    "data": b64_stl,
                    "file_path": stl_path,
                    "method": "ai_generated_blender"
                }
            else:
                print("[ADA DEBUG] [BLENDER] Custom script execution failed")
                return None
                
        except Exception as e:
            print(f"[ADA DEBUG] [BLENDER] Error: {e}")
            return None

    async def generate_blender_script_with_ai(self, prompt: str):
        """Use Ollama AI to generate custom Blender Python script"""
        try:
            # Import Ollama CAD agent
            from cad_agent_ollama import OllamaCadAgent
            
            print(f"[ADA DEBUG] [AI] Using Ollama to generate Blender script for: '{prompt}'")
            
            # Create Ollama agent with qwen2.5-coder:7b model
            ollama_agent = OllamaCadAgent(
                on_thought=None,
                on_status=None,
                model="qwen2.5-coder:7b"
            )
            
            # Generate CAD script using Ollama
            cad_script = await ollama_agent.generate_cad(prompt)
            
            if cad_script:
                print(f"[ADA DEBUG] [AI] Ollama generated script ({len(cad_script)} chars)")
                
                # Convert build123d script to Blender script
                blender_script = self.convert_build123d_to_blender(cad_script, prompt)
                
                return blender_script
            else:
                print("[ADA DEBUG] [AI] Ollama returned empty script")
                return None
                
        except Exception as e:
            print(f"[ADA DEBUG] [AI] Ollama generation failed: {e}")
            # Fallback to simple template
            return self.generate_simple_blender_script(prompt)
    
    def convert_build123d_to_blender(self, build123d_script: str, prompt: str):
        """Convert build123d script to Blender Python script"""
        # For now, create a simple Blender script based on the prompt
        # TODO: Parse build123d and convert to Blender operations
        
        if "table" in prompt.lower():
            return '''
import bpy
import os

# Clear the scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Create table top
bpy.ops.mesh.primitive_cube_add(size=1)
table_top = bpy.context.active_object
table_top.name = "TableTop"
table_top.scale = (1.0, 0.6, 0.05)  # 1m x 0.6m x 5cm
table_top.location = (0, 0, 0.75)  # 75cm high

# Create table legs
leg_positions = [
    (-0.45, -0.25, 0.375),  # Front left
    (0.45, -0.25, 0.375),   # Front right
    (-0.45, 0.25, 0.375),   # Back left
    (0.45, 0.25, 0.375)     # Back right
]

for i, pos in enumerate(leg_positions):
    bpy.ops.mesh.primitive_cube_add(size=1)
    leg = bpy.context.active_object
    leg.name = f"TableLeg_{i+1}"
    leg.scale = (0.05, 0.05, 0.75)  # 5cm x 5cm x 75cm
    leg.location = pos

# Select all objects
bpy.ops.object.select_all(action='SELECT')

# Export to STL
output_path = os.path.join(os.path.dirname(bpy.data.filepath), "table.stl")
bpy.ops.export_mesh.stl(filepath=output_path, use_selection=True)

print(f"Table exported to: {output_path}")
'''
        elif "cube" in prompt.lower():
            return '''
import bpy
import os

# Clear the scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Create a cube
bpy.ops.mesh.primitive_cube_add(size=1)
cube = bpy.context.active_object
cube.name = "Cube"
cube.scale = (2.0, 2.0, 2.0)  # 2m x 2m x 2m
cube.location = (0, 0, 1)  # Center at 1m height

# Select the cube
bpy.ops.object.select_all(action='SELECT')

# Export to STL
output_path = os.path.join(os.path.dirname(bpy.data.filepath), "cube.stl")
bpy.ops.export_mesh.stl(filepath=output_path, use_selection=True)

print(f"Cube exported to: {output_path}")
'''
        else:
            # Default simple shape
            return f'''
import bpy
import os

# Clear the scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Create a simple shape for: {prompt}
bpy.ops.mesh.primitive_cube_add(size=1)
obj = bpy.context.active_object
obj.name = "GeneratedObject"
obj.scale = (1.0, 1.0, 1.0)
obj.location = (0, 0, 0.5)

# Select the object
bpy.ops.object.select_all(action='SELECT')

# Export to STL
output_path = os.path.join(os.path.dirname(bpy.data.filepath), "generated.stl")
bpy.ops.export_mesh.stl(filepath=output_path, use_selection=True)

print(f"Object exported to: {output_path}")
'''
    
    def generate_simple_blender_script(self, prompt: str):
        """Generate a simple Blender script as fallback"""
        return self.convert_build123d_to_blender("", prompt)

    async def execute_blender_script(self, script: str, output_dir: str):
        """Execute a Blender Python script and return the STL path"""
        try:
            import tempfile
            import subprocess
            
            # Create temporary script file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(script)
                script_path = f.name
            
            print(f"[ADA DEBUG] [BLENDER] Executing script: {script_path}")
            
            # Set up output directory
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
                work_dir = output_dir
            else:
                work_dir = tempfile.gettempdir()
            
            # Modify script to use correct output path
            # Replace bpy.data.filepath with os.getcwd() to use current working directory
            modified_script = script.replace(
                'os.path.dirname(bpy.data.filepath)',
                'os.getcwd()'
            )
            
            # Also replace any hardcoded filenames with "output.stl"
            modified_script = modified_script.replace('"table.stl"', '"output.stl"')
            modified_script = modified_script.replace('"cube.stl"', '"output.stl"')
            modified_script = modified_script.replace('"generated.stl"', '"output.stl"')
            
            # Save modified script
            with open(script_path, 'w') as f:
                f.write(modified_script)
            
            print(f"[ADA DEBUG] [BLENDER] Working directory: {work_dir}")
            
            # Execute Blender with the script
            blender_path = r"C:\Program Files\Blender Foundation\Blender 4.1\blender.exe"
            cmd = [
                blender_path,
                "--background",
                "--python", script_path,
                "--python-exit-code", "1"
            ]
            
            process = subprocess.run(
                cmd,
                cwd=work_dir,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            # Clean up script file
            try:
                os.unlink(script_path)
            except:
                pass
            
            print(f"[ADA DEBUG] [BLENDER] Return code: {process.returncode}")
            if process.stdout:
                print(f"[ADA DEBUG] [BLENDER] STDOUT: {process.stdout}")
            if process.stderr:
                print(f"[ADA DEBUG] [BLENDER] STDERR: {process.stderr}")
            
            if process.returncode == 0:
                stl_path = os.path.join(work_dir, "output.stl")
                if os.path.exists(stl_path):
                    stl_size = os.path.getsize(stl_path)
                    print(f"[ADA DEBUG] [BLENDER] Script executed successfully: {stl_path} ({stl_size} bytes)")
                    return stl_path
                else:
                    print("[ADA DEBUG] [BLENDER] Script ran but no STL found")
                    # List files in directory to debug
                    files = os.listdir(work_dir)
                    print(f"[ADA DEBUG] [BLENDER] Files in {work_dir}: {files}")
                    return None
            else:
                print(f"[ADA DEBUG] [BLENDER] Script execution failed: {process.stderr}")
                return None
                
        except Exception as e:
            print(f"[ADA DEBUG] [BLENDER] Execution error: {e}")
            return None

    async def generate_cad_with_blender_templates(self, prompt: str, output_dir: str):
        """Fallback to template-based Blender generation"""
        try:
            print(f"[ADA DEBUG] [BLENDER] Using template fallback for: '{prompt}'")
            
            from cad_agent_blender import BlenderCadAgent
            blender_agent = BlenderCadAgent()
            
            stl_path = await blender_agent.generate_cad(prompt, output_dir=output_dir)
            
            if stl_path and os.path.exists(stl_path):
                # Read STL and convert to base64 for frontend
                with open(stl_path, "rb") as f:
                    stl_data = f.read()
                
                import base64
                b64_stl = base64.b64encode(stl_data).decode('utf-8')
                
                return {
                    "format": "stl",
                    "data": b64_stl,
                    "file_path": stl_path,
                    "method": "template_blender"
                }
            else:
                return None
                
        except Exception as e:
            print(f"[ADA DEBUG] [BLENDER] Template fallback error: {e}")
            return None

    async def handle_failed_cad_request(self):
        """Handle failed CAD generation"""
        print(f"[ADA DEBUG] [ERR] CadAgent returned None.")
        # Optionally notify failure
        try:
            await self.session.send(input="System Notification: CAD generation failed.", end_of_turn=True)
        except Exception:
            pass

    async def handle_save_code_file(self, code: str, filename: str, language: str):
        """Save code to file"""
        try:
            from code_execution_agent import CodeExecutionAgent
            agent = CodeExecutionAgent()
            
            file_path = agent.save_code_file(code, filename, language)
            
            result = f"Code saved to: {file_path}\nFile type: {language}\nYou can now run this code with 'run_code_file' or open it in VS Code with 'open_code_in_vscode'."
            
            # Save to project
            self.project_manager.save_code_artifact(file_path, f"{language} code: {filename}")
            
            return result
            
        except Exception as e:
            return f"Error saving code file: {str(e)}"

    async def handle_save_note(self, content: str, category: str = "General"):
        """Save a note to Desktop/Notes folder"""
        try:
            from note_taker import NoteTaker
            
            note_taker = NoteTaker()
            note_path = note_taker.save_note(content, category)
            
            if note_path:
                # Save to project as well
                project_note_path = self.project_manager.save_code_artifact(note_path, f"Note: {category}")
                
                result = f"✅ Note saved to: {os.path.basename(note_path)}\nCategory: {category}\nPath: {note_path}"
                print(f"[NOTES] Note saved successfully")
                
                # Send response to user
                try:
                    await self.session.send(input=result, end_of_turn=False)
                except:
                    pass
                
                return result
            else:
                error_msg = "❌ Failed to save note"
                print(f"[NOTES] {error_msg}")
                return error_msg
                
        except Exception as e:
            error_msg = f"Error saving note: {str(e)}"
            print(f"[NOTES] {error_msg}")
            return error_msg

    async def handle_run_code_file(self, filename: str):
        """Run a code file and return output"""
        try:
            from code_execution_agent import CodeExecutionAgent
            agent = CodeExecutionAgent()
            
            # Find the file
            file_path = None
            for path in agent.get_recent_files():
                if os.path.basename(path) == filename:
                    file_path = path
                    break
            
            if not file_path:
                # Try in temp directory directly
                file_path = str(agent.temp_dir / filename)
                if not os.path.exists(file_path):
                    return f"File not found: {filename}. Available files: {', '.join(os.path.basename(f) for f in agent.get_recent_files())}"
            
            result = agent.run_code_file(file_path)
            
            if result['success']:
                output = result['output'] or "Code executed successfully (no output)"
                return f"✅ Code executed successfully!\n\nOutput:\n{output}"
            else:
                error = result['error'] or "Unknown error"
                return f"❌ Code execution failed!\n\nError:\n{error}"
                
        except Exception as e:
            return f"Error running code file: {str(e)}"

    async def handle_open_code_in_vscode(self, filename: str, run: bool = False):
        """Open code file in VS Code"""
        try:
            from code_execution_agent import CodeExecutionAgent
            agent = CodeExecutionAgent()
            
            # Find the file
            file_path = None
            for path in agent.get_recent_files():
                if os.path.basename(path) == filename:
                    file_path = path
                    break
            
            if not file_path:
                # Try in temp directory directly
                file_path = str(agent.temp_dir / filename)
                if not os.path.exists(file_path):
                    return f"File not found: {filename}. Available files: {', '.join(os.path.basename(f) for f in agent.get_recent_files())}"
            
            success = agent.open_in_vs_code(file_path, run)
            
            if success:
                action = "opened and ran" if run else "opened"
                return f"✅ File {action} in VS Code: {filename}"
            else:
                return f"❌ Failed to open file in VS Code: {filename}"
                
        except Exception as e:
            return f"Error opening file in VS Code: {str(e)}"



    async def handle_write_file(self, path, content):
        print(f"[ADA DEBUG] [FS] Writing file: '{path}'")
        
        # Auto-create project if stuck in temp
        if self.project_manager.current_project == "temp":
            import datetime
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            new_project_name = f"Project_{timestamp}"
            print(f"[ADA DEBUG] [FS] Auto-creating project: {new_project_name}")
            
            success, msg = self.project_manager.create_project(new_project_name)
            if success:
                self.project_manager.switch_project(new_project_name)
                # Notify User
                try:
                    await self.session.send(input=f"System Notification: Automatic Project Creation. Switched to new project '{new_project_name}'.", end_of_turn=False)
                    if self.on_project_update:
                         self.on_project_update(new_project_name)
                except Exception as e:
                    print(f"[ADA DEBUG] [ERR] Failed to notify auto-project: {e}")
        
        # Force path to be relative to current project
        # If absolute path is provided, we try to strip it or just ignore it and use basename
        filename = os.path.basename(path)
        
        # If path contained subdirectories (e.g. "backend/server.py"), preserving that structure might be desired IF it's within the project.
        # But for safety, and per user request to "always create the file in the project", 
        # we will root it in the current project path.
        
        current_project_path = self.project_manager.get_current_project_path()
        final_path = current_project_path / filename # Simple flat structure for now, or allow relative?
        
        # If the user specifically wanted a subfolder, they might have provided "sub/file.txt".
        # Let's support relative paths if they don't start with /
        if not os.path.isabs(path):
             final_path = current_project_path / path
        
        print(f"[ADA DEBUG] [FS] Resolved path: '{final_path}'")

        try:
            # Ensure parent exists
            os.makedirs(os.path.dirname(final_path), exist_ok=True)
            with open(final_path, 'w', encoding='utf-8') as f:
                f.write(content)
            result = f"File '{final_path.name}' written successfully to project '{self.project_manager.current_project}'."
        except Exception as e:
            result = f"Failed to write file '{path}': {str(e)}"

        print(f"[ADA DEBUG] [FS] Result: {result}")
        try:
             await self.session.send(input=f"System Notification: {result}", end_of_turn=True)
        except Exception as e:
             print(f"[ADA DEBUG] [ERR] Failed to send fs result: {e}")

    async def handle_read_directory(self, path):
        print(f"[ADA DEBUG] [FS] Reading directory: '{path}'")
        try:
            if not os.path.exists(path):
                result = f"Directory '{path}' does not exist."
            else:
                items = os.listdir(path)
                result = f"Contents of '{path}': {', '.join(items)}"
        except Exception as e:
            result = f"Failed to read directory '{path}': {str(e)}"

        print(f"[ADA DEBUG] [FS] Result: {result}")
        try:
             await self.session.send(input=f"System Notification: {result}", end_of_turn=True)
        except Exception as e:
             print(f"[ADA DEBUG] [ERR] Failed to send fs result: {e}")

    async def handle_read_file(self, path):
        print(f"[ADA DEBUG] [FS] Reading file: '{path}'")
        try:
            if not os.path.exists(path):
                result = f"File '{path}' does not exist."
            else:
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                result = f"Content of '{path}':\n{content}"
        except Exception as e:
            result = f"Failed to read file '{path}': {str(e)}"

        print(f"[ADA DEBUG] [FS] Result: {result}")
        try:
             await self.session.send(input=f"System Notification: {result}", end_of_turn=True)
        except Exception as e:
             print(f"[ADA DEBUG] [ERR] Failed to send fs result: {e}")

    async def handle_move_file_or_folder(self, source_path, destination_path):
        print(f"[ADA DEBUG] [FS] Moving '{source_path}' to '{destination_path}'")
        try:
            if not os.path.exists(source_path):
                result = f"Source '{source_path}' does not exist."
            else:
                # Create destination directory if it doesn't exist
                dest_dir = os.path.dirname(destination_path)
                if dest_dir and not os.path.exists(dest_dir):
                    os.makedirs(dest_dir, exist_ok=True)

                # Perform the move operation
                shutil.move(source_path, destination_path)

                # Determine if it's a file or folder
                item_type = "folder" if os.path.isdir(destination_path) else "file"
                result = f"Successfully moved {item_type} from '{source_path}' to '{destination_path}'"
        except Exception as e:
            result = f"Failed to move '{source_path}' to '{destination_path}': {str(e)}"

        print(f"[ADA DEBUG] [FS] Move Result: {result}")
        try:
             await self.session.send(input=f"System Notification: {result}", end_of_turn=True)
        except Exception as e:
            pass

    async def handle_open_application(self, application, url=None):
        print(f"[ADA DEBUG] [SYS] Opening application: '{application}' with URL: '{url}'")
        try:
            # Delegate to the new launch_app socket handler via session context
            if hasattr(self, 'socket_emit'):
                await self.socket_emit('launch_app', {'name': application})
                result = f"Launching {application}..."
            else:
                result = f"Application '{application}' not found or not supported on this system."
        except Exception as e:
            result = f"Failed to open application '{application}': {str(e)}"

        print(f"[ADA DEBUG] [SYS] Open Application Result: {result}")
        try:
             await self.session.send(input=f"System Notification: {result}", end_of_turn=True)
        except Exception as e:
             print(f"[ADA DEBUG] [ERR] Failed to send open application result: {e}")

    async def handle_control_smart_device(self, device_name, action, value=None):
        print(f"[ADA DEBUG] [SmartDevice] Controlling device '{device_name}' with action '{action}' value '{value}'")

        result = await self.smart_device_agent.control_device(device_name, action, value)
        print(f"[ADA DEBUG] [SmartDevice] Control result: {result}")
        try:
             await self.session.send(input=f"System Notification: {result}", end_of_turn=True)
        except Exception as e:
             print(f"[ADA DEBUG] [ERR] Failed to send SmartDevice result: {e}")

    async def handle_get_smart_devices(self):
        print(f"[ADA DEBUG] [SmartDevice] Getting devices list")

        devices = await self.smart_device_agent.get_devices()
        if devices:
            device_list = "\n".join([f"- {d['name']} ({d['type']}) [{d.get('protocol', 'unknown')}]" for d in devices])
            result = f"Found {len(devices)} smart devices on your network:\n{device_list}"
        else:
            result = "No smart devices found on your network. Try 'scan network for devices'."

        print(f"[ADA DEBUG] [SmartDevice] Devices result: {result}")
        try:
             await self.session.send(input=f"System Notification: {result}", end_of_turn=True)
        except Exception as e:
             print(f"[ADA DEBUG] [ERR] Failed to send SmartDevice result: {e}")

    async def handle_add_smart_device(self, device_id):
        print(f"[ADA DEBUG] [SmartDevice] Adding device: {device_id}")

        success = self.smart_device_agent.add_managed_device(device_id)
        if success:
            result = f"Successfully added device {device_id} to managed devices."
        else:
            result = f"Failed to add device {device_id}. Make sure it was discovered first."

        print(f"[ADA DEBUG] [SmartDevice] Add result: {result}")
        try:
             await self.session.send(input=f"System Notification: {result}", end_of_turn=True)
        except Exception as e:
             print(f"[ADA DEBUG] [ERR] Failed to send SmartDevice result: {e}")

    async def handle_add_manual_device(self, ip, device_type, name, model=None):
        print(f"[ADA DEBUG] [SmartDevice] Adding manual device: {name} at {ip} (type: {device_type})")

        success = self.smart_device_agent.add_manual_device(ip, device_type, name, model)
        if success:
            result = f"Successfully added {name} ({device_type}) at {ip} to managed devices."
        else:
            result = f"Failed to add manual device {name} at {ip}."

        print(f"[ADA DEBUG] [SmartDevice] Manual add result: {result}")
        try:
            await self.session.send(input=f"System Notification: {result}", end_of_turn=True)
        except Exception as e:
            print(f"[ADA DEBUG] [ERR] Failed to send manual add device result: {e}")

    async def handle_add_scan_subnet(self, subnet):
        print(f"[ADA DEBUG] [SmartDevice] Adding subnet to scan: {subnet}")

        success = self.smart_device_agent.add_scan_subnet(subnet)
        if success:
            result = f"Successfully added subnet {subnet} to device scanning."
        else:
            result = f"Subnet {subnet} is already being scanned."

        print(f"[ADA DEBUG] [SmartDevice] Add subnet result: {result}")
        try:
            await self.session.send(input=f"System Notification: {result}", end_of_turn=True)
        except Exception as e:
            print(f"[ADA DEBUG] [ERR] Failed to send add subnet result: {e}")

    async def handle_control_adb_device(self, device_ip, command):
        print(f"[ADA DEBUG] [ADB] Controlling device {device_ip} with command '{command}'")

        result = await self.smart_device_agent.control_adb_device(device_ip, command)

        # Format response in Alfred's style
        if "Successfully executed" in result:
            response = f"Right away, Master. {result.replace('Successfully executed', 'Executed')} on your Insignia TV."
        elif "not reachable" in result:
            response = f"It appears the TV at {device_ip} is unreachable. Please ensure ADB debugging is enabled in Developer Options and the TV is on the same WiFi network."
        else:
            response = f"I encountered an issue: {result}"

        print(f"[ADA DEBUG] [ADB] Result: {response}")
        try:
            await self.session.send(input=f"System Notification: {response}", end_of_turn=True)
        except Exception as e:
            print(f"[ADA DEBUG] [ERR] Failed to send ADB control result: {e}")

    async def handle_scan_network_devices(self):
        print(f"[ADA DEBUG] [SmartDevice] Scanning network for devices")

        devices = await self.smart_device_agent.scan_network_devices(force_scan=True)
        if devices:
            device_list = "\n".join([f"- {d['name']} ({d['ip']}) [{d.get('protocol', 'unknown')}]" for d in devices])
            result = f"Network scan complete! Found {len(devices)} potential smart devices:\n{device_list}\n\nTo add a device for control, say 'add device [device_id]'"
        else:
            result = "Network scan complete. No smart devices found on your network."

        print(f"[ADA DEBUG] [SmartDevice] Scan result: {result}")
        try:
             await self.session.send(input=f"System Notification: {result}", end_of_turn=True)
        except Exception as e:
             print(f"[ADA DEBUG] [ERR] Failed to send SmartDevice result: {e}")

    async def handle_web_agent_request(self, prompt):
        print(f"[ADA DEBUG] [WEB] Web Agent Task: '{prompt}'")
        
        async def update_frontend(image_b64, log_text):
            if self.on_web_data:
                 self.on_web_data({"image": image_b64, "log": log_text})
                 
        # Run the web agent and wait for it to return
        result = await self.web_agent.run_task(prompt, update_callback=update_frontend)
        print(f"[ADA DEBUG] [WEB] Web Agent Task Returned: {result}")
        
        # Send the final result back to the main model
        try:
             await self.session.send(input=f"System Notification: Web Agent has finished.\nResult: {result}", end_of_turn=True)
        except Exception as e:
             print(f"[ADA DEBUG] [ERR] Failed to send web agent result to model: {e}")

    async def receive_audio(self):
        "Background task to reads from the websocket and write pcm chunks to the output queue"
        try:
            while True:
                turn = self.session.receive()
                async for response in turn:
                    # 1. Handle Audio Data
                    if data := response.data:
                        self.audio_in_queue.put_nowait(data)
                        # NOTE: 'continue' removed here to allow processing transcription/tools in same packet

                    # 2. Handle Transcription (User & Model)
                    if response.server_content:
                        if response.server_content.input_transcription:
                            transcript = response.server_content.input_transcription.text
                            if transcript:
                                # Skip if this is an exact duplicate event
                                if transcript != self._last_input_transcription:
                                    # Calculate delta (Gemini may send cumulative or chunk-based text)
                                    delta = transcript
                                    if transcript.startswith(self._last_input_transcription):
                                        delta = transcript[len(self._last_input_transcription):]
                                    self._last_input_transcription = transcript
                                    
                                    # Only send if there's new text
                                    if delta:
                                        # User is speaking, so interrupt model playback!
                                        self.clear_audio_queue()

                                        # Send to frontend (Streaming)
                                        if self.on_transcription:
                                             self.on_transcription({"sender": "User", "text": delta})
                                        
                                        # Buffer for Logging
                                        if self.chat_buffer["sender"] != "User":
                                            # Flush previous if exists
                                            if self.chat_buffer["sender"] and self.chat_buffer["text"].strip():
                                                self.project_manager.log_chat(self.chat_buffer["sender"], self.chat_buffer["text"])
                                            # Start new
                                            self.chat_buffer = {"sender": "User", "text": delta}
                                        else:
                                            # Append
                                            self.chat_buffer["text"] += delta
                        
                        if response.server_content.output_transcription:
                            transcript = response.server_content.output_transcription.text
                            if transcript:
                                # Skip if this is an exact duplicate event
                                if transcript != self._last_output_transcription:
                                    # Calculate delta (Gemini may send cumulative or chunk-based text)
                                    delta = transcript
                                    if transcript.startswith(self._last_output_transcription):
                                        delta = transcript[len(self._last_output_transcription):]
                                    self._last_output_transcription = transcript
                                    
                                    # Only send if there's new text
                                    if delta:
                                        # Send to frontend (Streaming)
                                        if self.on_transcription:
                                             self.on_transcription({"sender": "Alfred", "text": delta})
                                        
                                        # Buffer for Logging
                                        if self.chat_buffer["sender"] != "ADA":
                                            # Flush previous
                                            if self.chat_buffer["sender"] and self.chat_buffer["text"].strip():
                                                self.project_manager.log_chat(self.chat_buffer["sender"], self.chat_buffer["text"])
                                            # Start new
                                            self.chat_buffer = {"sender": "ADA", "text": delta}
                                        else:
                                            # Append
                                            self.chat_buffer["text"] += delta
                        
                        # Flush buffer on turn completion if needed, 
                        # but usually better to wait for sender switch or explicit end.
                        # We can also check turn_complete signal if available in response.server_content.model_turn etc

                    # 3. Handle Tool Calls
                    if response.tool_call:
                        print("The tool was called")
                        function_responses = []
                        for fc in response.tool_call.function_calls:
                            if fc.name in ["generate_cad", "run_web_agent", "save_code_file", "run_code_file", "open_code_in_vscode", "write_file", "read_directory", "read_file", "move_file_or_folder", "open_application", "control_smart_device", "get_smart_devices", "scan_network_devices", "add_smart_device", "add_manual_device", "add_scan_subnet", "control_adb_device", "create_project", "switch_project", "list_projects", "list_smart_devices", "control_light", "discover_printers", "print_stl", "get_print_status", "iterate_cad"]:
                                prompt = fc.args.get("prompt", "") # Prompt is not present for all tools
                                
                                # Check Permissions (Default to True if not set)
                                confirmation_required = self.permissions.get(fc.name, True)
                                
                                if not confirmation_required:
                                    print(f"[ADA DEBUG] [TOOL] Permission check: '{fc.name}' -> AUTO-ALLOW")
                                    # Skip confirmation block and jump to execution
                                    pass
                                else:
                                    # Confirmation Logic
                                    if self.on_tool_confirmation:
                                        import uuid
                                        request_id = str(uuid.uuid4())
                                    print(f"[ADA DEBUG] [STOP] Requesting confirmation for '{fc.name}' (ID: {request_id})")
                                    
                                    future = asyncio.Future()
                                    self._pending_confirmations[request_id] = future
                                    
                                    self.on_tool_confirmation({
                                        "id": request_id, 
                                        "tool": fc.name, 
                                        "args": fc.args
                                    })
                                    
                                    try:
                                        # Wait for user response
                                        confirmed = await future

                                    finally:
                                        self._pending_confirmations.pop(request_id, None)

                                    print(f"[ADA DEBUG] [CONFIRM] Request {request_id} resolved. Confirmed: {confirmed}")

                                    if not confirmed:
                                        print(f"[ADA DEBUG] [DENY] Tool call '{fc.name}' denied by user.")
                                        function_response = types.FunctionResponse(
                                            id=fc.id,
                                            name=fc.name,
                                            response={
                                                "result": "User denied the request to use this tool.",
                                            }
                                        )
                                        function_responses.append(function_response)
                                        continue

                                    if not confirmed:
                                        print(f"[ADA DEBUG] [DENY] Tool call '{fc.name}' denied by user.")
                                        function_response = types.FunctionResponse(
                                            id=fc.id,
                                            name=fc.name,
                                            response={
                                                "result": "User denied the request to use this tool.",
                                            }
                                        )
                                        function_responses.append(function_response)
                                        continue

                                # If confirmed (or no callback configured, or auto-allowed), proceed
                                if fc.name == "generate_cad":
                                    print(f"\n[ADA DEBUG] --------------------------------------------------")
                                    print(f"[ADA DEBUG] [TOOL] Tool Call Detected: 'generate_cad'")
                                    print(f"[ADA DEBUG] [IN] Arguments: prompt='{prompt}'")
                                    
                                    asyncio.create_task(self.handle_cad_request(prompt))
                                    # No function response needed - model already acknowledged when user asked
                                
                                elif fc.name == "run_web_agent":
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'run_web_agent' with prompt='{prompt}'")
                                    asyncio.create_task(self.handle_web_agent_request(prompt))
                                    
                                    result_text = "Web Navigation started. Do not reply to this message."
                                    function_response = types.FunctionResponse(
                                        id=fc.id,
                                        name=fc.name,
                                        response={
                                            "result": result_text,
                                        }
                                    )
                                    print(f"[ADA DEBUG] [RESPONSE] Sending function response: {function_response}")
                                    function_responses.append(function_response)

                                elif fc.name == "save_code_file":
                                    code = fc.args["code"]
                                    filename = fc.args["filename"]
                                    language = fc.args["language"]
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'save_code_file' filename='{filename}' language='{language}'")
                                    
                                    result = await self.handle_save_code_file(code, filename, language)
                                    function_response = types.FunctionResponse(
                                        id=fc.id,
                                        name=fc.name,
                                        response={"result": result}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "run_code_file":
                                    filename = fc.args["filename"]
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'run_code_file' filename='{filename}'")
                                    
                                    result = await self.handle_run_code_file(filename)
                                    function_response = types.FunctionResponse(
                                        id=fc.id,
                                        name=fc.name,
                                        response={"result": result}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "open_code_in_vscode":
                                    filename = fc.args["filename"]
                                    run = fc.args.get("run", False)
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'open_code_in_vscode' filename='{filename}' run={run}")
                                    
                                    result = await self.handle_open_code_in_vscode(filename, run)
                                    function_response = types.FunctionResponse(
                                        id=fc.id,
                                        name=fc.name,
                                        response={"result": result}
                                    )
                                    function_responses.append(function_response)



                                elif fc.name == "write_file":
                                    path = fc.args["path"]
                                    content = fc.args["content"]
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'write_file' path='{path}'")
                                    asyncio.create_task(self.handle_write_file(path, content))
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": "Writing file..."}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "read_directory":
                                    path = fc.args["path"]
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'read_directory' path='{path}'")
                                    asyncio.create_task(self.handle_read_directory(path))
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": "Reading directory..."}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "read_file":
                                    path = fc.args["path"]
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'read_file' path='{path}'")
                                    asyncio.create_task(self.handle_read_file(path))
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": "Reading file..."}
                                    )
                                elif fc.name == "move_file_or_folder":
                                    source_path = fc.args["source_path"]
                                    destination_path = fc.args["destination_path"]
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'move_file_or_folder' from='{source_path}' to='{destination_path}'")
                                    asyncio.create_task(self.handle_move_file_or_folder(source_path, destination_path))
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": "Moving file/folder..."}
                                    )
                                elif fc.name == "open_application":
                                    application = fc.args["application"]
                                    url = fc.args.get("url")
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'open_application' app='{application}' url='{url}'")
                                    asyncio.create_task(self.handle_open_application(application, url))
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": "Opening application..."}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "control_smart_device":
                                    device_id = fc.args["device_id"]
                                    action = fc.args["action"]
                                    value = fc.args.get("value")
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'control_smart_device' device='{device_id}' action='{action}' value='{value}'")
                                    asyncio.create_task(self.handle_control_smart_device(device_id, action, value))
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": "Controlling smart device..."}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "get_smart_devices":
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'get_smart_devices'")
                                    asyncio.create_task(self.handle_get_smart_devices())
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": "Getting smart devices..."}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "scan_network_devices":
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'scan_network_devices'")
                                    asyncio.create_task(self.handle_scan_network_devices())
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": "Scanning network for devices..."}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "add_smart_device":
                                    device_id = fc.args["device_id"]
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'add_smart_device' device_id='{device_id}'")
                                    asyncio.create_task(self.handle_add_smart_device(device_id))
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": "Adding smart device..."}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "add_manual_device":
                                    ip = fc.args["ip"]
                                    device_type = fc.args["device_type"]
                                    name = fc.args["name"]
                                    model = fc.args.get("model")
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'add_manual_device' ip='{ip}' type='{device_type}' name='{name}'")
                                    asyncio.create_task(self.handle_add_manual_device(ip, device_type, name, model))
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": f"Adding manual device {name}..."}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "add_scan_subnet":
                                    subnet = fc.args["subnet"]
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'add_scan_subnet' subnet='{subnet}'")
                                    asyncio.create_task(self.handle_add_scan_subnet(subnet))
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": f"Adding subnet {subnet} to scanning..."}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "control_adb_device":
                                    device_ip = fc.args["device_ip"]
                                    command = fc.args["command"]
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'control_adb_device' ip='{device_ip}' command='{command}'")
                                    asyncio.create_task(self.handle_control_adb_device(device_ip, command))
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": f"Controlling device {device_ip}..."}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "save_note":
                                    content = fc.args["content"]
                                    category = fc.args.get("category", "General")
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'save_note' category='{category}'")
                                    
                                    asyncio.create_task(self.handle_save_note(content, category))
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": "Saving note..."}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "create_project":
                                    name = fc.args["name"]
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'create_project' name='{name}'")
                                    success, msg = self.project_manager.create_project(name)
                                    if success:
                                        # Auto-switch to the newly created project
                                        self.project_manager.switch_project(name)
                                        msg += f" Switched to '{name}'."
                                        if self.on_project_update:
                                            self.on_project_update(name)
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": msg}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "switch_project":
                                    name = fc.args["name"]
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'switch_project' name='{name}'")
                                    success, msg = self.project_manager.switch_project(name)
                                    if success:
                                        if self.on_project_update:
                                            self.on_project_update(name)
                                        # Gather project context and send to AI (silently, no response expected)
                                        context = self.project_manager.get_project_context()
                                        print(f"[ADA DEBUG] [PROJECT] Sending project context to AI ({len(context)} chars)")
                                        try:
                                            await self.session.send(input=f"System Notification: {msg}\n\n{context}", end_of_turn=False)
                                        except Exception as e:
                                            print(f"[ADA DEBUG] [ERR] Failed to send project context: {e}")
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": msg}
                                    )
                                    function_responses.append(function_response)
                                
                                elif fc.name == "list_projects":
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'list_projects'")
                                    projects = self.project_manager.list_projects()
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": f"Available projects: {', '.join(projects)}"}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "list_smart_devices":
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'list_smart_devices'")
                                    # Use cached devices directly for speed
                                    # devices_dict is {ip: SmartDevice}
                                    
                                    dev_summaries = []
                                    frontend_list = []
                                    
                                    for ip, d in self.kasa_agent.devices.items():
                                        dev_type = "unknown"
                                        if d.is_bulb: dev_type = "bulb"
                                        elif d.is_plug: dev_type = "plug"
                                        elif d.is_strip: dev_type = "strip"
                                        elif d.is_dimmer: dev_type = "dimmer"
                                        
                                        # Format for Model
                                        info = f"{d.alias} (IP: {ip}, Type: {dev_type})"
                                        if d.is_on:
                                            info += " [ON]"
                                        else:
                                            info += " [OFF]"
                                        dev_summaries.append(info)
                                        
                                        # Format for Frontend
                                        frontend_list.append({
                                            "ip": ip,
                                            "alias": d.alias,
                                            "model": d.model,
                                            "type": dev_type,
                                            "is_on": d.is_on,
                                            "brightness": d.brightness if d.is_bulb or d.is_dimmer else None,
                                            "hsv": d.hsv if d.is_bulb and d.is_color else None,
                                            "has_color": d.is_color if d.is_bulb else False,
                                            "has_brightness": d.is_dimmable if d.is_bulb or d.is_dimmer else False
                                        })
                                    
                                    result_str = "No devices found in cache."
                                    if dev_summaries:
                                        result_str = "Found Devices (Cached):\n" + "\n".join(dev_summaries)
                                    
                                    # Trigger frontend update
                                    if self.on_device_update:
                                        self.on_device_update(frontend_list)

                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": result_str}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "control_light":
                                    target = fc.args["target"]
                                    action = fc.args["action"]
                                    brightness = fc.args.get("brightness")
                                    color = fc.args.get("color")
                                    
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'control_light' Target='{target}' Action='{action}'")
                                    
                                    result_msg = f"Action '{action}' on '{target}' failed."
                                    success = False
                                    
                                    if action == "turn_on":
                                        success = await self.kasa_agent.turn_on(target)
                                        if success:
                                            result_msg = f"Turned ON '{target}'."
                                    elif action == "turn_off":
                                        success = await self.kasa_agent.turn_off(target)
                                        if success:
                                            result_msg = f"Turned OFF '{target}'."
                                    elif action == "set":
                                        success = True
                                        result_msg = f"Updated '{target}':"
                                    
                                    # Apply extra attributes if 'set' or if we just turned it on and want to set them too
                                    if success or action == "set":
                                        if brightness is not None:
                                            sb = await self.kasa_agent.set_brightness(target, brightness)
                                            if sb:
                                                result_msg += f" Set brightness to {brightness}."
                                        if color is not None:
                                            sc = await self.kasa_agent.set_color(target, color)
                                            if sc:
                                                result_msg += f" Set color to {color}."

                                    # Notify Frontend of State Change
                                    if success:
                                        # We don't need full discovery, just refresh known state or push update
                                        # But for simplicity, let's get the standard list representation
                                        # KasaAgent updates its internal state on control, so we can rebuild the list
                                        
                                        # Quick rebuild of list from internal dict
                                        updated_list = []
                                        for ip, dev in self.kasa_agent.devices.items():
                                            # We need to ensure we have the correct dict structure expected by frontend
                                            # We duplicate logic from KasaAgent.discover_devices a bit, but that's okay for now or we can add a helper
                                            # Ideally KasaAgent has a 'get_devices_list()' method.
                                            # Use the cached objects in self.kasa_agent.devices
                                            
                                            dev_type = "unknown"
                                            if dev.is_bulb: dev_type = "bulb"
                                            elif dev.is_plug: dev_type = "plug"
                                            elif dev.is_strip: dev_type = "strip"
                                            elif dev.is_dimmer: dev_type = "dimmer"

                                            d_info = {
                                                "ip": ip,
                                                "alias": dev.alias,
                                                "model": dev.model,
                                                "type": dev_type,
                                                "is_on": dev.is_on,
                                                "brightness": dev.brightness if dev.is_bulb or dev.is_dimmer else None,
                                                "hsv": dev.hsv if dev.is_bulb and dev.is_color else None,
                                                "has_color": dev.is_color if dev.is_bulb else False,
                                                "has_brightness": dev.is_dimmable if dev.is_bulb or dev.is_dimmer else False
                                            }
                                            updated_list.append(d_info)
                                            
                                        if self.on_device_update:
                                            self.on_device_update(updated_list)
                                    else:
                                        # Report Error
                                        if self.on_error:
                                            self.on_error(result_msg)

                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": result_msg}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "discover_printers":
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'discover_printers'")
                                    printers = await self.printer_agent.discover_printers()
                                    # Format for model
                                    if printers:
                                        printer_list = []
                                        for p in printers:
                                            printer_list.append(f"{p['name']} ({p['host']}:{p['port']}, type: {p['printer_type']})")
                                        result_str = "Found Printers:\n" + "\n".join(printer_list)
                                    else:
                                        result_str = "No printers found on network. Ensure printers are on and running OctoPrint/Moonraker."
                                    
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": result_str}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "print_stl":
                                    stl_path = fc.args["stl_path"]
                                    printer = fc.args["printer"]
                                    profile = fc.args.get("profile")
                                    
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'print_stl' STL='{stl_path}' Printer='{printer}'")
                                    
                                    # Resolve 'current' to project STL
                                    if stl_path.lower() == "current":
                                        stl_path = "output.stl" # Let printer agent resolve it in root_path

                                    # Get current project path
                                    project_path = str(self.project_manager.get_current_project_path())
                                    
                                    result = await self.printer_agent.print_stl(
                                        stl_path, 
                                        printer, 
                                        profile, 
                                        root_path=project_path
                                    )
                                    result_str = result.get("message", "Unknown result")
                                    
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": result_str}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "get_print_status":
                                    printer = fc.args["printer"]
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'get_print_status' Printer='{printer}'")
                                    
                                    status = await self.printer_agent.get_print_status(printer)
                                    if status:
                                        result_str = f"Printer: {status.printer}\n"
                                        result_str += f"State: {status.state}\n"
                                        result_str += f"Progress: {status.progress_percent:.1f}%\n"
                                        if status.time_remaining:
                                            result_str += f"Time Remaining: {status.time_remaining}\n"
                                        if status.time_elapsed:
                                            result_str += f"Time Elapsed: {status.time_elapsed}\n"
                                        if status.filename:
                                            result_str += f"File: {status.filename}\n"
                                        if status.temperatures:
                                            temps = status.temperatures
                                            if "hotend" in temps:
                                                result_str += f"Hotend: {temps['hotend']['current']:.0f}°C / {temps['hotend']['target']:.0f}°C\n"
                                            if "bed" in temps:
                                                result_str += f"Bed: {temps['bed']['current']:.0f}°C / {temps['bed']['target']:.0f}°C"
                                    else:
                                        result_str = f"Could not get status for printer '{printer}'. Ensure it is discovered first."
                                    
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": result_str}
                                    )
                                    function_responses.append(function_response)

                                elif fc.name == "iterate_cad":
                                    prompt = fc.args["prompt"]
                                    print(f"[ADA DEBUG] [TOOL] Tool Call: 'iterate_cad' Prompt='{prompt}'")
                                    
                                    # Emit status
                                    if self.on_cad_status:
                                        self.on_cad_status("generating")
                                    
                                    # Get project cad folder path
                                    cad_output_dir = str(self.project_manager.get_current_project_path() / "cad")
                                    
                                    # Call CadAgent to iterate on the design
                                    cad_data = await self.cad_agent.iterate_prototype(prompt, output_dir=cad_output_dir)
                                    
                                    if cad_data:
                                        print(f"[ADA DEBUG] [OK] CadAgent iteration returned data successfully.")
                                        
                                        # Dispatch to frontend
                                        if self.on_cad_data:
                                            print(f"[ADA DEBUG] [SEND] Dispatching iterated CAD data to frontend...")
                                            self.on_cad_data(cad_data)
                                            print(f"[ADA DEBUG] [SENT] Dispatch complete.")
                                        
                                        # Save to Project
                                        self.project_manager.save_cad_artifact("output.stl", f"Iteration: {prompt}")
                                        
                                        result_str = f"Successfully iterated design: {prompt}. The updated 3D model is now displayed."
                                    else:
                                        print(f"[ADA DEBUG] [ERR] CadAgent iteration returned None.")
                                        result_str = f"Failed to iterate design with prompt: {prompt}"
                                    
                                    function_response = types.FunctionResponse(
                                        id=fc.id, name=fc.name, response={"result": result_str}
                                    )
                                    function_responses.append(function_response)
                        if function_responses:
                            await self.session.send_tool_response(function_responses=function_responses)
                
                # Turn/Response Loop Finished
                self.flush_chat()

                while not self.audio_in_queue.empty():
                    self.audio_in_queue.get_nowait()
        except Exception as e:
            print(f"Error in receive_audio: {e}")
            traceback.print_exc()
            # CRITICAL: Re-raise to crash the TaskGroup and trigger outer loop reconnect
            raise e

    async def play_audio(self):
        stream = await asyncio.to_thread(
            pya.open,
            format=FORMAT,
            channels=CHANNELS,
            rate=RECEIVE_SAMPLE_RATE,
            output=True,
            output_device_index=self.output_device_index,
        )
        while True:
            bytestream = await self.audio_in_queue.get()
            if self.on_audio_data:
                self.on_audio_data(bytestream)
            await asyncio.to_thread(stream.write, bytestream)

    async def get_frames(self):
        cap = await asyncio.to_thread(cv2.VideoCapture, 0, cv2.CAP_AVFOUNDATION)
        while True:
            if self.paused:
                await asyncio.sleep(0.1)
                continue
            frame = await asyncio.to_thread(self._get_frame, cap)
            if frame is None:
                break
            await asyncio.sleep(1.0)
            if self.out_queue:
                await self.out_queue.put(frame)
        cap.release()

    def _get_frame(self, cap):
        ret, frame = cap.read()
        if not ret:
            return None
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = PIL.Image.fromarray(frame_rgb)
        img.thumbnail([1024, 1024])
        image_io = io.BytesIO()
        img.save(image_io, format="jpeg")
        image_io.seek(0)
        image_bytes = image_io.read()
        return {"mime_type": "image/jpeg", "data": base64.b64encode(image_bytes).decode()}

    async def _get_screen(self):
        pass 
    async def get_screen(self):
         pass

    async def run(self, start_message=None):
        retry_delay = 1
        is_reconnect = False
        
        while not self.stop_event.is_set():
            try:
                print(f"[ADA DEBUG] [CONNECT] Connecting to Gemini Live API...")
                async with (
                    client.aio.live.connect(model=MODEL, config=config) as session,
                    asyncio.TaskGroup() as tg,
                ):
                    self.session = session

                    self.audio_in_queue = asyncio.Queue()
                    self.out_queue = asyncio.Queue(maxsize=10)

                    tg.create_task(self.send_realtime())
                    tg.create_task(self.listen_audio())
                    # tg.create_task(self._process_video_queue()) # Removed in favor of VAD

                    if self.video_mode == "camera":
                        tg.create_task(self.get_frames())
                    elif self.video_mode == "screen":
                        tg.create_task(self.get_screen())

                    tg.create_task(self.receive_audio())
                    tg.create_task(self.play_audio())

                    # Handle Startup vs Reconnect Logic
                    if not is_reconnect:
                        if start_message:
                            print(f"[ADA DEBUG] [INFO] Sending start message: {start_message}")
                            await self.session.send(input=start_message, end_of_turn=True)
                        
                        # Sync Project State
                        if self.on_project_update and self.project_manager:
                            self.on_project_update(self.project_manager.current_project)
                    
                    else:
                        print(f"[ADA DEBUG] [RECONNECT] Connection restored.")
                        # Restore Context
                        print(f"[ADA DEBUG] [RECONNECT] Fetching recent chat history to restore context...")
                        history = self.project_manager.get_recent_chat_history(limit=10)
                        
                        context_msg = "System Notification: Connection was lost and just re-established. Here is the recent chat history to help you resume seamlessly:\n\n"
                        for entry in history:
                            sender = entry.get('sender', 'Unknown')
                            text = entry.get('text', '')
                            context_msg += f"[{sender}]: {text}\n"
                        
                        context_msg += "\nPlease acknowledge the reconnection to the user (e.g. 'I lost connection for a moment, but I'm back...') and resume what you were doing."
                        
                        print(f"[ADA DEBUG] [RECONNECT] Sending restoration context to model...")
                        await self.session.send(input=context_msg, end_of_turn=True)

                    # Reset retry delay on successful connection
                    retry_delay = 1
                    
                    # Wait until stop event, or until the session task group exits (which happens on error)
                    # Actually, the TaskGroup context manager will exit if any tasks fail/cancel.
                    # We need to keep this block alive.
                    # The original code just waited on stop_event, but that doesn't account for session death.
                    # We should rely on the TaskGroup raising an exception when subtasks fail (like receive_audio).
                    
                    # However, since receive_audio is a task in the group, if it crashes (connection closed), 
                    # the group will cancel others and exit. We catch that exit below.
                    
                    # We can await stop_event, but if the connection dies, receive_audio crashes -> group closes -> we exit `async with` -> restart loop.
                    # To ensure we don't block indefinitely if connection dies silently (unlikely with receive_audio), we just wait.
                    await self.stop_event.wait()

            except asyncio.CancelledError:
                print(f"[ADA DEBUG] [STOP] Main loop cancelled.")
                break
                
            except Exception as e:
                # This catches the ExceptionGroup from TaskGroup or direct exceptions
                print(f"[ADA DEBUG] [ERR] Connection Error: {e}")
                
                if self.stop_event.is_set():
                    break
                
                print(f"[ADA DEBUG] [RETRY] Reconnecting in {retry_delay} seconds...")
                await asyncio.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, 10) # Exponential backoff capped at 10s
                is_reconnect = True # Next loop will be a reconnect
                
            finally:
                # Cleanup before retry
                if hasattr(self, 'audio_stream') and self.audio_stream:
                    try:
                        self.audio_stream.close()
                    except: 
                        pass

def get_input_devices():
    p = pyaudio.PyAudio()
    info = p.get_host_api_info_by_index(0)
    numdevices = info.get('deviceCount')
    devices = []
    for i in range(0, numdevices):
        if (p.get_device_info_by_host_api_device_index(0, i).get('maxInputChannels')) > 0:
            devices.append((i, p.get_device_info_by_host_api_device_index(0, i).get('name')))
    p.terminate()
    return devices

def get_output_devices():
    p = pyaudio.PyAudio()
    info = p.get_host_api_info_by_index(0)
    numdevices = info.get('deviceCount')
    devices = []
    for i in range(0, numdevices):
        if (p.get_device_info_by_host_api_device_index(0, i).get('maxOutputChannels')) > 0:
            devices.append((i, p.get_device_info_by_host_api_device_index(0, i).get('name')))
    p.terminate()
    return devices

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode",
        type=str,
        default=DEFAULT_MODE,
        help="pixels to stream from",
        choices=["camera", "screen", "none"],
    )
    args = parser.parse_args()
    main = AudioLoop(video_mode=args.mode)
    asyncio.run(main.run())