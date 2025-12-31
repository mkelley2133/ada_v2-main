#!/usr/bin/env python3
"""Check Alexa credentials and provide 2FA guidance"""

import os
from dotenv import load_dotenv

load_dotenv()

def check_credentials():
    print('🔍 Checking Alexa Credentials:')

    email = os.getenv('ALEXA_EMAIL')
    password = os.getenv('ALEXA_PASSWORD')

    print(f'📧 Email: {email}')
    print(f'🔑 Password: {"***" + password[-4:] if password and len(password) > 4 else "None"}')
    print()

    if not email or not password:
        print('❌ MISSING CREDENTIALS')
        print('   Add to your .env file:')
        print('   ALEXA_EMAIL=your_amazon_email@example.com')
        print('   ALEXA_PASSWORD=your_amazon_password')
        return False

    print('✅ CREDENTIALS FOUND')
    print()

    # Check for 2FA indicators
    if len(password) < 10:
        print('⚠️  PASSWORD SEEMS SHORT')
        print('   If you have 2FA enabled, use an APP PASSWORD instead.')
        print()

    print('🔐 AMAZON 2FA CHECK:')
    print('   If login fails, you likely need an APP PASSWORD.')
    print()
    print('📱 CREATE APP PASSWORD:')
    print('   1. Visit: https://www.amazon.com/apppasswords')
    print('   2. Sign in to Amazon')
    print('   3. Create app password for "Alfred AI"')
    print('   4. Update .env ALEXA_PASSWORD with app password')
    print()
    print('🧪 TEST AGAIN:')
    print('   python backend/test_alexa.py')
    print()

    return True

if __name__ == "__main__":
    check_credentials()
