# ADA V2 Upgrade Plan

## Current Issues to Fix

### 1. Make Accessible Outside Electron Window
The app currently only works inside the Electron window. To make it accessible via browser on your network:

### Changes needed in `backend/server.py`:
- Change host from `127.0.0.1` to `0.0.0.0` to allow external access
- Update CORS settings for network access

### Changes needed in `electron/main.js`:
- Update to detect external URL access and redirect appropriately

### 2. Make Functionalities More Robust

### Improvements to implement:

#### A. Add System Tray Support
- Minimize to system tray instead of closing
- Quick access menu from tray icon

#### B. Add Global Hotkey Support
- Register global hotkeys for voice activation
- Default: Ctrl+Shift+A to toggle voice

#### C. Improve Error Handling
- Add retry logic for API calls
- Better error messages in UI
- Offline mode detection

#### D. Add Auto-Restart
- Auto-restart backend if it crashes
- Health check monitoring

---

## Implementation Steps

### Step 1: Make Server Accessible (0.0.0.0)

In `backend/server.py`, find the last line and change:

```python
# OLD (line ~695):
uvicorn.run(
    "server:app_socketio", 
    host="127.0.0.1",  # Change this
    port=8000, 
    reload=False
)

# NEW:
uvicorn.run(
    "server:app_socketio", 
    host="0.0.0.0",  # Allow external access
    port=8000, 
    reload=False,
    cors_allowed_origins="*"  # Allow all origins
)
```

### Step 2: Add Vite Network Access

In `vite.config.js`, update to:

```javascript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',  // Allow network access
    port: 5173
  }
})
```

### Step 3: Add System Tray (Optional)

In `electron/main.js`, add system tray functionality:

```javascript
const { app, BrowserWindow, ipcMain, Tray, Menu } = require('electron');
// ... existing code ...

let tray;

function createTray() {
  // Create a simple tray icon
  // Note: You'll need to add an icon file
  const contextMenu = Menu.buildFromTemplate([
    { label: 'Show ADA', click: () => mainWindow.show() },
    { label: 'Start Voice', click: () => mainWindow.webContents.send('start-voice') },
    { type: 'separator' },
    { label: 'Quit', click: () => app.quit() }
  ]);
  
  tray = new Tray('icon.png'); // Add icon.png to electron folder
  tray.setToolTip('ADA V2');
  tray.setContextMenu(contextMenu);
  
  tray.on('click', () => {
    mainWindow.show();
  });
}
```

### Step 4: Add Global Hotkey (Optional)

In `electron/main.js`, add after createWindow():

```javascript
const { globalShortcut } = require('electron');

// Register global hotkey
globalShortcut.register('CommandOrControl+Shift+A', () => {
  console.log('Global hotkey triggered');
  if (mainWindow) {
    mainWindow.webContents.send('toggle-voice');
  }
});
```

---

## Running the Application

### To run with network access:
```bash
# Terminal 1 - Backend
python backend/server.py

# Terminal 2 - Frontend  
npm run dev
```

### To access from other devices on network:
- Find your computer's IP: `ipconfig` (Windows)
- Access: `http://YOUR_IP:5173` (frontend)
- Backend API: `http://YOUR_IP:8000`

---

## Testing Checklist

- [ ] Backend starts without errors
- [ ] Frontend loads at localhost:5173
- [ ] Can access from other device on same network
- [ ] Voice interaction works
- [ ] CAD generation works
- [ ] Smart home devices can be discovered
- [ ] Printer discovery works

---

## Quick Fix - Run Commands

Since command execution is having issues, run these manually in your terminal:

1. **Start the app:**
   ```bash
   cd c:/Users/helic/Desktop/ada_v2-main
   npm run dev
   ```

2. **For network access**, edit `backend/server.py` line ~695:
   ```python
   uvicorn.run(
       "server:app_socketio", 
       host="0.0.0.0",  # Changed from 127.0.0.1
       port=8000, 
       reload=False
   )
   ```

3. **Edit vite.config.js** to add network host:
   ```javascript
   server: {
     host: '0.0.0.0',
     port: 5173
   }
   ```

