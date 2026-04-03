import React, { useState, useRef, useCallback, useEffect } from 'react';
import { Mic, MicOff, Volume2, Command, Zap, Brain, Globe, Settings, ChevronRight, Play, Pause, RotateCw, RotateCcw, Eye, EyeOff, Volume1, VolumeX } from 'lucide-react';

const VoiceCommandSystem = ({ socket, onClose, position, onMouseDown, activeDragElement, setActiveDragElement, zIndex }) => {
  const [isListening, setIsListening] = useState(false);
  const [isSupported, setIsSupported] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [lastCommand, setLastCommand] = useState('');
  const [confidence, setConfidence] = useState(0);
  const [language, setLanguage] = useState('en-US');
  const [isProcessing, setIsProcessing] = useState(false);
  const [availableCommands, setAvailableCommands] = useState([]);
  const [customCommands, setCustomCommands] = useState([]);
  const [voiceSettings, setVoiceSettings] = useState({
    sensitivity: 'medium',
    autoExecute: true,
    visualFeedback: true,
    soundFeedback: true
  });

  const recognitionRef = useRef(null);
  const audioContextRef = useRef(null);
  const analyserRef = useRef(null);
  const animationRef = useRef(null);

  const languages = [
    { code: 'en-US', name: 'English (US)', flag: '🇺🇸' },
    { code: 'es-ES', name: 'Español', flag: '🇪🇸' },
    { code: 'fr-FR', name: 'Français', flag: '🇫🇷' },
    { code: 'de-DE', name: 'Deutsch', flag: '🇩🇪' },
    { code: 'ja-JP', name: '日本語', flag: '🇯🇵' },
    { code: 'zh-CN', name: '中文', flag: '🇨🇳' }
  ];

  const defaultCommands = [
    { 
      id: 'start_fitness', 
      command: 'start fitness', 
      aliases: ['begin workout', 'start exercise', 'fitness mode'],
      description: 'Start fitness gaming mode',
      action: 'toggleFitnessGaming',
      category: 'fitness'
    },
    { 
      id: 'stop_fitness', 
      command: 'stop fitness', 
      aliases: ['stop workout', 'end exercise', 'fitness off'],
      description: 'Stop fitness gaming mode',
      action: 'toggleFitnessGaming',
      category: 'fitness'
    },
    { 
      id: 'start_ar', 
      command: 'start AR', 
      aliases: ['enable AR', 'augmented reality', 'ar mode'],
      description: 'Start AR overlay system',
      action: 'toggleAROverlay',
      category: 'ar'
    },
    { 
      id: 'stop_ar', 
      command: 'stop AR', 
      aliases: ['disable AR', 'ar off', 'no augmented reality'],
      description: 'Stop AR overlay system',
      action: 'toggleAROverlay',
      category: 'ar'
    },
    { 
      id: 'start_analyzer', 
      command: 'start analyzer', 
      aliases: ['begin analysis', 'form analysis', 'analyze form'],
      description: 'Start AI form analyzer',
      action: 'toggleAIFormAnalyzer',
      category: 'analysis'
    },
    { 
      id: 'stop_analyzer', 
      command: 'stop analyzer', 
      aliases: ['stop analysis', 'end analysis', 'analysis off'],
      description: 'Stop AI form analyzer',
      action: 'toggleAIFormAnalyzer',
      category: 'analysis'
    },
    { 
      id: 'start_monitor', 
      command: 'start monitor', 
      aliases: ['performance monitor', 'system monitor', 'show performance'],
      description: 'Start performance monitoring',
      action: 'togglePerformanceMonitor',
      category: 'system'
    },
    { 
      id: 'stop_monitor', 
      command: 'stop monitor', 
      aliases: ['stop monitoring', 'hide performance', 'performance off'],
      description: 'Stop performance monitoring',
      action: 'togglePerformanceMonitor',
      category: 'system'
    },
    { 
      id: 'start_workout', 
      command: 'start workout', 
      aliases: ['begin workout', 'workout mode', 'exercise mode'],
      description: 'Start workout tracker',
      action: 'toggleWorkoutTracker',
      category: 'fitness'
    },
    { 
      id: 'stop_workout', 
      command: 'stop workout', 
      aliases: ['end workout', 'workout off', 'exercise off'],
      description: 'Stop workout tracker',
      action: 'toggleWorkoutTracker',
      category: 'fitness'
    },
    { 
      id: 'switch_exercise', 
      command: 'switch to squats', 
      aliases: ['change exercise', 'different exercise', 'squats'],
      description: 'Switch to squats exercise',
      action: 'switchExercise',
      category: 'fitness',
      params: { exercise: 'squats' }
    },
    { 
      id: 'switch_pushups', 
      command: 'switch to pushups', 
      aliases: ['pushups', 'change to pushups'],
      description: 'Switch to pushups exercise',
      action: 'switchExercise',
      category: 'fitness',
      params: { exercise: 'pushups' }
    },
    { 
      id: 'increase_difficulty', 
      command: 'increase difficulty', 
      aliases: ['harder', 'more difficult', 'level up'],
      description: 'Increase workout difficulty',
      action: 'adjustDifficulty',
      category: 'fitness',
      params: { direction: 'increase' }
    },
    { 
      id: 'decrease_difficulty', 
      command: 'decrease difficulty', 
      aliases: ['easier', 'less difficult', 'level down'],
      description: 'Decrease workout difficulty',
      action: 'adjustDifficulty',
      category: 'fitness',
      params: { direction: 'decrease' }
    },
    { 
      id: 'show_stats', 
      command: 'show statistics', 
      aliases: ['stats', 'performance', 'progress'],
      description: 'Show workout statistics',
      action: 'showStats',
      category: 'system'
    },
    { 
      id: 'screenshot', 
      command: 'take screenshot', 
      aliases: ['capture', 'photo', 'picture'],
      description: 'Take application screenshot',
      action: 'takeScreenshot',
      category: 'system'
    },
    { 
      id: 'minimize_all', 
      command: 'minimize all windows', 
      aliases: ['minimize', 'hide all', 'clean up'],
      description: 'Minimize all open windows',
      action: 'minimizeAll',
      category: 'system'
    },
    { 
      id: 'maximize_all', 
      command: 'restore all windows', 
      aliases: ['restore', 'show all', 'expand all'],
      description: 'Restore all minimized windows',
      action: 'maximizeAll',
      category: 'system'
    }
  ];

  // Initialize speech recognition
  useEffect(() => {
    const initializeSpeechRecognition = async () => {
      // Check for browser support
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SpeechRecognition) {
        console.warn('Speech recognition not supported in this browser');
        setIsSupported(false);
        return;
      }

      // Check for HTTPS requirement (speech recognition requires HTTPS in most browsers)
      if (location.protocol !== 'https:' && location.hostname !== 'localhost' && location.hostname !== '127.0.0.1') {
        console.warn('Speech recognition requires HTTPS or localhost');
        setIsSupported(false);
        return;
      }

      try {
        const recognition = new SpeechRecognition();
        
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = language;
        recognition.maxAlternatives = 3;

        recognition.onstart = () => {
          setIsListening(true);
          console.log('Voice recognition started');
        };

        recognition.onresult = (event) => {
          const current = event.resultIndex;
          const transcript = event.results[current][0].transcript;
          const confidence = event.results[current][0].confidence;
          
          setTranscript(transcript);
          setConfidence(Math.round(confidence * 100));

          if (voiceSettings.autoExecute && event.results[current][0].isFinal) {
            processVoiceCommand(transcript.toLowerCase());
          }
        };

        recognition.onerror = (event) => {
          console.error('Speech recognition error:', event.error);
          setIsListening(false);
          
          // Handle specific errors
          switch (event.error) {
            case 'no-speech':
              console.log('No speech detected');
              break;
            case 'audio-capture':
              console.error('Microphone not available');
              setIsSupported(false);
              break;
            case 'not-allowed':
              console.error('Microphone permission denied');
              setIsSupported(false);
              break;
            case 'network':
              console.error('Network error for speech recognition');
              break;
            default:
              console.error('Unknown speech recognition error:', event.error);
          }
        };

        recognition.onend = () => {
          setIsListening(false);
          // Restart recognition if it was stopped accidentally
          if (isListening) {
            setTimeout(() => {
              try {
                recognition.start();
              } catch (error) {
                console.error('Failed to restart recognition:', error);
              }
            }, 100);
          }
        };

        recognitionRef.current = recognition;
        setIsSupported(true);
        setAvailableCommands(defaultCommands);

        // Initialize audio context for visual feedback
        try {
          audioContextRef.current = new (window.AudioContext || window.webkitAudioContext)();
          analyserRef.current = audioContextRef.current.createAnalyser();
          analyserRef.current.fftSize = 256;
        } catch (error) {
          console.warn('Audio context not available:', error);
        }
      } catch (error) {
        console.error('Failed to initialize speech recognition:', error);
        setIsSupported(false);
      }
    };

    initializeSpeechRecognition();
  }, [language]);

  const processVoiceCommand = (command) => {
    console.log('Processing voice command:', command);
    setLastCommand(command);
    setIsProcessing(true);

    // Find matching command
    const matchedCommand = availableCommands.find(cmd => 
      cmd.command === command || 
      cmd.aliases.some(alias => command.includes(alias))
    );

    if (matchedCommand) {
      executeCommand(matchedCommand);
    } else {
      // Try fuzzy matching
      const fuzzyMatch = availableCommands.find(cmd => 
        cmd.aliases.some(alias => {
          const similarity = calculateSimilarity(command, alias);
          return similarity > 0.7;
        })
      );

      if (fuzzyMatch) {
        executeCommand(fuzzyMatch);
        setTranscript(`Fuzzy matched: ${fuzzyMatch.command}`);
      } else {
        setTranscript(`Command not recognized: ${command}`);
        if (voiceSettings.soundFeedback) {
          playErrorSound();
        }
      }
    }

    setTimeout(() => setIsProcessing(false), 1000);
  };

  const calculateSimilarity = (str1, str2) => {
    const longer = str1.length > str2.length ? str1 : str2;
    const shorter = str1.length > str2.length ? str2 : str1;
    
    let matches = 0;
    for (let i = 0; i < shorter.length; i++) {
      if (longer.toLowerCase().includes(shorter[i])) {
        matches++;
      }
    }
    
    return matches / longer.length;
  };

  const executeCommand = (command) => {
    console.log('Executing command:', command.id, command.action);
    
    switch (command.action) {
      case 'toggleFitnessGaming':
        if (window.toggleFitnessGaming) {
          window.toggleFitnessGaming();
        }
        break;
      case 'toggleAROverlay':
        if (window.toggleAROverlay) {
          window.toggleAROverlay();
        }
        break;
      case 'toggleAIFormAnalyzer':
        if (window.toggleAIFormAnalyzer) {
          window.toggleAIFormAnalyzer();
        }
        break;
      case 'togglePerformanceMonitor':
        if (window.togglePerformanceMonitor) {
          window.togglePerformanceMonitor();
        }
        break;
      case 'toggleWorkoutTracker':
        if (window.toggleWorkoutTracker) {
          window.toggleWorkoutTracker();
        }
        break;
      case 'switchExercise':
        if (window.switchExercise && command.params) {
          window.switchExercise(command.params.exercise);
        }
        break;
      case 'adjustDifficulty':
        if (window.adjustDifficulty && command.params) {
          window.adjustDifficulty(command.params.direction);
        }
        break;
      case 'showStats':
        if (window.showStats) {
          window.showStats();
        }
        break;
      case 'takeScreenshot':
        takeScreenshot();
        break;
      case 'minimizeAll':
        if (window.minimizeAllWindows) {
          window.minimizeAllWindows();
        }
        break;
      case 'maximizeAll':
        if (window.restoreAllWindows) {
          window.restoreAllWindows();
        }
        break;
      default:
        console.warn('Unknown command action:', command.action);
    }

    // Visual feedback
    if (voiceSettings.visualFeedback) {
      showCommandFeedback(command.description);
    }
  };

  const takeScreenshot = () => {
    try {
      // Use Electron's screenshot API if available
      if (window.electronAPI && window.electronAPI.takeScreenshot) {
        window.electronAPI.takeScreenshot();
      } else {
        // Fallback for web
        html2canvas(document.body).then(canvas => {
          const link = document.createElement('a');
          link.download = `screenshot_${Date.now()}.png`;
          link.href = canvas.toDataURL();
          link.click();
        });
      }
    } catch (error) {
      console.error('Screenshot failed:', error);
    }
  };

  const showCommandFeedback = (message) => {
    // Create temporary feedback element
    const feedback = document.createElement('div');
    feedback.className = 'fixed top-4 right-4 bg-green-500 text-white px-4 py-2 rounded-lg shadow-lg z-50 animate-pulse';
    feedback.textContent = message;
    document.body.appendChild(feedback);
    
    setTimeout(() => {
      feedback.remove();
    }, 2000);
  };

  const playSuccessSound = () => {
    if (!audioContextRef.current) return;
    
    const oscillator = audioContextRef.current.createOscillator();
    const gainNode = audioContextRef.current.createGain();
    
    oscillator.connect(gainNode);
    gainNode.connect(audioContextRef.current.destination);
    
    oscillator.frequency.setValueAtTime(800, audioContextRef.current.currentTime);
    gainNode.gain.setValueAtTime(0.1, audioContextRef.current.currentTime);
    
    oscillator.start(audioContextRef.current.currentTime);
    oscillator.stop(audioContextRef.current.currentTime + 0.1);
  };

  const playErrorSound = () => {
    if (!audioContextRef.current) return;
    
    const oscillator = audioContextRef.current.createOscillator();
    const gainNode = audioContextRef.current.createGain();
    
    oscillator.connect(gainNode);
    gainNode.connect(audioContextRef.current.destination);
    
    oscillator.frequency.setValueAtTime(300, audioContextRef.current.currentTime);
    gainNode.gain.setValueAtTime(0.1, audioContextRef.current.currentTime);
    
    oscillator.start(audioContextRef.current.currentTime);
    oscillator.stop(audioContextRef.current.currentTime + 0.2);
  };

  const startListening = () => {
    if (recognitionRef.current && !isListening) {
      try {
        recognitionRef.current.start();
      } catch (error) {
        console.error('Failed to start recognition:', error);
      }
    }
  };

  const stopListening = () => {
    if (recognitionRef.current && isListening) {
      recognitionRef.current.stop();
    }
  };

  const addCustomCommand = () => {
    const command = prompt('Enter new voice command:');
    if (command) {
      setCustomCommands([...customCommands, {
        id: Date.now().toString(),
        command: command,
        description: `Custom command: ${command}`,
        action: 'custom'
      }]);
    }
  };

  const removeCustomCommand = (id) => {
    setCustomCommands(customCommands.filter(cmd => cmd.id !== id));
  };

  // Visual feedback animation
  useEffect(() => {
    if (!voiceSettings.visualFeedback || !audioContextRef.current) return;

    const animate = () => {
      animationRef.current = requestAnimationFrame(animate);
      
      if (analyserRef.current) {
        const dataArray = new Uint8Array(analyserRef.current.frequencyBinCount);
        analyserRef.current.getByteFrequencyData(dataArray);
        
        const average = dataArray.reduce((a, b) => a + b, 0) / dataArray.length;
        // Update visual feedback based on audio levels
      }
    };

    animate();

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [isListening, voiceSettings.visualFeedback]);

  return (
    <div
      id="voice-command-system"
      onMouseDown={onMouseDown}
      className={`absolute bg-black/90 backdrop-blur-xl border border-white/20 rounded-xl shadow-2xl transition-all duration-200 ${
        activeDragElement === 'voice-command-system' ? 'ring-2 ring-blue-500 bg-blue-500/10' : 'ring-1 ring-white/10'
      }`}
      style={{
        left: position.x,
        top: position.y,
        transform: 'translate(-50%, -50%)',
        width: '900px',
        height: '650px',
        zIndex: zIndex
      }}
    >
      {/* Header */}
      <div 
        className="flex items-center justify-between p-4 border-b border-white/10 cursor-move"
        onMouseDown={onMouseDown}
      >
        <div className="flex items-center space-x-3">
          <Brain className="w-5 h-5 text-blue-400" />
          <h3 className="text-white font-semibold">Voice Command System</h3>
          {!isSupported && (
            <span className="text-xs text-red-400 ml-2">Not Supported</span>
          )}
        </div>
        <button onClick={onClose} className="p-1 hover:bg-white/10 rounded-lg transition-colors">
          <X size={16} className="text-gray-400" />
        </button>
      </div>

      {/* Main Content */}
      <div className="p-4">
        <div className="grid grid-cols-2 gap-6">
          {/* Left Panel - Voice Input */}
          <div className="space-y-4">
            {/* Language Selection */}
            <div className="bg-black/50 rounded-lg p-4">
              <div className="flex items-center justify-between mb-3">
                <span className="text-sm font-medium text-gray-300">Language</span>
                <Globe className="w-4 h-4 text-blue-400" />
              </div>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="w-full bg-black/70 border border-white/20 rounded px-3 py-2 text-white text-sm"
              >
                {languages.map(lang => (
                  <option key={lang.code} value={lang.code}>
                    {lang.flag} {lang.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Voice Status */}
            <div className="bg-black/50 rounded-lg p-4">
              <div className="flex items-center justify-between mb-3">
                <span className="text-sm font-medium text-gray-300">Voice Status</span>
                <div className="flex items-center space-x-2">
                  {isListening ? (
                    <>
                      <div className="w-3 h-3 bg-red-500 rounded-full animate-pulse" />
                      <span className="text-red-400 text-sm">Listening</span>
                    </>
                  ) : (
                    <>
                      <MicOff className="w-4 h-4 text-gray-400" />
                      <span className="text-gray-400 text-sm">Ready</span>
                    </>
                  )}
                </div>
              </div>

              {/* Real-time Transcript */}
              <div className="bg-black/70 rounded p-3 min-h-[100px]">
                <div className="text-xs text-gray-400 mb-2">Live Transcript</div>
                <div className="text-white text-sm font-mono">
                  {transcript || 'Waiting for voice input...'}
                </div>
                {confidence > 0 && (
                  <div className="mt-2">
                    <div className="flex items-center justify-between">
                      <span className="text-xs text-gray-400">Confidence</span>
                      <span className={`text-sm font-bold ${
                        confidence > 80 ? 'text-green-400' : 
                        confidence > 60 ? 'text-yellow-400' : 'text-red-400'
                      }`}>
                        {confidence}%
                      </span>
                    </div>
                  </div>
                )}
              </div>

              {/* Control Buttons */}
              <div className="flex space-x-2 mt-4">
                <button
                  onClick={startListening}
                  disabled={!isSupported || isListening}
                  className={`flex-1 px-3 py-2 rounded-lg font-medium transition-colors ${
                    !isSupported ? 'bg-gray-600 text-gray-400 cursor-not-allowed' :
                    isListening ? 'bg-red-600 hover:bg-red-700 text-white' :
                    'bg-green-600 hover:bg-green-700 text-white'
                  }`}
                >
                  {isListening ? <MicOff size={16} /> : <Mic size={16} />}
                  {isListening ? 'Stop' : 'Start'}
                </button>
              </div>
            </div>

            {/* Last Command */}
            {lastCommand && (
              <div className="bg-black/50 rounded-lg p-4">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-gray-300">Last Command</span>
                  <Command className="w-4 h-4 text-green-400" />
                </div>
                <div className="text-white text-sm">
                  <div className="font-mono">{lastCommand}</div>
                </div>
              </div>
            )}
          </div>

          {/* Right Panel - Commands & Settings */}
          <div className="space-y-4">
            {/* Commands List */}
            <div className="bg-black/50 rounded-lg p-4 max-h-[300px] overflow-y-auto">
              <div className="flex items-center justify-between mb-3">
                <span className="text-sm font-medium text-gray-300">Available Commands</span>
                <ChevronRight className="w-4 h-4 text-blue-400" />
              </div>
              
              <div className="space-y-2">
                {availableCommands.map(cmd => (
                  <div key={cmd.id} className="bg-black/70 rounded p-2 hover:bg-black/80 transition-colors">
                    <div className="flex items-center justify-between">
                      <div>
                        <div className="text-white text-sm font-medium">{cmd.command}</div>
                        <div className="text-xs text-gray-400">{cmd.description}</div>
                      </div>
                      {cmd.category && (
                        <span className={`text-xs px-2 py-1 rounded ${
                          cmd.category === 'fitness' ? 'bg-green-600 text-white' :
                          cmd.category === 'ar' ? 'bg-purple-600 text-white' :
                          cmd.category === 'analysis' ? 'bg-blue-600 text-white' :
                          'bg-gray-600 text-white'
                        }`}>
                          {cmd.category}
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>

              {/* Custom Commands */}
              {customCommands.length > 0 && (
                <div className="mt-4 pt-4 border-t border-white/10">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-gray-300">Custom Commands</span>
                    <button
                      onClick={addCustomCommand}
                      className="text-xs bg-blue-600 hover:bg-blue-700 text-white px-2 py-1 rounded"
                    >
                      Add
                    </button>
                  </div>
                  {customCommands.map(cmd => (
                    <div key={cmd.id} className="bg-black/70 rounded p-2 mb-2">
                      <div className="flex items-center justify-between">
                        <div className="text-white text-sm">{cmd.command}</div>
                        <button
                          onClick={() => removeCustomCommand(cmd.id)}
                          className="text-xs text-red-400 hover:text-red-300"
                        >
                          Remove
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Settings */}
            <div className="bg-black/50 rounded-lg p-4">
              <div className="flex items-center justify-between mb-3">
                <span className="text-sm font-medium text-gray-300">Settings</span>
                <Settings className="w-4 h-4 text-blue-400" />
              </div>
              
              <div className="space-y-3">
                {/* Sensitivity */}
                <div>
                  <label className="text-xs text-gray-400 block mb-1">Sensitivity</label>
                  <select
                    value={voiceSettings.sensitivity}
                    onChange={(e) => setVoiceSettings({...voiceSettings, sensitivity: e.target.value})}
                    className="w-full bg-black/70 border border-white/20 rounded px-2 py-1 text-white text-sm"
                  >
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                  </select>
                </div>

                {/* Auto Execute */}
                <div className="flex items-center justify-between">
                  <label className="text-xs text-gray-400">Auto Execute Commands</label>
                  <button
                    onClick={() => setVoiceSettings({...voiceSettings, autoExecute: !voiceSettings.autoExecute})}
                    className={`px-3 py-1 rounded text-xs font-medium transition-colors ${
                      voiceSettings.autoExecute 
                        ? 'bg-green-600 hover:bg-green-700 text-white' 
                        : 'bg-gray-600 hover:bg-gray-700 text-white'
                    }`}
                  >
                    {voiceSettings.autoExecute ? 'ON' : 'OFF'}
                  </button>
                </div>

                {/* Visual Feedback */}
                <div className="flex items-center justify-between">
                  <label className="text-xs text-gray-400">Visual Feedback</label>
                  <button
                    onClick={() => setVoiceSettings({...voiceSettings, visualFeedback: !voiceSettings.visualFeedback})}
                    className={`px-3 py-1 rounded text-xs font-medium transition-colors ${
                      voiceSettings.visualFeedback 
                        ? 'bg-green-600 hover:bg-green-700 text-white' 
                        : 'bg-gray-600 hover:bg-gray-700 text-white'
                    }`}
                  >
                    {voiceSettings.visualFeedback ? 'ON' : 'OFF'}
                  </button>
                </div>

                {/* Sound Feedback */}
                <div className="flex items-center justify-between">
                  <label className="text-xs text-gray-400">Sound Feedback</label>
                  <button
                    onClick={() => setVoiceSettings({...voiceSettings, soundFeedback: !voiceSettings.soundFeedback})}
                    className={`px-3 py-1 rounded text-xs font-medium transition-colors ${
                      voiceSettings.soundFeedback 
                        ? 'bg-green-600 hover:bg-green-700 text-white' 
                        : 'bg-gray-600 hover:bg-gray-700 text-white'
                    }`}
                  >
                    {voiceSettings.soundFeedback ? 'ON' : 'OFF'}
                  </button>
                </div>
              </div>
            </div>

            {/* Voice Visualization */}
            {voiceSettings.visualFeedback && (
              <div className="bg-black/50 rounded-lg p-4">
                <div className="flex items-center justify-between mb-3">
                  <span className="text-sm font-medium text-gray-300">Voice Activity</span>
                  <Volume2 className="w-4 h-4 text-green-400" />
                </div>
                <div className="h-20 bg-black/70 rounded flex items-center justify-center">
                  <div className="flex space-x-1">
                    {[...Array(20)].map((_, i) => (
                      <div
                        key={i}
                        className="w-1 bg-green-400 rounded-full transition-all duration-100"
                        style={{
                          height: `${Math.random() * 30 + 10}px`,
                          opacity: isListening ? 0.8 : 0.2
                        }}
                      />
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default VoiceCommandSystem;
