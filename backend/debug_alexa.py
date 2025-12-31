#!/usr/bin/env python3
"""Debug Alexa connection and device discovery"""

import asyncio
import os
from dotenv import load_dotenv
from alexapy import AlexaLogin, AlexaAPI

load_dotenv()

async def debug_alexa():
    print('🔍 Debugging Alexa Connection...')

    email = os.getenv('ALEXA_EMAIL')
    password = os.getenv('ALEXA_PASSWORD')

    if not email or not password:
        print('❌ No credentials found')
        return

    print(f'📧 Email: {email}')

    # Create output directory
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'alexa_cache')
    os.makedirs(output_dir, exist_ok=True)

    def outputpath_func(filename):
        return os.path.join(output_dir, filename)

    try:
        # Initialize login
        login = AlexaLogin(
            url='amazon.com',
            email=email,
            password=password,
            outputpath=outputpath_func
        )

        print('🔐 Attempting login...')
        await login.login()

        print('✅ Login successful')
        print(f'🔑 Customer ID: {login.customer_id}')
        print(f'📱 Device ID: {login.deviceid}')
        print(f'🎫 Access Token: {login.access_token[:20]}...' if login.access_token else '🎫 Access Token: None')

        # Check login status
        logged_in = await login.test_loggedin()
        print(f'📊 Login Status: {logged_in}')

        # Try to get devices using different methods
        print('\n🔍 Testing device discovery methods...')

        # Try the devices property on login
        try:
            devices = login.devices
            print(f'📱 Login.devices property: {len(devices) if devices else 0} devices')
            if devices:
                for device in devices[:3]:  # Show first 3
                    print(f'  - {device.get("name", "Unknown")} ({device.get("type", "unknown")})')
        except Exception as e:
            print(f'❌ Login.devices property error: {e}')

        # Try AlexaAPI initialization and device discovery
        try:
            api = AlexaAPI(device=login.deviceid, login=login)
            print('🔧 AlexaAPI initialized successfully')

            # Try get_devices method
            try:
                devices = await api.get_devices(login=login)
                print(f'📱 API.get_devices() result: {type(devices)}')
                if hasattr(devices, '__len__'):
                    print(f'  Length: {len(devices)}')
                    if len(devices) > 0:
                        print('  Sample devices:')
                        for i, device in enumerate(devices[:3]):
                            name = device.get('name', device.get('accountName', 'Unknown'))
                            device_type = device.get('type', 'unknown')
                            print(f'    {i+1}. {name} ({device_type})')
            except Exception as e:
                print(f'❌ API.get_devices() error: {e}')

            # Try alternative device discovery methods
            try:
                devices_gql = await api.get_devices_gql()
                print(f'📱 API.get_devices_gql() result: {len(devices_gql) if devices_gql else 0} devices')
                if devices_gql and len(devices_gql) > 0:
                    print('  Sample GQL devices:')
                    for i, device in enumerate(devices_gql[:3]):
                        name = device.get('name', device.get('accountName', 'Unknown'))
                        device_type = device.get('type', 'unknown')
                        print(f'    {i+1}. {name} ({device_type})')
            except Exception as e:
                print(f'❌ API.get_devices_gql() error: {e}')

        except Exception as e:
            print(f'❌ AlexaAPI initialization error: {e}')
            print(f'   Device ID: {login.deviceid}')
            print(f'   Login object type: {type(login)}')

    except Exception as e:
        print(f'❌ Login error: {e}')
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_alexa())
