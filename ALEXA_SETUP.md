# 🎙️ Amazon Alexa Integration Setup for Alfred

## Overview
Alfred can now control your Amazon Alexa smart home devices! You can turn lights on/off, adjust brightness, change colors, and control other smart devices using voice commands.

## Setup Instructions

### 1. Add Alexa Credentials to .env
Add your Amazon account credentials to the `.env` file in the backend folder:

```bash
# Amazon Alexa Credentials
ALEXA_EMAIL=your_amazon_email@example.com
ALEXA_PASSWORD=your_amazon_password
```

**⚠️ Security Warning:** Make sure your `.env` file is not committed to version control!

### 2. Enable Alexa Permissions
In Alfred's settings (gear icon), enable:
- ✅ "List Alexa Devices" (safe, just shows your devices)
- ✅ "Control Alexa Devices" (allows voice control - use with caution)

### 3. Test the Integration
Run the test script to verify everything works:

```bash
python backend/test_alexa.py
```

## Voice Commands

### Device Control
- **"turn on/off [device name]"**
  - "turn on living room light"
  - "turn off kitchen lamp"

- **"toggle [device name]"**
  - "toggle bedroom light"

### Brightness Control
- **"set [device] brightness to [level]"**
  - "set living room light brightness to 50"

### Color Control (for compatible lights)
- **"set [device] color to [color]"**
  - "set living room light color to blue"
  - "set bedroom lamp color to warm white"

### Device Discovery
- **"list my alexa devices"**
- **"what alexa devices do I have"**

## Supported Devices

Alfred can control any Alexa-compatible smart home device including:
- 💡 Smart lights (Philips Hue, LIFX, etc.)
- 🔌 Smart plugs and switches
- 🌡️ Smart thermostats
- 🔒 Smart locks
- 📺 Smart TVs and entertainment devices
- And many more!

## Examples

```
User: "Turn on the living room light"
Alfred: "Turned on Living Room Light"

User: "Set bedroom lamp brightness to 30"
Alfred: "Set Bedroom Lamp brightness to 30%"

User: "What Alexa devices do I have?"
Alfred: "Found 5 Alexa devices:
- Living Room Light (LIGHT)
- Kitchen Lamp (LIGHT)
- Bedroom Switch (SWITCH)
- Thermostat (THERMOSTAT)
- Front Door Lock (LOCK)"
```

## Troubleshooting

### Authentication Issues
- ✅ Verify email/password are correct
- ✅ Check if 2FA is enabled (may require app password)
- ✅ Ensure Amazon account has Alexa devices

### Device Not Found
- ✅ Use partial names: "turn on kitchen" instead of "kitchen light"
- ✅ Check device names in Alexa app
- ✅ Ensure devices are online and connected

### Permission Errors
- ✅ Enable "Control Alexa Devices" in Alfred settings
- ✅ Restart Alfred after changing permissions

### Rate Limiting
- Alexa API has rate limits - wait a moment between commands
- If rate limited, wait 60 seconds before retrying

## Security Notes

- 🔐 Credentials are stored securely in .env (not committed to git)
- 🚫 Device control permission is disabled by default for safety
- ⚡ All commands require explicit user confirmation
- 📝 Alfred logs all device control actions

## Advanced Features

### Device Groups
Control multiple devices at once:
- "turn on all lights"
- "turn off downstairs lights"

### Scenes and Routines
- "activate goodnight routine"
- "start movie time scene"

### Smart Home Integration
Works alongside existing smart home controls (TP-Link Kasa, etc.)

---

## 🎯 Ready to Control Your Smart Home!

Once set up, you can control your entire smart home ecosystem with natural voice commands through Alfred. No more reaching for apps or remotes - just tell Alfred what you want! 

**Questions?** Check the test script output or verify your Amazon credentials.
