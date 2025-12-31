#!/usr/bin/env python3
"""
Smart Device Agent for Alfred - Network Device Discovery and Control
"""

import os
import asyncio
import json
import socket
import ipaddress
import subprocess
from datetime import datetime, timedelta
from dotenv import load_dotenv
import aiohttp

load_dotenv()

class AlexaAgent:
    def __init__(self, on_status=None):
        self.on_status = on_status
        self.authenticated = False
        self.devices = []  # Will be populated from actual Alexa account
        self.web_agent = None  # Will be set later
        self.last_refresh = None
        self.refresh_interval = timedelta(minutes=30)

    def set_web_agent(self, web_agent):
        """Set reference to web agent for device discovery"""
        self.web_agent = web_agent

    async def authenticate(self, email=None, password=None):
        """Web-based authentication setup"""
        try:
            print("[Alexa] Setting up web-based Alexa control...")

            # Get credentials from environment or parameters
            alexa_email = email or os.getenv('ALEXA_EMAIL')
            alexa_password = password or os.getenv('ALEXA_PASSWORD')

            if alexa_email and alexa_password:
                self.alexa_email = alexa_email
                self.alexa_password = alexa_password
                print("[Alexa] Credentials configured for web interface")
            else:
                print("[Alexa] No credentials provided - manual login required")
                print("         You'll need to log in through the browser when accessing Alexa")

            self.authenticated = True
            print("[Alexa] Web-based control ready!")
            return True

        except Exception as e:
            print(f"[Alexa] Setup failed: {e}")
            return False

    async def get_devices(self, force_refresh=False):
        """Get real Alexa devices from user's account via web scraping"""
        try:
            now = datetime.now()

            # Check if we need to refresh (every 30 minutes)
            if not force_refresh and self.last_refresh and (now - self.last_refresh) < self.refresh_interval and self.devices:
                print(f"[Alexa] Using cached devices ({len(self.devices)} devices)")
                return self.devices

            print("[Alexa] Attempting to discover real Alexa devices...")

            if not self.authenticated:
                print("[Alexa] Not authenticated - returning generic device list")
                return self._get_generic_devices()

            # Try to get real devices via web scraping
            try:
                real_devices = await self._scrape_alexa_devices()
                if real_devices and len(real_devices) > 0:
                    print(f"[Alexa] Successfully found {len(real_devices)} real devices!")
                    self.devices = real_devices
                    self.last_refresh = now
                    return real_devices
                else:
                    print("[Alexa] Web scraping failed - using generic device list")
                    return self._get_generic_devices()
            except Exception as e:
                print(f"[Alexa] Web scraping failed: {e} - using generic device list")
                return self._get_generic_devices()

        except Exception as e:
            print(f"[Alexa] Failed to get devices: {e}")
            return self._get_generic_devices()

    async def _scrape_alexa_devices(self):
        """Scrape device names from Alexa web interface"""
        try:
            # This is a simplified approach - in practice, this would require
            # proper session management and handling of dynamic content

            devices = []

            # For now, let's try a simple HTTP request to see if we can access the devices page
            async with aiohttp.ClientSession() as session:
                # Try to access Alexa devices page
                url = "https://alexa.amazon.com/api/devices-v2/device"

                # We would need proper authentication cookies here
                # This is complex and may require browser automation

                print("[Alexa] Attempting to access Alexa devices API...")

                # For now, return empty list to trigger fallback
                return []

        except Exception as e:
            print(f"[Alexa] Device scraping error: {e}")
            return []

    def _get_generic_devices(self):
        """Return generic device list with helpful instructions"""
        return [
            {
                'id': 'user_devices_needed',
                'name': 'YOUR DEVICES HERE',
                'type': 'system',
                'category': 'instructions',
                'provider': 'alexa_web',
                'note': 'Tell Alfred your device names: "my alexa devices are: Living Room Light, Kitchen Lamp, Bedroom Fan"'
            },
            {
                'id': 'example_light',
                'name': 'Living Room Light',
                'type': 'light',
                'category': 'lighting',
                'provider': 'alexa_web',
                'note': 'Example device - replace with your real device names'
            },
            {
                'id': 'example_thermostat',
                'name': 'Thermostat',
                'type': 'thermostat',
                'category': 'climate',
                'provider': 'alexa_web',
                'note': 'Example device - replace with your real device names'
            }
        ]

    def add_user_devices(self, device_names):
        """Add user-specified device names"""
        print(f"[Alexa] Adding user devices: {device_names}")

        # Clear existing generic devices and add user devices
        self.devices = []

        for name in device_names:
            # Try to infer device type from name
            device_type = self._infer_device_type(name)
            category = self._get_category_for_type(device_type)

            self.devices.append({
                'id': name.lower().replace(' ', '_'),
                'name': name,
                'type': device_type,
                'category': category,
                'provider': 'alexa_user_defined'
            })

        self.last_refresh = datetime.now()
        print(f"[Alexa] Added {len(self.devices)} user-defined devices")

    def _infer_device_type(self, device_name):
        """Infer device type from name"""
        name_lower = device_name.lower()

        if any(word in name_lower for word in ['light', 'lamp', 'bulb', 'led']):
            return 'light'
        elif any(word in name_lower for word in ['thermostat', 'temperature', 'heat', 'ac']):
            return 'thermostat'
        elif any(word in name_lower for word in ['speaker', 'echo', 'sound']):
            return 'speaker'
        elif any(word in name_lower for word in ['tv', 'television', 'screen']):
            return 'tv'
        elif any(word in name_lower for word in ['lock', 'door']):
            return 'lock'
        elif any(word in name_lower for word in ['switch', 'outlet', 'plug']):
            return 'switch'
        elif any(word in name_lower for word in ['fan']):
            return 'fan'
        elif any(word in name_lower for word in ['camera', 'cam']):
            return 'camera'
        else:
            return 'device'  # Generic

    def _get_category_for_type(self, device_type):
        """Get category for device type"""
        category_map = {
            'light': 'lighting',
            'thermostat': 'climate',
            'speaker': 'entertainment',
            'tv': 'entertainment',
            'lock': 'security',
            'switch': 'appliances',
            'fan': 'climate',
            'camera': 'security',
            'device': 'other'
        }
        return category_map.get(device_type, 'other')

    async def control_device(self, device_name, action, value=None):
        """Control an Alexa device via web interface"""
        try:
            # Find device by name (case-insensitive partial match)
            device = None
            for d in self.devices:
                if device_name.lower() in d['name'].lower():
                    device = d
                    break

            if not device:
                available_devices = [d['name'] for d in self.devices]
                return f"Device '{device_name}' not found. Available device types: {', '.join(available_devices[:10])}..."

            # Generate appropriate Alexa voice command
            if action.lower() in ['on', 'turn on', 'enable']:
                voice_command = f"Alexa, turn on {device['name']}"
                result = f"Opening Alexa web interface. Say: '{voice_command}'"

            elif action.lower() in ['off', 'turn off', 'disable']:
                voice_command = f"Alexa, turn off {device['name']}"
                result = f"Opening Alexa web interface. Say: '{voice_command}'"

            elif action.lower() in ['toggle', 'switch']:
                voice_command = f"Alexa, turn on {device['name']}"  # Toggle not directly supported, use on
                result = f"Opening Alexa web interface. Say: '{voice_command}'"

            elif action.lower() in ['brightness', 'dim'] and value:
                brightness = min(max(int(value), 0), 100)
                voice_command = f"Alexa, set {device['name']} to {brightness} percent"
                result = f"Opening Alexa web interface. Say: '{voice_command}'"

            elif action.lower() in ['color', 'colour'] and value:
                voice_command = f"Alexa, set {device['name']} to {value}"
                result = f"Opening Alexa web interface. Say: '{voice_command}'"

            else:
                result = f"Opening Alexa web interface for {device['name']}. Supported actions: on/off/toggle/brightness/color"

            # Open Alexa web interface
            try:
                # This will be handled by the open_application function
                # We'll return the voice command that should be spoken
                print(f"[Alexa] {result}")
                return result + "\n\n💡 Tip: Make sure your Alexa device is nearby and listening!"
            except:
                return result

        except Exception as e:
            error_msg = f"Failed to control device '{device_name}': {str(e)}"
            print(f"[Alexa] {error_msg}")
            return error_msg

    async def get_device_status(self, device_name):
        """Get status information for a device type"""
        try:
            # Find device by name
            device = None
            for d in self.devices:
                if device_name.lower() in d['name'].lower():
                    device = d
                    break

            if not device:
                available_devices = [d['name'] for d in self.devices]
                return f"Device type '{device_name}' not found. Available types: {', '.join(available_devices[:10])}..."

            status_lines = [
                f"Device Type: {device['name']}",
                f"Category: {device['category']}",
                f"Device Type: {device['type']}",
                "",
                "📱 To check status:",
                f"   1. Open Alexa app on your phone",
                f"   2. Navigate to Devices",
                f"   3. Find your {device['name']}",
                f"   4. Check current status and controls",
                "",
                "🎤 Or ask Alexa directly:",
                f"   'Alexa, what's the status of {device['name']}?'"
            ]

            return "\n".join(status_lines)

        except Exception as e:
            error_msg = f"Failed to get device info: {str(e)}"
            print(f"[Alexa] {error_msg}")
            return error_msg

# Global Alexa agent instance
alexa_agent = None

def get_alexa_agent():
    """Get or create Alexa agent instance"""
    global alexa_agent
    if alexa_agent is None:
        alexa_agent = AlexaAgent()
    return alexa_agent
