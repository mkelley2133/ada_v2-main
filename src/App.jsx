import React, { useEffect, useState, useRef } from 'react';
import io from 'socket.io-client';

import Visualizer from './components/Visualizer';
import TopAudioBar from './components/TopAudioBar';
import CadWindow from './components/CadWindow';
import BrowserWindow from './components/BrowserWindow';
import ChatModule from './components/ChatModule';
import ToolsModule from './components/ToolsModule';
import WorkoutTracker from './components/WorkoutTracker';
import { Mic, MicOff, Settings, X, Minus, Power, Video, VideoOff, Layout, Hand, Clock, Dumbbell } from 'lucide-react';
import { FilesetResolver, HandLandmarker } from '@mediapipe/tasks-vision';
// MemoryPrompt removed - memory is now actively saved to project
import ConfirmationPopup from './components/ConfirmationPopup';
import AuthLock from './components/AuthLock';
import SettingsWindow from './components/SettingsWindow';
import SketchConverter from './components/SketchConverter';
import FitnessGaming from './components/FitnessGaming';
import PerformanceMonitor from './components/PerformanceMonitor';
import AROverlay from './components/AROverlay';
import AIFormAnalyzer from './components/AIFormAnalyzer';
import HandTrackingCanvas from './components/HandTrackingCanvas';
import VoiceCommandSystem from './components/VoiceCommandSystem';



const socket = io('http://localhost:8000');
const { ipcRenderer } = window.require('electron');

// Global functions for voice command system
window.toggleVoiceCommandSystem = () => setShowVoiceCommandSystem(prev => !prev);
window.toggleAIFormAnalyzer = () => setShowAIFormAnalyzer(prev => !prev);
window.togglePerformanceMonitor = () => setShowPerformanceMonitor(prev => !prev);
window.toggleAROverlay = () => setShowAROverlay(prev => !prev);
window.toggleFitnessGaming = () => setShowFitnessGaming(prev => !prev);
window.toggleWorkoutTracker = () => setShowWorkoutTracker(prev => !prev);
window.switchExercise = (exercise) => {
    // This would be connected to the workout tracker
    console.log('Switching to exercise:', exercise);
};
window.adjustDifficulty = (direction) => {
    // This would be connected to the fitness gaming
    console.log('Adjusting difficulty:', direction);
};
window.showStats = () => {
    // This would show workout statistics
    console.log('Showing statistics');
};
window.minimizeAllWindows = () => {
    // This would minimize all windows
    console.log('Minimizing all windows');
};
window.restoreAllWindows = () => {
    // This would restore all windows
    console.log('Restoring all windows');
};

