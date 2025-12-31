#!/usr/bin/env python3
"""Test script to check what devices are managed by the currently running Alfred instance"""

import asyncio
import socketio
import json

async def check_running_devices():
    print("🔍 Checking devices managed by running Alfred instance...")

    # Connect to the running Alfred instance
    sio = socketio.AsyncClient()

    @sio.event
    async def connect():
        print("✅ Connected to Alfred")

    @sio.event
    async def disconnect():
        print("❌ Disconnected from Alfred")

    @sio.event
    async def message(data):
        print(f"📨 Message from Alfred: {data}")

    try:
        # Connect to the running server
        await sio.connect('http://127.0.0.1:8000')
        print("🚀 Connected to running Alfred instance")

        # Wait a moment
        await asyncio.sleep(1)

        # Send a message to check devices
        test_message = "list my smart devices"
        print(f"📤 Sending: {test_message}")

        # Emit the message
        await sio.emit('user_input', {'message': test_message})

        # Wait for response
        await asyncio.sleep(3)

    except Exception as e:
        print(f"❌ Failed to connect to Alfred: {e}")
        print("💡 Make sure Alfred is running with 'npm run dev'")

    finally:
        await sio.disconnect()

if __name__ == "__main__":
    asyncio.run(check_running_devices())
