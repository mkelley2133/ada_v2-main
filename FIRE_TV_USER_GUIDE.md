# Alfred Fire TV Control - User Guide

## 🎬 Voice Commands for Your Insignia Fire TV

### Basic TV Control
- **"Turn on/off the TV"** → Toggles power
- **"TV home"** → Home button
- **"TV back"** → Back button
- **"TV enter"** or **"OK on TV"** → Select/Enter

### Navigation
- **"TV up/down/left/right"** → Arrow keys
- **"Scroll up/down on TV"** → Navigate menus

### Volume Control
- **"Volume up/down on TV"** → Adjust volume
- **"Mute/unmute TV"** → Volume mute toggle

### Apps & Streaming
- **"Open Netflix on TV"** → Launch Netflix
- **"Watch YouTube on TV"** → Launch YouTube
- **"Open Prime Video"** → Launch Amazon Prime Video
- **"Watch Hulu"** → Launch Hulu
- **"Disney Plus on TV"** → Launch Disney+
- **"HBO Max on TV"** → Launch HBO Max
- **"Play Spotify on TV"** → Launch Spotify

## 🔧 Setup Requirements

### 1. Enable ADB Debugging on Fire TV
1. Go to **Settings** → **My Fire TV** → **Developer Options**
2. Turn ON **ADB Debugging**
3. Turn ON **Apps from Unknown Sources** (if needed)
4. Note: Fire TV must be on same WiFi network as your computer

### 2. Network Configuration
- **TV IP:** `10.148.80.115`
- **Port:** `5555` (ADB default)
- **Subnet:** `10.148.80.0/22`

### 3. Add TV to Alfred
Say: **"Add manual device with IP 10.148.80.115, device type streaming device, name Insignia Fire TV"**

## 🏠 Smart Home Integration

### Add Your Network Subnet
Say: **"Add scan subnet 10.148.80.0/22"**

### Add Your Other Devices
- **Echo Dot:** "Add manual device IP 10.148.80.116, type smart speaker, name Amazon Echo Dot"
- **Smart Bulbs:** "Add manual device IP 10.148.80.111, type smart bulb, name Living Room Light"

## 📱 Alfred's Response Style

Alfred will respond like a proper butler:
- ✅ **Success:** "Right away, Master. Opening Netflix on the Insignia TV now."
- ❌ **Error:** "It appears the TV is unreachable on the network. Please ensure ADB debugging is enabled."

## 🔍 Troubleshooting

### TV Not Responding
1. Check if TV is powered on
2. Verify ADB debugging is enabled
3. Confirm same WiFi network
4. Try: "adb connect 10.148.80.115:5555" in terminal

### Alfred Can't Find Commands
- Ensure permissions are enabled in Settings
- Check that TV is added as a managed device
- Say: "List my smart devices" to verify

### Network Issues
- Your computer: `10.148.100.242` (Redpoint Guest)
- TV subnet: `10.148.80.0/22` (Gateway: `10.148.80.1`)
- Ensure both networks can communicate

## 🎯 Quick Reference

### Most Used Commands:
1. "Turn on TV"
2. "Open Netflix on TV"
3. "Volume up on TV"
4. "TV home"

### Setup Checklist:
- [ ] ADB debugging enabled on TV
- [ ] TV added to Alfred
- [ ] Subnet added for scanning
- [ ] Other devices added
- [ ] Test basic commands

---

**Remember:** Always address Alfred politely, and he'll manage your home entertainment like a true butler! 🎩✨