function App() {
    const [status, setStatus] = useState('Disconnected');
    const [socketConnected, setSocketConnected] = useState(socket.connected); // Track socket connection reactively
    // Auth State
    const [isAuthenticated, setIsAuthenticated] = useState(() => {
        // Optimistically assume authenticated if face auth is NOT enabled
        return localStorage.getItem('face_auth_enabled') !== 'true';
    });

    // Initialize from LocalStorage to prevent flash of UI
    const [isLockScreenVisible, setIsLockScreenVisible] = useState(() => {
        const saved = localStorage.getItem('face_auth_enabled');
        // If saved is 'true', we MUST start locked.
        // If 'false' or null (default off), we start unlocked.
        return saved === 'true';
    });

    // Local state for tracking settings, also init from local storage
    const [faceAuthEnabled, setFaceAuthEnabled] = useState(() => {
        return localStorage.getItem('face_auth_enabled') === 'true';
    });

    // Alfred UI: permanently disable face auth / lock screen.
    useEffect(() => {
        localStorage.setItem('face_auth_enabled', 'false');
        setFaceAuthEnabled(false);
        setIsAuthenticated(true);
        setIsLockScreenVisible(false);
    }, []);


    const [isConnected, setIsConnected] = useState(true); // Power state DEFAULT ON
    const [isMuted, setIsMuted] = useState(true); // Mic state DEFAULT MUTED
    const [isVideoOn, setIsVideoOn] = useState(false); // Video state
    const [messages, setMessages] = useState([]);

    // Chat input (ChatModule)
    const [inputValue, setInputValue] = useState('');

    // Tool confirmation modal
    const [confirmationRequest, setConfirmationRequest] = useState(null);

    // CAD window state
    const [showCadWindow, setShowCadWindow] = useState(false);
    const [cadData, setCadData] = useState(null);
    const [cadThoughts, setCadThoughts] = useState('');
    const [cadRetryInfo, setCadRetryInfo] = useState({});

    // Browser window state
    const [showBrowserWindow, setShowBrowserWindow] = useState(false);
    const [browserData, setBrowserData] = useState({ image: null, logs: [] });

    // Sketch Converter window state
    const [showSketchConverter, setShowSketchConverter] = useState(false);

    // Fitness Gaming window state
    const [showFitnessGaming, setShowFitnessGaming] = useState(false);

    // Performance Monitor window state
    const [showPerformanceMonitor, setShowPerformanceMonitor] = useState(false);

    // AR Overlay window state
    const [showAROverlay, setShowAROverlay] = useState(false);

    // Hand Tracking Canvas window state
    const [showHandTrackingCanvas, setShowHandTrackingCanvas] = useState(false);

    // Voice Command System window state
    const [showVoiceCommandSystem, setShowVoiceCommandSystem] = useState(false);

    // AI Form Analyzer window state
    const [showAIFormAnalyzer, setShowAIFormAnalyzer] = useState(false);

    const [currentTime, setCurrentTime] = useState(new Date()); // Live clock
    const [isInitializing, setIsInitializing] = useState(true); // Jarvis boot sequence

    // Fallback: Hide boot screen after 5 seconds regardless
    useEffect(() => {
        const fallbackTimer = setTimeout(() => {
            if (isInitializing) {
                console.log("JARVIS: Fallback - hiding boot screen");
                setIsInitializing(false);
                addMessage('Alfred', 'Systems online, Sir. Some features may still be initializing.');
            }
        }, 5000);

        return () => clearTimeout(fallbackTimer);
    }, [isInitializing]);


    // RESTORED STATE
    const [aiAudioData, setAiAudioData] = useState(new Array(64).fill(0));
    const [micAudioData, setMicAudioData] = useState(new Array(32).fill(0));
    const [audioLevel, setAudioLevel] = useState(0);
    const [fps, setFps] = useState(0);

    // Device states - microphones, speakers, webcams
    const [micDevices, setMicDevices] = useState([]);
    const [speakerDevices, setSpeakerDevices] = useState([]);
    const [webcamDevices, setWebcamDevices] = useState([]);

    // Selected device IDs - restored from localStorage
    const [selectedMicId, setSelectedMicId] = useState(() => localStorage.getItem('selectedMicId') || '');
    const [selectedSpeakerId, setSelectedSpeakerId] = useState(() => localStorage.getItem('selectedSpeakerId') || '');
    const [selectedWebcamId, setSelectedWebcamId] = useState(() => localStorage.getItem('selectedWebcamId') || '');
    const [showSettings, setShowSettings] = useState(false);
    const [currentProject, setCurrentProject] = useState('default');

    // Workout Tracker State
    const [showWorkoutTracker, setShowWorkoutTracker] = useState(false);
    const [workoutExercise, setWorkoutExercise] = useState('pushups');

    // Modular Mode State
    const [isModularMode, setIsModularMode] = useState(false);
    const [elementPositions, setElementPositions] = useState({
        video: { x: 40, y: 80 }, // Initial positions (approximate)
        visualizer: { x: window.innerWidth / 2, y: window.innerHeight / 2 - 150 },
        chat: { x: window.innerWidth / 2, y: window.innerHeight / 2 + 100 },
        cad: { x: window.innerWidth / 2 + 300, y: window.innerHeight / 2 },
        browser: { x: window.innerWidth / 2 - 300, y: window.innerHeight / 2 },
        sketchConverter: { x: window.innerWidth / 2, y: window.innerHeight / 2 },
        fitnessGaming: { x: window.innerWidth / 2 - 200, y: window.innerHeight / 2 },
        performanceMonitor: { x: window.innerWidth / 2 + 200, y: window.innerHeight / 2 - 100 },
        arOverlay: { x: window.innerWidth / 2 - 100, y: window.innerHeight / 2 - 100 },
        handTrackingCanvas: { x: window.innerWidth / 2 - 300, y: window.innerHeight / 2 - 100 },
        voiceCommandSystem: { x: window.innerWidth / 2, y: window.innerHeight / 2 - 50 },
        aiFormAnalyzer: { x: window.innerWidth / 2, y: window.innerHeight / 2 + 100 },
        tools: { x: window.innerWidth / 2, y: window.innerHeight - 100 } // Fixed bottom OFFSET
    });

    const [elementSizes, setElementSizes] = useState({
        visualizer: { w: 550, h: 350 },
        chat: { w: 550, h: 220 },
        tools: { w: 500, h: 80 }, // Approx
        cad: { w: 400, h: 400 },
        browser: { w: 550, h: 380 },
        video: { w: 320, h: 180 },
        sketchConverter: { w: 600, h: 500 },
        fitnessGaming: { w: 800, h: 600 },
        performanceMonitor: { w: 700, h: 500 },
        arOverlay: { w: 800, h: 600 },
        voiceCommandSystem: { w: 900, h: 650 },
        aiFormAnalyzer: { w: 900, h: 650 }
    });
    const [activeDragElement, setActiveDragElement] = useState(null);

    // Z-Index Stacking Order (last element = highest z-index)
    const [zIndexOrder, setZIndexOrder] = useState([
        'visualizer', 'chat', 'tools', 'video', 'cad', 'browser', 'sketchConverter', 'fitnessGaming', 'performanceMonitor', 'arOverlay', 'aiFormAnalyzer', 'handTrackingCanvas', 'voiceCommandSystem'
    ]);

    // Hand Control State
    const [cursorPos, setCursorPos] = useState({ x: 0, y: 0 });
    const [isPinching, setIsPinching] = useState(false);
    const [isHandTrackingEnabled, setIsHandTrackingEnabled] = useState(false); // DEFAULT OFF
    const [isGlobalHandMode, setIsGlobalHandMode] = useState(false); // Global desktop clicks
    const [handTrackingPerformance, setHandTrackingPerformance] = useState('balanced'); // 'performance', 'balanced', 'quality'
    const [handDetected, setHandDetected] = useState(false); // Track if hand is currently detected
    const [cursorSensitivity, setCursorSensitivity] = useState(2.0);
    const [isCameraFlipped, setIsCameraFlipped] = useState(false); // Gesture control camera flip

    // Local AI (Ollama) toggle for typed chat
    const [localAiEnabled, setLocalAiEnabled] = useState(() => localStorage.getItem('local_ai_enabled') === 'true');

    // Refs for Loop Access (Avoiding Closure Staleness)
    const isHandTrackingEnabledRef = useRef(false); // DEFAULT OFF
    const isGlobalHandModeRef = useRef(false);
    const cursorSensitivityRef = useRef(2.0);
    const isCameraFlippedRef = useRef(false);
    const handLandmarksRef = useRef(null); // Store latest hand landmarks for skeleton drawing
    const handLandmarkerRef = useRef(null);
    const handLandmarkerInitPromiseRef = useRef(null);
    const cursorTrailRef = useRef([]); // Stores last N positions for trail
    const [ripples, setRipples] = useState([]); // Visual ripples on click

    // Web Audio Context for Mic Visualization
    const audioContextRef = useRef(null);
    const analyserRef = useRef(null);
    const sourceRef = useRef(null);
    const animationFrameRef = useRef(null);

    // Video Refs
    const videoRef = useRef(null);
    const canvasRef = useRef(null);
    const transmissionCanvasRef = useRef(null); // Dedicated canvas for resizing payload
    const videoIntervalRef = useRef(null);
    const lastFrameTimeRef = useRef(0);
    const frameCountRef = useRef(0);
    const lastVideoTimeRef = useRef(-1);

    // Ref to track video state for the loop (avoids closure staleness)
    const isVideoOnRef = useRef(false);
    const isModularModeRef = useRef(false);
    const elementPositionsRef = useRef(elementPositions);
    const activeDragElementRef = useRef(null);
    const lastActiveDragElementRef = useRef(null);
    const lastCursorPosRef = useRef({ x: 0, y: 0 });
    const lastWristPosRef = useRef({ x: 0, y: 0 }); // For stable fist gesture tracking

    // Smoothing and Snapping Refs
    const smoothedCursorPosRef = useRef({ x: 0, y: 0 });
    const snapStateRef = useRef({ isSnapped: false, element: null, snapPos: { x: 0, y: 0 } });

    // Performance throttles for hand-tracking UI updates
    const lastCursorRenderMsRef = useRef(0);
    const lastSnapScanMsRef = useRef(0);
    const cursorPosRef = useRef({ x: 0, y: 0 });
    const handDetectedRef = useRef(false);
    const isPinchingRef = useRef(false);
    const isFistingRef = useRef({ isFisting: false }); // Track closed-fist state

    // Mouse Drag Refs
    const dragOffsetRef = useRef({ x: 0, y: 0 });
    const isDraggingRef = useRef(false);

    // Update refs when state changes
    useEffect(() => {
        isModularModeRef.current = isModularMode;
        elementPositionsRef.current = elementPositions;
        isHandTrackingEnabledRef.current = isHandTrackingEnabled;
        isGlobalHandModeRef.current = isGlobalHandMode;
        cursorSensitivityRef.current = cursorSensitivity;
        isCameraFlippedRef.current = isCameraFlipped;
        console.log("[Ref Sync] Camera flipped ref updated to:", isCameraFlipped);
    }, [isModularMode, elementPositions, isHandTrackingEnabled, isGlobalHandMode, cursorSensitivity, isCameraFlipped]);

    useEffect(() => {
        localStorage.setItem('local_ai_enabled', localAiEnabled);
    }, [localAiEnabled]);

    // Live Clock Update
    useEffect(() => {
        const timer = setInterval(() => {
            setCurrentTime(new Date());
        }, 1000);
        return () => clearInterval(timer);
    }, []);

    // Centering Logic (Startup & Resize)
    useEffect(() => {
        const centerElements = () => {
            const width = window.innerWidth;
            const height = window.innerHeight;

            // Calculate available vertical space
            // Tools is fixed at bottom ~100px space
            const toolsY = height - 100;
            // ToolsModule uses translate(-50%, -50%). So its Center Y.
            // Let's reserve bottom 140px for tools to be safe and float it nicely.
            const toolsCenterY = height - 100;

            const gap = 20;

            // Chat: Anchor is Top-Center (translate(-50%, 0)).
            // We want Chat Bottom to be above Tools Top.
            // Tools Top = toolsCenterY - (ToolsHeight/2) approx 40 = height - 140;
            const chatBottomLimit = height - 140;

            // Dynamic Height Calculation to fit screen
            // Standard Heights
            let vizH = 400;
            let chatH = 250;
            const topBarHeight = 60;

            // Total needed: TopBar + Viz + Gap + Chat + Gap + Tools (140 reserved)
            const totalNeeded = topBarHeight + vizH + gap + chatH + gap + 140;

            if (height < totalNeeded) {
                // Scale down
                const available = height - topBarHeight - 140 - (gap * 2);
                // Allocate 60% to Viz, 40% to Chat
                vizH = available * 0.6;
                chatH = available * 0.4;
            }

            // Positions
            // Visualizer (Center Anchored)
            // Top of Viz = TopBarHeight. Center = TopBarHeight + VizH/2
            const vizY = topBarHeight + (vizH / 2); // Removed buffer

            // Chat (Top Anchored)
            // Top of Chat = TopBarHeight + VizH + Gap
            const chatY = topBarHeight + vizH + gap;

            setElementSizes(prev => ({
                ...prev,
                visualizer: { w: Math.min(600, width * 0.8), h: vizH },
                chat: { w: Math.min(600, width * 0.9), h: chatH }
            }));

            setElementPositions(prev => ({
                ...prev,
                visualizer: {
                    x: width / 2,
                    y: vizY
                },
                chat: {
                    x: width / 2,
                    y: chatY
                },
                tools: {
                    x: width / 2,
                    y: toolsCenterY
                }
            }));
        };

        // Center on mount
        centerElements();

        // Center on resize
        window.addEventListener('resize', centerElements);
        return () => window.removeEventListener('resize', centerElements);
    }, []);

    // Utility: Clamp position to viewport so component stays fully visible
    const clampToViewport = (pos, size) => {
        const margin = 10;
        const topBarHeight = 60;
        const width = window.innerWidth;
        const height = window.innerHeight;

        return {
            x: Math.max(size.w / 2 + margin, Math.min(width - size.w / 2 - margin, pos.x)),
            y: Math.max(size.h / 2 + margin + topBarHeight, Math.min(height - size.h / 2 - margin, pos.y))
        };
    };

    // Utility: Get z-index for an element based on stacking order
    const getZIndex = (id) => {
        const baseZ = 30; // Above background elements
        const index = zIndexOrder.indexOf(id);
        return baseZ + (index >= 0 ? index : 0);
    };

    // Utility: Bring element to front (highest z-index)
    const bringToFront = (id) => {
        setZIndexOrder(prev => {
            const filtered = prev.filter(el => el !== id);
            return [...filtered, id]; // Move to end = highest z-index
        });
    };

    // Ref to track if model has been auto-connected (prevents duplicate connections)
    const hasAutoConnectedRef = useRef(false);

    // Jarvis-like Auto-Connect: Always ready to serve
    useEffect(() => {
        console.log("Jarvis auto-connect check:", {
            isConnected,
            isAuthenticated,
            socketConnected,
            micDevicesCount: micDevices.length,
            hasAutoConnected: hasAutoConnectedRef.current
        });

        // Jarvis is always ready - connect immediately when possible
        if (!isConnected && isAuthenticated && socketConnected && micDevices.length > 0 && !hasAutoConnectedRef.current) {
            console.log("JARVIS: Initializing systems...");
            hasAutoConnectedRef.current = true;

            // Initialize all systems
            // Connect to voice system immediately
            const timer = setTimeout(() => {
                const index = micDevices.findIndex(d => d.deviceId === selectedMicId);
                const queryDevice = micDevices.find(d => d.deviceId === selectedMicId);
                const deviceName = queryDevice ? queryDevice.label : null;
                console.log("Jarvis connecting with device:", deviceName, "Index:", index);

                setStatus('Systems Online');
                setStatus('Initializing Alfred...');
                socket.emit('start_audio', {
                    device_index: index >= 0 ? index : null,
                    device_name: deviceName,
                    muted: false // Jarvis is never muted by default
                });
                setIsConnected(true);
                setIsMuted(false); // Always start ready to listen
                console.log("JARVIS: All systems operational");

                // Jarvis greeting with system status
                setTimeout(() => {
                    setIsInitializing(false); // Hide boot screen after 2 seconds

                    let statusMessage = 'Systems online and ready, Sir. ';

                    // Add contextual information
                    const features = [];

                    if (features.length > 0) {
                        statusMessage += `I have detected ${', '.join(features)} at your disposal. `;
                    }

                    statusMessage += 'At your service, Sir. What can I help you accomplish today?';
                    addMessage('Alfred', statusMessage);
                }, 1500); // Show boot screen for 1.5 seconds
            }, 300); // Faster startup
        }
    }, [isConnected, isAuthenticated, socketConnected, micDevices, selectedMicId]);

    useEffect(() => {
        // Socket IO Setup
        socket.on('connect', () => {
            setStatus('Connected');
            setSocketConnected(true);
            console.log('[Socket] Connected to backend');
            socket.emit('get_settings');
        });
        socket.on('disconnect', () => {
            setStatus('Disconnected');
            setSocketConnected(false);
            console.log('[Socket] Disconnected from backend');
        });
        socket.on('connect_error', (error) => {
            console.error('[Socket] Connection error:', error);
            setStatus('Connection Error');
            setSocketConnected(false);
        });
        socket.on('reconnect', (attemptNumber) => {
            console.log(`[Socket] Reconnected after ${attemptNumber} attempts`);
            setStatus('Connected');
            setSocketConnected(true);
        });
        socket.on('reconnect_attempt', (attemptNumber) => {
            console.log(`[Socket] Reconnection attempt ${attemptNumber}`);
            setStatus('Reconnecting...');
        });
        socket.on('reconnect_failed', () => {
            console.error('[Socket] Failed to reconnect');
            setStatus('Connection Failed');
            setSocketConnected(false);
        });
        socket.on('status', (data) => {
            addMessage('System', data.msg);
            // Update status bar based on backend messages
            if (data.msg === 'Alfred Started') {
                setStatus('Alfred Online');
            } else if (data.msg === 'Alfred Stopped') {
                setStatus('Connected');
            }
        });
        socket.on('audio_data', (data) => {
            setAiAudioData(data.data);
            // Extract audio level from the data (assuming it's the first value)
            if (data.data && data.data.length > 0) {
                setAudioLevel(data.data[0]); // Use first audio sample as level
            }
        });
        socket.on('auth_status', (data) => {
            console.log("Auth Status:", data);
            const authed = !!(data && data.authenticated);
            setIsAuthenticated(true);
            setIsLockScreenVisible(false);
        });

        socket.on('settings', (settings) => {
            console.log("[Settings] Received:", settings);
            if (!settings) return;

            if (typeof settings.face_auth_enabled !== 'undefined') {
                setFaceAuthEnabled(false);
                localStorage.setItem('face_auth_enabled', 'false');
                setIsLockScreenVisible(false);
            }

            if (typeof settings.camera_flipped !== 'undefined') {
                setIsCameraFlipped(settings.camera_flipped);
            }

            if (typeof settings.local_ai_enabled !== 'undefined') {
                setLocalAiEnabled(settings.local_ai_enabled);
            }

            if (settings.tool_permissions) {
                console.log("[Settings] Tool permissions updated:", settings.tool_permissions);
            }
        });

        // CAD data payload (STL/base64/etc)
        socket.on('cad_data', (data) => {
            console.log("Received CAD Data:", data?.format);
            setCadData(data);
            setCadThoughts('');
            setShowCadWindow(true);
        });

        // CAD status / retry info
        socket.on('cad_status', (data) => {
            console.log("Received CAD Status:", data);
            if (data && typeof data === 'object') {
                setCadRetryInfo(data);
            }
        });

        // Streaming CAD thoughts
        socket.on('cad_thought', (data) => {
            if (data && data.text) {
                setCadThoughts(prev => prev + data.text);
            }
        });

        // Browser agent frames/logs
        socket.on('browser_frame', (data) => {
            setBrowserData({
                image: data?.image || null,
                logs: data?.log || data?.logs || []
            });
            setShowBrowserWindow(true);
        });

        socket.on('transcription', (data) => {
            setMessages(prev => {
                const lastMsg = prev[prev.length - 1];

                // If the last message is from the same sender, append the chunk
                if (lastMsg && lastMsg.sender === data.sender) {
                    // Create a NEW object instead of mutating (prevents React StrictMode duplication)
                    return [
                        ...prev.slice(0, -1),
                        {
                            ...lastMsg,
                            text: lastMsg.text + data.text
                        }
                    ];
                } else {
                    // New message block
                    return [...prev, {
                        sender: data.sender,
                        text: data.text,
                        time: new Date().toLocaleTimeString()
                    }];
                }
            });
        });

        // Handle tool confirmation requests
        socket.on('tool_confirmation_request', (data) => {
            console.log("Received Confirmation Request:", data);
            setConfirmationRequest(data);
        });

        socket.on('error', (data) => {
            if (data && data.msg) {
                addMessage('System', data.msg);
            }
        });




        // Get All Media Devices (Microphones, Speakers, Webcams)
        navigator.mediaDevices.enumerateDevices().then(devs => {
            const audioInputs = devs.filter(d => d.kind === 'audioinput');
            const audioOutputs = devs.filter(d => d.kind === 'audiooutput');
            const videoInputs = devs.filter(d => d.kind === 'videoinput');

            setMicDevices(audioInputs);
            setSpeakerDevices(audioOutputs);
            setWebcamDevices(videoInputs);

            // Restore saved microphone or use first available
            const savedMicId = localStorage.getItem('selectedMicId');
            if (savedMicId && audioInputs.some(d => d.deviceId === savedMicId)) {
                setSelectedMicId(savedMicId);
            } else if (audioInputs.length > 0) {
                setSelectedMicId(audioInputs[0].deviceId);
            }

            // Restore saved speaker or use first available
            const savedSpeakerId = localStorage.getItem('selectedSpeakerId');
            if (savedSpeakerId && audioOutputs.some(d => d.deviceId === savedSpeakerId)) {
                setSelectedSpeakerId(savedSpeakerId);
            } else if (audioOutputs.length > 0) {
                setSelectedSpeakerId(audioOutputs[0].deviceId);
            }

            // Restore saved webcam or use first available
            const savedWebcamId = localStorage.getItem('selectedWebcamId');
            if (savedWebcamId && videoInputs.some(d => d.deviceId === savedWebcamId)) {
                setSelectedWebcamId(savedWebcamId);
            } else if (videoInputs.length > 0) {
                setSelectedWebcamId(videoInputs[0].deviceId);
            }
        });

        // Initialize Hand Landmarker
        const initHandLandmarker = async () => {
            try {
                console.log("Initializing HandLandmarker...");

                // Check camera permissions first
                console.log("Checking camera permissions...");
                try {
                    if (navigator.permissions && navigator.permissions.query) {
                        const permissionStatus = await navigator.permissions.query({ name: 'camera' });
                        if (permissionStatus && permissionStatus.state === 'denied') {
                            throw new Error("Camera permission denied. Please allow camera access in your browser settings.");
                        }
                        console.log("Camera permission state:", permissionStatus?.state);
                    } else {
                        console.log("Permissions API not available; skipping explicit camera permission query.");
                    }
                } catch (permErr) {
                    console.warn("Camera permission query failed; continuing and letting getUserMedia prompt if needed:", permErr?.message);
                }

                // 1. Verify Model File
                console.log("Fetching model file...");
                const response = await fetch('/hand_landmarker.task');
                if (!response.ok) {
                    throw new Error(`Failed to fetch model: ${response.status} ${response.statusText}`);
                }
                console.log("Model file found:", response.headers.get('content-type'), response.headers.get('content-length'));

                // 2. Initialize Vision
                console.log("Initializing FilesetResolver...");
                const vision = await FilesetResolver.forVisionTasks(
                    "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.0/wasm"
                );
                console.log("FilesetResolver initialized.");

                // 3. Create Landmarker - Try GPU first, fallback to CPU
                console.log("Creating HandLandmarker (trying GPU first)...");
                try {
                    handLandmarkerRef.current = await HandLandmarker.createFromOptions(vision, {
                        baseOptions: {
                            modelAssetPath: `./hand_landmarker.task`,
                            delegate: "GPU" // Enable GPU acceleration
                        },
                        runningMode: "VIDEO",
                        numHands: 1
                    });
                    console.log("HandLandmarker initialized with GPU acceleration!");
                } catch (gpuError) {
                    console.warn("GPU acceleration failed, trying CPU fallback:", gpuError.message);
                    try {
                        handLandmarkerRef.current = await HandLandmarker.createFromOptions(vision, {
                            baseOptions: {
                                modelAssetPath: `./hand_landmarker.task`,
                                delegate: "CPU" // Fallback to CPU
                            },
                            runningMode: "VIDEO",
                            numHands: 1
                        });
                        console.log("HandLandmarker initialized with CPU (GPU not available)!");
                    } catch (cpuError) {
                        console.error("CPU fallback also failed:", cpuError.message);
                        throw new Error("Hand tracking initialization failed on both GPU and CPU");
                    }
                }
                addMessage('System', 'Hand Tracking Ready');

            } catch (error) {
                console.error("Failed to initialize HandLandmarker:", error);

                // Jarvis-like error handling
                let errorMessage = "Sir, ";
                if (error.message.includes("model") || error.message.includes("fetch")) {
                    errorMessage += "I'm having trouble accessing the hand tracking model. Please check your internet connection.";
                } else if (error.message.includes("GPU") || error.message.includes("WebGL")) {
                    errorMessage += "GPU acceleration is unavailable. Switching to CPU mode for optimal performance.";
                } else if (error.message.includes("camera") || error.message.includes("video")) {
                    errorMessage += "I require camera access for gesture control. Please grant camera permissions in your browser settings.";
                } else {
                    errorMessage += `I've encountered an error with hand tracking: ${error.message}`;
                }

                addMessage('System', errorMessage);

                // Try one more time with minimal settings if it was a GPU issue
                if (error.message.includes("GPU") && !error.message.includes("CPU")) {
                    console.log("Retrying hand tracking initialization...");
                    setTimeout(() => initHandLandmarker(), 2000);
                }
            }
        };
        handLandmarkerInitPromiseRef.current = initHandLandmarker();

        return () => {
            socket.off('connect');
            socket.off('disconnect');
            socket.off('status');
            socket.off('audio_data');
            socket.off('cad_data');
            socket.off('cad_thought');
            socket.off('cad_status');
            socket.off('browser_frame');
            socket.off('transcription');
            socket.off('tool_confirmation_request');
            socket.off('error');

            stopMicVisualizer();
            stopVideo();
        };
    }, []);

    // Initial check in case we are already connected (fix race condition)
    useEffect(() => {
        if (socket.connected) {
            setStatus('Connected');
            socket.emit('get_settings');
        }
    }, []);

    // Persist device selections to localStorage when they change
    useEffect(() => {
        if (selectedMicId) {
            localStorage.setItem('selectedMicId', selectedMicId);
            console.log('[Settings] Saved microphone:', selectedMicId);
        }
    }, [selectedMicId]);

    useEffect(() => {
        if (selectedSpeakerId) {
            localStorage.setItem('selectedSpeakerId', selectedSpeakerId);
            console.log('[Settings] Saved speaker:', selectedSpeakerId);
        }
    }, [selectedSpeakerId]);

    useEffect(() => {
        if (selectedWebcamId) {
            localStorage.setItem('selectedWebcamId', selectedWebcamId);
            console.log('[Settings] Saved webcam:', selectedWebcamId);
        }
    }, [selectedWebcamId]);

    // Start/Stop Mic Visualizer
    useEffect(() => {
        if (selectedMicId) {
            startMicVisualizer(selectedMicId);
        }
    }, [selectedMicId]);

    const startMicVisualizer = async (deviceId) => {
        stopMicVisualizer();
        try {
            const stream = await navigator.mediaDevices.getUserMedia({
                audio: { deviceId: { exact: deviceId } }
            });

            audioContextRef.current = new (window.AudioContext || window.webkitAudioContext)();
            analyserRef.current = audioContextRef.current.createAnalyser();
            analyserRef.current.fftSize = 64;

            sourceRef.current = audioContextRef.current.createMediaStreamSource(stream);
            sourceRef.current.connect(analyserRef.current);

            const updateMicData = () => {
                if (!analyserRef.current) return;
                const dataArray = new Uint8Array(analyserRef.current.frequencyBinCount);
                analyserRef.current.getByteFrequencyData(dataArray);
                setMicAudioData(Array.from(dataArray));
                animationFrameRef.current = requestAnimationFrame(updateMicData);
            };

            updateMicData();
        } catch (err) {
            console.error("Error accessing microphone:", err);
        }
    };

    const stopMicVisualizer = () => {
        if (animationFrameRef.current) cancelAnimationFrame(animationFrameRef.current);
        if (sourceRef.current) sourceRef.current.disconnect();
        if (audioContextRef.current) audioContextRef.current.close();
    };

    const startVideo = async () => {
        try {
            // Request resolution optimized for laptop cameras (720p for better performance)
            const constraints = {
                video: {
                    width: { ideal: 1280, max: 1920 },
                    height: { ideal: 720, max: 1080 },
                    aspectRatio: 16 / 9,
                    frameRate: { ideal: 30, max: 30 } // Limit frame rate for performance
                }
            };

            // Use selected webcam if available
            if (selectedWebcamId) {
                constraints.video.deviceId = { exact: selectedWebcamId };
            }

            const stream = await navigator.mediaDevices.getUserMedia(constraints);
            if (videoRef.current) {
                videoRef.current.srcObject = stream;
                videoRef.current.play();
            }

            // Initialize the transmission canvas
            if (!transmissionCanvasRef.current) {
                transmissionCanvasRef.current = document.createElement('canvas');
                transmissionCanvasRef.current.width = 640;
                transmissionCanvasRef.current.height = 360;
                console.log("Initialized transmission canvas (640x360)");
            }

            setIsVideoOn(true);
            isVideoOnRef.current = true; // Update ref for loop

            console.log("Starting video loop with webcam:", selectedWebcamId || "default");

            // If hand tracking is enabled, provide feedback
            if (isHandTrackingEnabled && handLandmarkerRef.current) {
                addMessage('System', 'Camera started! Hand tracking is now active.');
            }

            requestAnimationFrame(predictWebcam);

        } catch (err) {
            console.error("Error accessing camera:", err);
            addMessage('System', 'Error accessing camera');
        }
    };

    const predictWebcam = () => {
        // Use ref for checking state to avoid closure staleness
        if (!videoRef.current || !canvasRef.current || !isVideoOnRef.current) {
            return;
        }

        // Check if video has valid dimensions to prevent MediaPipe crash
        if (videoRef.current.readyState < 2 || videoRef.current.videoWidth === 0 || videoRef.current.videoHeight === 0) {
            requestAnimationFrame(predictWebcam);
            return;
        }

        // 1. Draw Video to Local Display Canvas (Native Resolution)
        const ctx = canvasRef.current.getContext('2d');

        // Ensure canvas matches video dimensions
        if (canvasRef.current.width !== videoRef.current.videoWidth || canvasRef.current.height !== videoRef.current.videoHeight) {
            canvasRef.current.width = videoRef.current.videoWidth;
            canvasRef.current.height = videoRef.current.videoHeight;
        }

        ctx.drawImage(videoRef.current, 0, 0, canvasRef.current.width, canvasRef.current.height);

        // 2. Send Frame to Backend (Throttled & Resized)
        // Only send if connected
        if (isConnected) {
            // Simple throttle: every 5th frame roughly
            if (frameCountRef.current % 5 === 0) {

                // Use dedicated transmission canvas for resizing
                const transCanvas = transmissionCanvasRef.current;
                if (transCanvas) {
                    const transCtx = transCanvas.getContext('2d');
                    // Draw resized image
                    transCtx.drawImage(videoRef.current, 0, 0, transCanvas.width, transCanvas.height);

                    // Convert resized image to blob
                    transCanvas.toBlob((blob) => {
                        if (blob) {
                            socket.emit('video_frame', { image: blob });
                        }
                    }, 'image/jpeg', 0.6); // Slightly higher compression for speed
                }
            }
        }


        // 3. Hand Tracking (performance-optimized for laptops)
        let startTimeMs = performance.now();

        // Dynamic frame skipping based on performance mode
        const frameSkipRate = handTrackingPerformance === 'performance' ? 3 :
                             handTrackingPerformance === 'balanced' ? 2 : 1;

        // Use Ref for toggle check - throttle based on performance setting
        if (isHandTrackingEnabledRef.current && handLandmarkerRef.current && videoRef.current.currentTime !== lastVideoTimeRef.current && frameCountRef.current % frameSkipRate === 0) {
            lastVideoTimeRef.current = videoRef.current.currentTime;
            let results;
            try {
                results = handLandmarkerRef.current.detectForVideo(videoRef.current, startTimeMs);
            } catch (e) {
                console.warn("Hand tracking detectForVideo failed:", e?.message);
                results = null;
            }

            // Log every 100 frames to confirm loop is running
            if (frameCountRef.current % 100 === 0) {
                console.log("Tracking loop running... Last result:", results?.landmarks?.length > 0 ? "Hand Found" : "No Hand");
            }

            if (results && results.landmarks && results.landmarks.length > 0) {
                const landmarks = results.landmarks[0];

                // Store landmarks for skeleton drawing
                handLandmarksRef.current = landmarks;
                if (!handDetectedRef.current) {
                    handDetectedRef.current = true;
                    setHandDetected(true);
                }

                // Log on first detection
                if (cursorPosRef.current.x === 0 && cursorPosRef.current.y === 0) {
                    console.log("First hand detection!", landmarks);
                    addMessage('System', 'Hand detected! Move your index finger to control the cursor. Pinch thumb and index finger OR make a closed fist to click.');
                }

                // Index Finger Tip (8)
                const indexTip = landmarks[8];
                // Thumb Tip (4)
                const thumbTip = landmarks[4];

                // Map to Screen Coords with Sensitivity Scaling
                // Sensitivity: Map center 50% of camera to 100% of screen.
                const SENSITIVITY = cursorSensitivityRef.current;

                // Apply camera flip if enabled (horizontal mirror)
                const rawX = isCameraFlippedRef.current ? (1 - indexTip.x) : indexTip.x;

                // 1. Normalize and Scale X
                let normX = (rawX - 0.5) * SENSITIVITY + 0.5;
                // Clamp to [0, 1]
                normX = Math.max(0, Math.min(1, normX));

                // 2. Normalize and Scale Y
                let normY = (indexTip.y - 0.5) * SENSITIVITY + 0.5;
                normY = Math.max(0, Math.min(1, normY));

                const targetX = normX * window.innerWidth;
                const targetY = normY * window.innerHeight;

                // 1. Smoothing (Lerp)
                // Factor 0.2 = smooth but responsive. Lower = smoother/slower.
                const lerpFactor = 0.2;
                smoothedCursorPosRef.current.x = smoothedCursorPosRef.current.x + (targetX - smoothedCursorPosRef.current.x) * lerpFactor;
                smoothedCursorPosRef.current.y = smoothedCursorPosRef.current.y + (targetY - smoothedCursorPosRef.current.y) * lerpFactor;

                let finalX = smoothedCursorPosRef.current.x;
                let finalY = smoothedCursorPosRef.current.y;

                // 2. Snap-to-Button Logic
                const SNAP_THRESHOLD = 50; // Pixels to snap
                const UNSNAP_THRESHOLD = 100; // Pixels to unsnap (Hysteresis)

                if (snapStateRef.current.isSnapped) {
                    // Check if we should unsnap
                    const dist = Math.sqrt(
                        Math.pow(finalX - snapStateRef.current.snapPos.x, 2) +
                        Math.pow(finalY - snapStateRef.current.snapPos.y, 2)
                    );

                    if (dist > UNSNAP_THRESHOLD) {
                        // REMOVE HIGHLIGHT
                        if (snapStateRef.current.element) {
                            snapStateRef.current.element.classList.remove('snap-highlight');
                            snapStateRef.current.element.style.boxShadow = '';
                            snapStateRef.current.element.style.backgroundColor = '';
                            snapStateRef.current.element.style.borderColor = '';
                        }

                        snapStateRef.current = { isSnapped: false, element: null, snapPos: { x: 0, y: 0 } };
                    } else {
                        // Stay snapped
                        finalX = snapStateRef.current.snapPos.x;
                        finalY = snapStateRef.current.snapPos.y;
                    }
                } else {
                    // Check if we should snap
                    // Find all interactive elements
                    const nowMs = performance.now();
                    if (nowMs - lastSnapScanMsRef.current >= 100) {
                        lastSnapScanMsRef.current = nowMs;

                        const targets = Array.from(document.querySelectorAll('button, input, select, .draggable'));
                        let closest = null;
                        let minDist = Infinity;

                        for (const el of targets) {
                            const rect = el.getBoundingClientRect();
                            const centerX = rect.left + rect.width / 2;
                            const centerY = rect.top + rect.height / 2;
                            const dist = Math.sqrt(Math.pow(finalX - centerX, 2) + Math.pow(finalY - centerY, 2));

                            if (dist < minDist) {
                                minDist = dist;
                                closest = { el, centerX, centerY };
                            }
                        }

                        if (closest && minDist < SNAP_THRESHOLD) {
                            snapStateRef.current = {
                                isSnapped: true,
                                element: closest.el,
                                snapPos: { x: closest.centerX, y: closest.centerY }
                            };
                            finalX = closest.centerX;
                            finalY = closest.centerY;

                            // SNAP HIGHLIGHT Logic
                            closest.el.classList.add('snap-highlight');
                            // Add some inline style for the glow if class isn't enough (using imperative for speed)
                            closest.el.style.boxShadow = '0 0 20px rgba(239, 68, 68, 0.6)';
                            closest.el.style.backgroundColor = 'rgba(239, 68, 68, 0.2)';
                            closest.el.style.borderColor = 'rgba(239, 68, 68, 1)';
                        }
                    } else if (snapStateRef.current.isSnapped) {
                        // Stay snapped if we snapped recently but are skipping scans
                        finalX = snapStateRef.current.snapPos.x;
                        finalY = snapStateRef.current.snapPos.y;
                    }
                }

                // Update Cursor Loop
                cursorPosRef.current = { x: finalX, y: finalY };
                const renderNowMs = performance.now();
                if (renderNowMs - lastCursorRenderMsRef.current >= 33) {
                    lastCursorRenderMsRef.current = renderNowMs;
                    setCursorPos({ x: finalX, y: finalY });
                }

                // Trail Logic: Removed per user request

                // Pinch Detection (Distance between Index and Thumb)
                const distance = Math.sqrt(
                    Math.pow(indexTip.x - thumbTip.x, 2) + Math.pow(indexTip.y - thumbTip.y, 2)
                );

                const isPinchNow = distance < 0.08; // Threshold (slightly more forgiving for laptop cameras)
                if (isPinchNow && !isPinchingRef.current) {
                    // Click Triggered
                    console.log("Click triggered at", finalX, finalY);

                    // Ripple Effect: Removed per user request

                    const el = document.elementFromPoint(finalX, finalY);
                    if (el) {
                        // Find closest clickable element (button, input, etc.)
                        const clickable = el.closest('button, input, a, [role="button"]');
                        if (clickable && typeof clickable.click === 'function') {
                            clickable.click();
                        } else if (typeof el.click === 'function') {
                            el.click();
                        }
                    }
                }
                if (isPinchNow !== isPinchingRef.current) {
                    isPinchingRef.current = isPinchNow;
                    setIsPinching(isPinchNow);
                }

                // Closed Fist Click Detection
                // Detects if all fingertips are below their MCPs (folded)
                const isFingerFoldedForClick = (tipIdx, mcpIdx) => {
                    const tip = landmarks[tipIdx];
                    const mcp = landmarks[mcpIdx];
                    return tip.y > mcp.y; // Folded if tip is lower (larger y) than MCP
                };
                const isClosedFist = isFingerFoldedForClick(8, 5) && isFingerFoldedForClick(12, 9) && isFingerFoldedForClick(16, 13) && isFingerFoldedForClick(20, 17);
                // Track fist state to trigger on close only
                if (!isFistingRef.current) isFistingRef.current = { isFisting: false };
                if (isClosedFist && !isFistingRef.current.isFisting) {
                    // Fist closed: trigger click
                    console.log("Closed-fist click triggered at", finalX, finalY);
                    if (isGlobalHandModeRef.current) {
                        // Global desktop click via AutoHotkey bridge (OS-level)
                        try {
                            const { ipcRenderer } = window.require('electron');
                            ipcRenderer.send('os-bridge-command', { type: 'click', x: finalX, y: finalY });
                        } catch (e) {
                            // Fallback: in-focus click simulation
                            try {
                                const { ipcRenderer } = window.require('electron');
                                ipcRenderer.send('desktop-click', { x: finalX, y: finalY });
                            } catch {
                            }
                        }
                    } else {
                        // In-app click
                        const el = document.elementFromPoint(finalX, finalY);
                        if (el) {
                            const clickable = el.closest('button, input, a, [role="button"]');
                            if (clickable && typeof clickable.click === 'function') {
                                clickable.click();
                            } else if (typeof el.click === 'function') {
                                el.click();
                            }
                        }
                    }
                }
                isFistingRef.current.isFisting = isClosedFist;

                // Global cursor follow via AHK bridge (continuous move while hand detected)
                if (isGlobalHandModeRef.current) {
                    try {
                        const { ipcRenderer } = window.require('electron');
                        ipcRenderer.send('os-bridge-command', { type: 'move', x: finalX, y: finalY });
                    } catch {
                        // Silently fail if Electron unavailable
                    }
                }

                // Fist Detection for Gesture-Based Dragging (Popup Windows Only)
                // Detects if all fingers are folded (tips closer to wrist than MCPs)
                const isFingerFolded = (tipIdx, mcpIdx) => {
                    const tip = landmarks[tipIdx];
                    const mcp = landmarks[mcpIdx];
                    const wrist = landmarks[0];
                    const distTip = Math.sqrt(Math.pow(tip.x - wrist.x, 2) + Math.pow(tip.y - wrist.y, 2));
                    const distMcp = Math.sqrt(Math.pow(mcp.x - wrist.x, 2) + Math.pow(mcp.y - wrist.y, 2));
                    return distTip < distMcp; // Folded if tip is closer
                };

                const isFist = isFingerFolded(8, 5) && isFingerFolded(12, 9) && isFingerFolded(16, 13) && isFingerFolded(20, 17);

                // Get wrist position in screen coordinates (stable reference for fist gesture)
                const wrist = landmarks[0];
                const wristRawX = isCameraFlippedRef.current ? (1 - wrist.x) : wrist.x;
                const wristNormX = Math.max(0, Math.min(1, (wristRawX - 0.5) * SENSITIVITY + 0.5));
                const wristNormY = Math.max(0, Math.min(1, (wrist.y - 0.5) * SENSITIVITY + 0.5));
                const wristScreenX = wristNormX * window.innerWidth;
                                    lastWristPosRef.current = { x: wristScreenX, y: wristScreenY };
                                    break;
                                }
                            }
                        }
                    }

                    if (activeDragElementRef.current) {
                        // Use WRIST movement (not index finger) for stable dragging
                        // The wrist doesn't move when making a fist
                        const dx = wristScreenX - lastWristPosRef.current.x;
                        const dy = wristScreenY - lastWristPosRef.current.y;

                        // Update position only if there's actual movement
                        if (Math.abs(dx) > 0.5 || Math.abs(dy) > 0.5) {
                            updateElementPosition(activeDragElementRef.current, dx, dy);
                        }

                        // Update last wrist position
                        lastWristPosRef.current = { x: wristScreenX, y: wristScreenY };
                    }
                } else {
                    activeDragElementRef.current = null;
                }

                // Sync state for visual feedback (only on change)
                if (activeDragElementRef.current !== lastActiveDragElementRef.current) {
                    setActiveDragElement(activeDragElementRef.current);
                    lastActiveDragElementRef.current = activeDragElementRef.current;
                }

                lastCursorPosRef.current = { x: finalX, y: finalY };

                // Draw Skeleton
                drawSkeleton(ctx, landmarks);
            } else {
                // No hand detected this frame
                setHandDetected(false);
                handLandmarksRef.current = null;
            }

        }

        // Draw hand skeleton overlay if hand tracking is enabled and we have landmarks
        if (isHandTrackingEnabledRef.current && handLandmarksRef.current) {
            drawSkeleton(ctx, handLandmarksRef.current);
        }

        // 4. FPS Calculation
        const now = performance.now();
        frameCountRef.current++;
        if (now - lastFrameTimeRef.current >= 1000) {
            setFps(frameCountRef.current);
            frameCountRef.current = 0;
            lastFrameTimeRef.current = now;
        }

        if (isVideoOnRef.current) {
            requestAnimationFrame(predictWebcam);
        }
    };

    const drawSkeleton = (ctx, landmarks) => {
        if (!landmarks || !canvasRef.current) return;

        // Draw hand skeleton in red theme
        ctx.strokeStyle = '#ef4444'; // Red color matching theme
        ctx.lineWidth = 3;
        ctx.shadowColor = '#ef4444';
        ctx.shadowBlur = 2;

        // Connections
        const connections = HandLandmarker.HAND_CONNECTIONS;
        for (const connection of connections) {
            const start = landmarks[connection.start];
            const end = landmarks[connection.end];
            if (start && end) {
                ctx.beginPath();
                ctx.moveTo(start.x * canvasRef.current.width, start.y * canvasRef.current.height);
                ctx.lineTo(end.x * canvasRef.current.width, end.y * canvasRef.current.height);
                ctx.stroke();
            }
        }

        // Draw landmark points
        ctx.fillStyle = '#ef4444';
        ctx.shadowColor = '#ef4444';
        ctx.shadowBlur = 4;

        for (const landmark of landmarks) {
            if (landmark) {
                ctx.beginPath();
                ctx.arc(landmark.x * canvasRef.current.width, landmark.y * canvasRef.current.height, 4, 0, 2 * Math.PI);
                ctx.fill();
            }
        }

        // Reset shadow
        ctx.shadowBlur = 0;
    };

    const stopVideo = () => {
        if (videoRef.current && videoRef.current.srcObject) {
            videoRef.current.srcObject.getTracks().forEach(track => track.stop());
            videoRef.current.srcObject = null;
        }
        setIsVideoOn(false);
        isVideoOnRef.current = false; // Update ref
        setFps(0);
    };

    const toggleVideo = () => {
        if (isVideoOn) {
            stopVideo();
        } else {
            startVideo();
        }
    };

    const ensureHandTrackingReady = async () => {
        try {
            if (handLandmarkerRef.current) return true;
            if (!handLandmarkerInitPromiseRef.current) return false;
            await handLandmarkerInitPromiseRef.current;
            return !!handLandmarkerRef.current;
        } catch (e) {
            return false;
        }
    };

    // Test hand tracking function
    const testHandTracking = () => {
        if (!handLandmarkerRef.current) {
            addMessage('System', 'Hand tracking not initialized. Please wait for initialization to complete.');
            return;
        }

        if (!isVideoOn) {
            addMessage('System', 'Please enable camera first to test hand tracking.');
            return;
        }

        addMessage('System', 'Testing hand tracking... Make sure your hand is visible in the camera feed.');
        console.log('Hand tracking test initiated');
    };

    const addMessage = (sender, text) => {
        setMessages(prev => [...prev, { sender, text, time: new Date().toLocaleTimeString() }]);
    };

    const togglePower = () => {
        if (isConnected) {
            socket.emit('stop_audio');
            setIsConnected(false);
            setIsMuted(false); // Reset mute state
        } else {
            const index = micDevices.findIndex(d => d.deviceId === selectedMicId);
            socket.emit('start_audio', { device_index: index >= 0 ? index : null });
            setIsConnected(true);
            setIsMuted(false); // Start unmuted
        }
    };

    const toggleMute = () => {
        if (!isConnected) return; // Can't mute if not connected

        if (isMuted) {
            socket.emit('resume_audio');
            setIsMuted(false);
        } else {
            socket.emit('pause_audio');
            setIsMuted(true);
        }
    };

    const toggleGlobalHand = () => {
        setIsGlobalHandMode(v => !v);
    };

    const handleSend = (e) => {
        if (e.key === 'Enter' && inputValue.trim()) {
            if (localAiEnabled) {
                socket.emit('ollama_chat', { text: inputValue });
            } else {
                socket.emit('user_input', { text: inputValue });
            }
            addMessage('You', inputValue);
            setInputValue('');
        }
    };

    const handleMinimize = () => ipcRenderer.send('window-minimize');
    const handleMaximize = () => ipcRenderer.send('window-maximize');

    // Close Application - memory is now actively saved to project, no prompt needed
    const handleCloseRequest = () => {
        // Emit shutdown signal to backend for graceful shutdown
        // Use volatile emit with timeout fallback to ensure window closes even if server is unresponsive
        const closeWindow = () => ipcRenderer.send('window-close');

        if (socket.connected) {
            console.log('[APP] Sending shutdown signal to backend...');
            socket.emit('shutdown', {}, (ack) => {
                // This callback may not be called if server uses os._exit
                console.log('[APP] Shutdown acknowledged');
                closeWindow();
            });
            // Fallback: close after 500ms if ack doesn't come back
            setTimeout(closeWindow, 500);
        } else {
            // Socket not connected, just close
            closeWindow();
        }
    };

    const handleFileUpload = (e) => {
        const file = e.target.files[0];
        if (!file) return;

        const reader = new FileReader();
        reader.onload = (event) => {
            try {
                const textContent = event.target.result;
                // Just send the text content directly
                if (typeof textContent === 'string' && textContent.length > 0) {
                    socket.emit('upload_memory', { memory: textContent });
                    addMessage('System', 'Uploading memory...');
                } else {
                    addMessage('System', 'Empty or invalid memory file');
                }
            } catch (err) {
                console.error("Error reading file:", err);
                addMessage('System', 'Error reading memory file');
            }
        };
        reader.readAsText(file);
    };

    // handleCancelClose removed - no longer using memory prompt

    const handleConfirmTool = () => {
        if (confirmationRequest) {
            socket.emit('confirm_tool', { id: confirmationRequest.id, confirmed: true });
            setConfirmationRequest(null);
        }
    };

    const handleDenyTool = () => {
        if (confirmationRequest) {
            socket.emit('confirm_tool', { id: confirmationRequest.id, confirmed: false });
            setConfirmationRequest(null);
        }
    };

    // Updated Bounds Checking Logic
    const updateElementPosition = (id, dx, dy) => {
        setElementPositions(prev => {
            const currentPos = prev[id];
            const size = elementSizes[id] || { w: 100, h: 100 }; // Fallback
            let newX = currentPos.x + dx;
            let newY = currentPos.y + dy;

            // Bounds Logic
            // Depends on anchor point.
            // Visualizer, Tools, Cad, Browser, SketchConverter, FitnessGaming, PerformanceMonitor, AROverlay, AIFormAnalyzer: translate(-50%, -50%) -> Center Anchor
            // Chat: translate(-50%, 0) -> Top-Center Anchor
            // Video: Top-Left Anchor (default div)

            const width = window.innerWidth;
            const height = window.innerHeight;
            const margin = 0; // Strict bounds

            if (id === 'chat') {
                // Anchor: Top-Center (x is center, y is top)
                // X Bounds: size.w/2 <= x <= width - size.w/2
                newX = Math.max(size.w / 2 + margin, Math.min(width - size.w / 2 - margin, newX));
                // Y Bounds: 0 <= y <= height - size.h
                newY = Math.max(margin, Math.min(height - size.h - margin, newY));

            } else if (id === 'video') {
                // Anchor: Top-Left
                newX = Math.max(margin, Math.min(width - size.w - margin, newX));
                newY = Math.max(margin, Math.min(height - size.h - margin, newY));

            } else {
                // Anchor: Center
                newX = Math.max(size.w / 2 + margin, Math.min(width - size.w / 2 - margin, newX));
                newY = Math.max(size.h / 2 + margin, Math.min(height - size.h / 2 - margin, newY));
            }

            return {
                ...prev,
                [id]: {
                    x: newX,
                    y: newY
                }
            };
        });
    };

    // --- MOUSE DRAG HANDLERS ---
    const handleMouseDown = (e, id) => {
        console.log(`[MouseDrag] MouseDown on ${id}`, { target: e.target.tagName });

        // Fixed elements that should never be draggable (even in modular mode)
        const fixedElements = ['visualizer', 'chat', 'video'];
        if (fixedElements.includes(id)) {
            console.log(`[MouseDrag] ${id} is a fixed element, not draggable`);
            return;
        }

        // Bring clicked element to front (z-index)
        bringToFront(id);

        // Prevent dragging if interacting with inputs, buttons, or canvas (for 3D controls)
        const tagName = e.target.tagName.toLowerCase();
        if (tagName === 'input' || tagName === 'button' || tagName === 'textarea' || tagName === 'canvas' || e.target.closest('button')) {
            console.log("[MouseDrag] Interaction blocked by interactive element");
            return;
        }

        // Check if clicking on a drag handle section (data-drag-handle attribute)
        const isDragHandle = e.target.closest('[data-drag-handle]');
        if (!isDragHandle && !isModularModeRef.current) {
            // If not clicking a drag handle and modular mode is off, don't drag
            // This allows popup windows to have dedicated drag areas
            console.log("[MouseDrag] Not a drag handle and modular mode off");
            return;
        }

        const elPos = elementPositions[id];
        if (!elPos) return;

        // Calculate offset based on anchor point
        // Most are Center Anchored (x, y is center)
        // Chat is Top-Center Anchored (x is center, y is top)
        // Video is Top-Left Anchored (x is left, y is top)

        // We want: MousePos = ElementPos + Offset
        // So: Offset = MousePos - ElementPos
        dragOffsetRef.current = {
            x: e.clientX - elPos.x,
            y: e.clientY - elPos.y
        };

        setActiveDragElement(id);
        activeDragElementRef.current = id;
        isDraggingRef.current = true;

        window.addEventListener('mousemove', handleMouseDrag);
        window.addEventListener('mouseup', handleMouseUp);
    };

    const handleMouseDrag = (e) => {
        if (!isDraggingRef.current || !activeDragElementRef.current) return;

        const id = activeDragElementRef.current;
        const currentPos = elementPositionsRef.current[id];
        if (!currentPos) return;

        // Target Position = MousePos - Offset
        // But we want delta for updateElementPosition??
        // actually updateElementPosition takes dx, dy.
        // Let's just set the position directly or calculate delta.
        // Since updateElementPosition has bounds logic, let's use it, but we need delta from PREVIOUS position?
        // OR we can refactor updateElementPosition to take absolute.
        // Let's stick to calculating new position and manually updating state with bounds logic inside a setter.

        // Actually, updateElementPosition uses setElementPositions(prev => ...).
        // Let's duplicate bounds logic for mouse drag to be precise or reuse.
        // reusing updateElementPosition requires calculating dx/dy from *current state* which might be lagging in the closure?
        // No, functional update is fine.

        // But for smooth mouse drag, absolute position is better.
        const rawNewX = e.clientX - dragOffsetRef.current.x;
        const rawNewY = e.clientY - dragOffsetRef.current.y;

        setElementPositions(prev => {
            const size = elementSizes[id] || { w: 100, h: 100 }; // Fallback
            let newX = rawNewX;
            let newY = rawNewY;

            const width = window.innerWidth;
            const height = window.innerHeight;
            const margin = 0;

            if (id === 'chat') {
                newX = Math.max(size.w / 2 + margin, Math.min(width - size.w / 2 - margin, newX));
                newY = Math.max(margin, Math.min(height - size.h - margin, newY));
            } else if (id === 'video') {
                newX = Math.max(margin, Math.min(width - size.w - margin, newX));
                newY = Math.max(margin, Math.min(height - size.h - margin, newY));
            } else {
                newX = Math.max(size.w / 2 + margin, Math.min(width - size.w / 2 - margin, newX));
                newY = Math.max(size.h / 2 + margin, Math.min(height - size.h / 2 - margin, newY));
            }

            return {
                ...prev,
                [id]: { x: newX, y: newY }
            };
        });
    };

    const handleMouseUp = () => {
        isDraggingRef.current = false;
        setActiveDragElement(null);
        activeDragElementRef.current = null;
        window.removeEventListener('mousemove', handleMouseDrag);
        window.removeEventListener('mouseup', handleMouseUp);
    };

    // Calculate Average Audio Amplitude for Background Pulse
    const audioAmp = aiAudioData.reduce((a, b) => a + b, 0) / aiAudioData.length / 255;




    return (
        <div className="h-screen w-screen bg-black text-red-100 font-mono overflow-hidden flex flex-col relative selection:bg-red-900 selection:text-white animate-fade-in">

            {/* --- PREMIUM UI LAYER --- */}

            {/* --- PREMIUM UI LAYER --- */}

            {/* Jarvis Boot Sequence */}
            {isInitializing && (
                <div className="fixed inset-0 bg-black z-[100] flex items-center justify-center animate-fade-in cursor-pointer" onClick={() => setIsInitializing(false)}>
                    <div className="text-center">
                        <div className="text-6xl font-bold text-red-500 mb-4 animate-pulse tracking-widest">
                            ALFRED
                        </div>
                        <div className="text-xl text-red-400 mb-8 tracking-widest">
                            AI ASSISTANT SYSTEM
                        </div>
                        <div className="text-red-300 text-sm animate-pulse mb-4">
                            Initializing advanced systems...
                        </div>
                        <div className="text-red-400/40 text-xs mb-2">
                            Status: Socket {socketConnected ? '✅' : '⏳'} | Auth {isAuthenticated ? '✅' : '⏳'} | Mics {micDevices.length > 0 ? '✅' : '⏳'}
                        </div>
                        <div className="text-red-400/60 text-xs mb-6">
                            Click anywhere to skip
                        </div>
                        <div className="w-80 h-2 bg-red-900 rounded-full overflow-hidden">
                            <div className="h-full bg-gradient-to-r from-red-600 to-red-400 animate-pulse rounded-full" style={{width: '100%'}}></div>
                        </div>
                    </div>
                </div>
            )}

            {/* --- PREMIUM UI LAYER --- */}

            {/* Logic: Show AuthLock if we are NOT authenticated AND (Lock Screen is visible OR Auth is Enabled)
                Actually, simpler: isLockScreenVisible is the source of truth for visibility.
                We set isLockScreenVisible = true via socket if auth is required.
             */}

            {isLockScreenVisible && (
                <AuthLock
                    socket={socket}
                    onAuthenticated={() => setIsAuthenticated(true)}
                    onAnimationComplete={() => setIsLockScreenVisible(false)}
                />
            )}

            {/* --- PREMIUM UI LAYER --- */}

            {/* Hand Cursor - Only show if tracking is enabled */}
            {isVideoOn && isHandTrackingEnabled && (
                <div
                    className={`fixed w-6 h-6 border-2 rounded-full pointer-events-none z-[100] transition-transform duration-75 ${isPinching ? 'bg-red-400 border-red-400 scale-75 shadow-[0_0_15px_rgba(239,68,68,0.8)]' : 'border-red-400 shadow-[0_0_10px_rgba(239,68,68,0.3)]'}`}
                    style={{
                        left: cursorPos.x,
                        top: cursorPos.y,
                        transform: 'translate(-50%, -50%)'
                    }}
                >
                    {/* Center Dot for precision */}
                    <div className="absolute top-1/2 left-1/2 w-1 h-1 bg-white rounded-full -translate-x-1/2 -translate-y-1/2" />
                </div>
            )}

            {/* Background Grid/Effects - ALIVE BACKGROUND (Fixed: Static opacity) */}
            <div
                className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,_var(--tw-gradient-stops))] from-gray-900 via-black to-black z-0 pointer-events-none"
                style={{ opacity: 0.6 }}
            ></div>
            <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-20 z-0 pointer-events-none mix-blend-overlay"></div>

            {/* Ambient Glow (Fixed: Static) */}
            <div
                className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[800px] bg-red-900/10 rounded-full blur-[120px] pointer-events-none"
            />

            {/* Top Bar (Draggable) */}
            <div className="z-50 flex items-center justify-between p-2 border-b border-red-500/20 bg-black/40 backdrop-blur-md select-none sticky top-0" style={{ WebkitAppRegion: 'drag' }}>
                <div className="flex items-center gap-4 pl-2">
                    <h1 className="text-xl font-bold tracking-[0.2em] text-red-400 drop-shadow-[0_0_10px_rgba(239,68,68,0.5)]">
                        ALFRED
                    </h1>
                    <div className="text-[10px] text-red-700 border border-red-900 px-1 rounded">
                        V2.0.0
                    </div>
                    {/* FPS Counter */}
                    {isVideoOn && (
                        <div className="text-[10px] text-green-500 border border-green-900 px-1 rounded ml-2">
                            FPS: {fps}
                        </div>
                    )}
                </div>

                {/* Top Visualizer (User Mic) */}
                <div className="flex-1 flex justify-center mx-4">
                    <TopAudioBar audioData={micAudioData} />
                </div>

                <div className="flex items-center gap-2 pr-2" style={{ WebkitAppRegion: 'no-drag' }}>
                    {/* Live Clock */}
                    <div className="flex items-center gap-1.5 text-[11px] text-red-300/70 font-mono px-2">
                        <Clock size={12} className="text-red-500/50" />
                        <span>{currentTime.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                    </div>
                    <button onClick={handleMinimize} className="p-1 hover:bg-red-900/50 rounded text-red-500 transition-colors">
                        <Minus size={18} />
                    </button>
                    <button onClick={handleMaximize} className="p-1 hover:bg-red-900/50 rounded text-red-500 transition-colors">
                        <div className="w-[14px] h-[14px] border-2 border-current rounded-[2px]" />
                    </button>
                    <button onClick={handleCloseRequest} className="p-1 hover:bg-red-900/50 rounded text-red-500 transition-colors">
                        <X size={18} />
                    </button>
                </div>
            </div>

            {/* Main Content */}
            <div className="flex-1 relative z-10 flex flex-col items-center justify-center">
                {/* Central Visualizer (AI Audio) */}
                <div
                    id="visualizer"
                    className={`absolute flex items-center justify-center transition-all duration-200 
                        backdrop-blur-xl bg-black/30 border border-white/10 shadow-2xl overflow-visible
                        ${isModularMode ? (activeDragElement === 'visualizer' ? 'ring-2 ring-green-500 bg-green-500/10' : 'ring-1 ring-yellow-500/30 bg-yellow-500/5') + ' rounded-2xl pointer-events-auto' : 'rounded-2xl pointer-events-none'}
                    `}
                    style={{
                        left: elementPositions.visualizer.x,
                        top: elementPositions.visualizer.y,
                        transform: 'translate(-50%, -50%)',
                        width: elementSizes.visualizer.w,
                        height: elementSizes.visualizer.h
                    }}
                    onMouseDown={(e) => handleMouseDown(e, 'visualizer')}
                >
                    <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-10 pointer-events-none mix-blend-overlay z-10"></div>
                    <div className="relative z-20">
                        <Visualizer
                            audioData={aiAudioData}
                            isListening={isConnected && !isMuted}
                            intensity={audioAmp}
                            width={elementSizes.visualizer.w}
                            height={elementSizes.visualizer.h}
                        />
                    </div>
                    {isModularMode && <div className={`absolute top-2 right-2 text-xs font-bold tracking-widest z-20 ${activeDragElement === 'visualizer' ? 'text-green-500' : 'text-yellow-500/50'}`}>VISUALIZER</div>}
                </div>

                {/* Video Feed Overlay */}
                {/* Floating Project Label */}
                <div className="absolute top-[70px] left-1/2 -translate-x-1/2 text-red-500 text-xs font-mono tracking-widest pointer-events-none z-50 bg-black/50 px-2 py-1 rounded backdrop-blur-sm border border-red-500/20">
                    PROJECT: {currentProject?.toUpperCase()}
                </div>

                <div
                    id="video"
                    className={`fixed bottom-4 right-4 transition-all duration-200 
                        ${isVideoOn ? 'opacity-100' : 'opacity-0 pointer-events-none'} 
                        backdrop-blur-md bg-black/40 border border-white/10 shadow-xl rounded-xl
                    `}
                    style={{ zIndex: 20 }}
                >
                    <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-5 pointer-events-none mix-blend-overlay"></div>
                    {/* Compact Display Container (1080p Source) */}
                    <div className="relative border border-red-500/30 rounded-lg overflow-hidden shadow-[0_0_20px_rgba(239,68,68,0.1)] w-80 aspect-video bg-black/80">
                        {/* Hidden Video Element (Source) */}
                        <video ref={videoRef} autoPlay muted className="absolute inset-0 w-full h-full object-cover opacity-0" />

                        <div className="absolute top-2 left-2 text-[10px] text-red-400 bg-black/60 backdrop-blur px-2 py-0.5 rounded border border-red-500/20 z-10 font-bold tracking-wider">CAM_01</div>
                        {isHandTrackingEnabled && (
                            <div className="absolute top-2 right-2 text-[10px] bg-black/60 backdrop-blur px-2 py-0.5 rounded border border-red-500/20 z-10 font-bold tracking-wider flex flex-col gap-1">
                                <div className="text-red-400">
                                    HAND TRACKING ACTIVE
                                </div>
                                {handDetected && (
                                    <div className="text-green-400 animate-pulse">
                                        HAND DETECTED
                                    </div>
                                )}
                            </div>
                        )}

                        {/* Canvas for Displaying Video + Skeleton (Ensures overlap) */}
                        <canvas
                            ref={canvasRef}
                            className="absolute inset-0 w-full h-full opacity-80"
                            style={{ transform: isCameraFlipped ? 'scaleX(-1)' : 'none' }}
                        />
                    </div>
                </div>

                {/* Settings Modal - Moved outside Video so it shows independently */}
                {showSettings && (
                    <SettingsWindow
                        socket={socket}
                        micDevices={micDevices}
                        speakerDevices={speakerDevices}
                        webcamDevices={webcamDevices}
                        selectedMicId={selectedMicId}
                        setSelectedMicId={setSelectedMicId}
                        selectedSpeakerId={selectedSpeakerId}
                        setSelectedSpeakerId={setSelectedSpeakerId}
                        selectedWebcamId={selectedWebcamId}
                        setSelectedWebcamId={setSelectedWebcamId}
                        cursorSensitivity={cursorSensitivity}
                        setCursorSensitivity={setCursorSensitivity}
                        isCameraFlipped={isCameraFlipped}
                        setIsCameraFlipped={setIsCameraFlipped}
                        localAiEnabled={localAiEnabled}
                        setLocalAiEnabled={setLocalAiEnabled}
                        handleFileUpload={handleFileUpload}
                        onClose={() => setShowSettings(false)}
                    />
                )}

                {/* CAD Window Overlay - Moved outside of Video so it can show independently */}
                {showCadWindow && (
                    <div
                        id="cad"
                        className={`absolute flex flex-col transition-all duration-200 
                        backdrop-blur-xl bg-black/40 border border-white/10 shadow-2xl overflow-hidden rounded-2xl
                        ${activeDragElement === 'cad' ? 'ring-2 ring-green-500 bg-green-500/10' : ''}
                    `}
                        style={{
                            left: elementPositions.cad?.x || window.innerWidth / 2,
                            top: elementPositions.cad?.y || window.innerHeight / 2,
                            transform: 'translate(-50%, -50%)',
                            width: `${elementSizes.cad.w}px`,
                            height: `${elementSizes.cad.h}px`,
                            pointerEvents: 'auto',
                            zIndex: getZIndex('cad')
                        }}
                        onMouseDown={(e) => handleMouseDown(e, 'cad')}
                    >
                        {/* Drag Handle Header */}
                        <div
                            data-drag-handle
                            className="h-8 bg-gray-900/80 border-b border-red-500/20 flex items-center justify-between px-3 cursor-grab active:cursor-grabbing shrink-0"
                        >
                            <span className="text-xs font-bold tracking-widest text-red-500/70">CAD PROTOTYPE</span>
                            <button
                                onClick={() => setShowCadWindow(false)}
                                className="text-gray-400 hover:text-red-400 hover:bg-red-500/20 p-1 rounded transition-colors"
                            >
                                ✕
                            </button>
                        </div>
                        <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-10 pointer-events-none mix-blend-overlay z-10"></div>
                        <div className="relative z-20 flex-1 min-h-0">
                            <CadWindow
                                data={cadData}
                                thoughts={cadThoughts}
                                retryInfo={cadRetryInfo}
                                onClose={() => setShowCadWindow(false)}
                                socket={socket}
                            />
                        </div>
                    </div>
                )}


                {/* Browser Window Overlay */}
                {showBrowserWindow && (
                    <div
                        id="browser"
                        className={`absolute flex flex-col transition-all duration-200 
                        backdrop-blur-xl bg-black/40 border border-white/10 shadow-2xl overflow-hidden rounded-lg
                        ${activeDragElement === 'browser' ? 'ring-2 ring-green-500 bg-green-500/10' : ''}
                    `}
                        style={{
                            left: elementPositions.browser?.x || window.innerWidth / 2 - 200,
                            top: elementPositions.browser?.y || window.innerHeight / 2,
                            transform: 'translate(-50%, -50%)',
                            width: `${elementSizes.browser.w}px`,
                            height: `${elementSizes.browser.h}px`,
                            pointerEvents: 'auto',
                            zIndex: getZIndex('browser')
                        }}
                        onMouseDown={(e) => handleMouseDown(e, 'browser')}
                    >
                        <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-10 pointer-events-none mix-blend-overlay z-10"></div>
                        <div className="relative z-20 w-full h-full">
                            <BrowserWindow
                                imageSrc={browserData.image}
                                logs={browserData.logs}
                                onClose={() => setShowBrowserWindow(false)}
                                socket={socket}
                            />
                        </div>
                    </div>
                )}

                {/* Workout Tracker Overlay */}
                {showWorkoutTracker && (
                    <div
                        className="absolute flex flex-col transition-all duration-200 
                        backdrop-blur-xl bg-black/40 border border-white/10 shadow-2xl overflow-hidden rounded-2xl"
                        style={{
                            left: window.innerWidth / 2,
                            top: window.innerHeight / 2,
                            transform: 'translate(-50%, -50%)',
                            width: 640,
                            height: 600,
                            pointerEvents: 'auto',
                            zIndex: 1000
                        }}
                    >
                        <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-10 pointer-events-none mix-blend-overlay z-10"></div>
                        <div className="relative z-20 w-full h-full">
                            <div className="flex justify-between items-center p-4 border-b border-white/10">
                                <h3 className="text-white font-semibold">Workout Tracker</h3>
                                <button
                                    onClick={() => setShowWorkoutTracker(false)}
                                    className="p-1 rounded hover:bg-white/10 text-white"
                                >
                                    <X size={20} />
                                </button>
                            </div>
                            <div className="p-4">
                                <div className="mb-4">
                                    <label className="text-white text-sm mb-2 block">Exercise</label>
                                    <select
                                        value={workoutExercise}
                                        onChange={(e) => setWorkoutExercise(e.target.value)}
                                        className="w-full px-3 py-2 bg-black/50 border border-white/20 rounded-lg text-white"
                                    >
                                        <option value="pushups">Push-ups</option>
                                        <option value="squats">Squats</option>
                                        <option value="situps">Sit-ups</option>
                                    </select>
                                </div>
                                <WorkoutTracker
                                    isActive={showWorkoutTracker}
                                    exerciseType={workoutExercise}
                                    onRepComplete={(state) => console.log('Rep completed:', state)}
                                />
                            </div>
                        </div>
                    </div>
                )}

                {/* Visualizer */}
                <Visualizer
                    audioLevel={audioLevel}
                    isHandDetected={handDetected}
                    isHandTrackingEnabled={isHandTrackingEnabled}
                    handLandmarks={handLandmarksRef.current}
                    onHandDetected={setHandDetected}
                    position={elementPositions.visualizer}
                    width={elementSizes.visualizer.w}
                    height={elementSizes.visualizer.h}
                    showLabel={false}
                />
                
                {/* Chat Module */}
                <ChatModule
                    messages={messages}
                    inputValue={inputValue}
                    setInputValue={setInputValue}
                    handleSend={handleSend}
                    isModularMode={isModularMode}
                    activeDragElement={activeDragElement}
                    position={elementPositions.chat}
                    width={elementSizes.chat.w}
                    height={elementSizes.chat.h}
                    onMouseDown={(e) => handleMouseDown(e, 'chat')}
                />

                {/* Footer Controls / Tools Module */}
                <div className="z-20 flex justify-center pb-10">
                    <ToolsModule
                        isConnected={isConnected}
                        isMuted={isMuted}
                        isVideoOn={isVideoOn}
                        isHandTrackingEnabled={isHandTrackingEnabled}
                        isGlobalHandMode={isGlobalHandMode}
                        showSettings={showSettings}
                        onTogglePower={togglePower}
                        onToggleMute={toggleMute}
                        onToggleVideo={toggleVideo}
                        onToggleSettings={() => setShowSettings(!showSettings)}
                        onToggleHand={async () => {
                            const newState = !isHandTrackingEnabled;
                            setIsHandTrackingEnabled(newState);
                            if (newState) {
                                addMessage('System', 'Initializing hand tracking... Please wait.');
                                const ok = await ensureHandTrackingReady();
                                if (!ok) {
                                    addMessage('System', 'Hand tracking failed to initialize. Check console for model/camera errors.');
                                    return;
                                }

                                if (!isVideoOnRef.current) {
                                    await startVideo();
                                }

                                addMessage('System', 'Hand tracking enabled! Point your index finger at the camera to control the cursor.');
                            } else {
                                addMessage('System', 'Hand tracking disabled.');
                                setHandDetected(false);
                                handLandmarksRef.current = null;
                            }
                        }}
                        onToggleGlobalHand={toggleGlobalHand}
                        onToggleCad={() => setShowCadWindow(!showCadWindow)}
                        showCadWindow={showCadWindow}
                        onToggleBrowser={() => setShowBrowserWindow(!showBrowserWindow)}
                        showBrowserWindow={showBrowserWindow}
                        onToggleSketchConverter={() => setShowSketchConverter(!showSketchConverter)}
                        showSketchConverter={showSketchConverter}
                        onToggleFitnessGaming={() => setShowFitnessGaming(!showFitnessGaming)}
                        showFitnessGaming={showFitnessGaming}
                        onTogglePerformanceMonitor={() => setShowPerformanceMonitor(!showPerformanceMonitor)}
                        showPerformanceMonitor={showPerformanceMonitor}
                        onToggleAROverlay={() => setShowAROverlay(!showAROverlay)}
                        showAROverlay={showAROverlay}
                        onToggleHandTrackingCanvas={() => setShowHandTrackingCanvas(!showHandTrackingCanvas)}
                        showHandTrackingCanvas={showHandTrackingCanvas}
                        onToggleAIFormAnalyzer={() => setShowAIFormAnalyzer(!showAIFormAnalyzer)}
                        showVoiceCommandSystem={showVoiceCommandSystem}
                        showAIFormAnalyzer={showAIFormAnalyzer}
                        onToggleWorkoutTracker={() => setShowWorkoutTracker(!showWorkoutTracker)}
                        showWorkoutTracker={showWorkoutTracker}
                        activeDragElement={activeDragElement}
                        position={elementPositions.tools}
                        onMouseDown={(e) => handleMouseDown(e, 'tools')}
                    />
                </div>


                {/* Performance Monitor Window */}
                {showPerformanceMonitor && (
                    <PerformanceMonitor
                        socket={socket}
                        onClose={() => setShowPerformanceMonitor(false)}
                        position={elementPositions.performanceMonitor}
                        onMouseDown={(e) => handleMouseDown(e, 'performanceMonitor')}
                        activeDragElement={activeDragElement}
                        setActiveDragElement={setActiveDragElement}
                        zIndex={getZIndex('performanceMonitor')}
                    />
                )}

                {/* AR Overlay Window */}
                {showAROverlay && (
                    <AROverlay
                        socket={socket}
                        onClose={() => setShowAROverlay(false)}
                        position={elementPositions.arOverlay}
                        onMouseDown={(e) => handleMouseDown(e, 'arOverlay')}
                        activeDragElement={activeDragElement}
                        setActiveDragElement={setActiveDragElement}
                        zIndex={getZIndex('arOverlay')}
                    />
                )}

                {/* Hand Tracking Canvas Window */}
                {showHandTrackingCanvas && (
                    <HandTrackingCanvas
                        socket={socket}
                        onClose={() => setShowHandTrackingCanvas(false)}
                        position={elementPositions.handTrackingCanvas}
                        onMouseDown={(e) => handleMouseDown(e, 'handTrackingCanvas')}
                        activeDragElement={activeDragElement}
                        setActiveDragElement={setActiveDragElement}
                        zIndex={getZIndex('handTrackingCanvas')}
                    />
                )}

                {/* Voice Command System Window */}
                {showVoiceCommandSystem && (
                    <VoiceCommandSystem
                        socket={socket}
                        onClose={() => setShowVoiceCommandSystem(false)}
                        position={elementPositions.voiceCommandSystem}
                        onMouseDown={(e) => handleMouseDown(e, 'voiceCommandSystem')}
                        activeDragElement={activeDragElement}
                        setActiveDragElement={setActiveDragElement}
                        zIndex={getZIndex('voiceCommandSystem')}
                    />
                )}

                {/* AI Form Analyzer Window */}
                {showAIFormAnalyzer && (
                    <AIFormAnalyzer
                        socket={socket}
                        onClose={() => setShowAIFormAnalyzer(false)}
                        position={elementPositions.aiFormAnalyzer}
                        onMouseDown={(e) => handleMouseDown(e, 'aiFormAnalyzer')}
                        activeDragElement={activeDragElement}
                        setActiveDragElement={setActiveDragElement}
                        zIndex={getZIndex('aiFormAnalyzer')}
                    />
                )}

                {/* Fitness Gaming Window */}
                {showFitnessGaming && (
                    <FitnessGaming
                        socket={socket}
                        onClose={() => setShowFitnessGaming(false)}
                        position={elementPositions.fitnessGaming}
                        onMouseDown={(e) => handleMouseDown(e, 'fitnessGaming')}
                        activeDragElement={activeDragElement}
                        setActiveDragElement={setActiveDragElement}
                        zIndex={getZIndex('fitnessGaming')}
                    />
                )}

                {/* Sketch Converter Window */}
                {showSketchConverter && (
                    <SketchConverter
                        socket={socket}
                        onClose={() => setShowSketchConverter(false)}
                        position={elementPositions.sketchConverter}
                        onMouseDown={(e) => handleMouseDown(e, 'sketchConverter')}
                        activeDragElement={activeDragElement}
                        setActiveDragElement={setActiveDragElement}
                        zIndex={getZIndex('sketchConverter')}
                    />
                )}

                {/* Memory Prompt removed - memory is now actively saved to project */}

                {/* Tool Confirmation Modal */}
                <ConfirmationPopup
                    request={confirmationRequest}
                    onConfirm={handleConfirmTool}
                    onDeny={handleDenyTool}
                />
            </div>
        </div>
    );
}

export default App;
