import React, { useState, useRef, useCallback, useEffect } from 'react';
import { Play, Pause, RotateCcw, Trophy, Flame, Zap, Target, Heart, Star, Gamepad2, Volume2, VolumeX, X } from 'lucide-react';
import * as posenet from '@tensorflow-models/posenet';
import '@tensorflow/tfjs';

const FitnessGaming = ({ socket, onClose, position, onMouseDown, activeDragElement, setActiveDragElement, zIndex }) => {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [score, setScore] = useState(0);
  const [level, setLevel] = useState(1);
  const [streak, setStreak] = useState(0);
  const [combo, setCombo] = useState(0);
  const [calories, setCalories] = useState(0);
  const [heartRate, setHeartRate] = useState(0);
  const [currentExercise, setCurrentExercise] = useState('squats');
  const [targetZone, setTargetZone] = useState(null);
  const [isInTargetZone, setIsInTargetZone] = useState(false);
  const [gameMode, setGameMode] = useState('endurance'); // endurance, strength, cardio
  const [soundEnabled, setSoundEnabled] = useState(true);
  const [particles, setParticles] = useState([]);
  const [powerUps, setPowerUps] = useState([]);
  const [obstacles, setObstacles] = useState([]);
  const [gameTime, setGameTime] = useState(0);
  const [highScore, setHighScore] = useState(0);
  const animationRef = useRef(null);
  const netRef = useRef(null);
  const lastPoseRef = useRef(null);

  const exercises = {
    squats: { name: 'Power Squats', color: '#8B5CF6', difficulty: 1, caloriesPerRep: 0.32 },
    pushups: { name: 'Hero Pushups', color: '#EF4444', difficulty: 2, caloriesPerRep: 0.36 },
    jumping_jacks: { name: 'Jumping Jacks', color: '#10B981', difficulty: 1, caloriesPerRep: 0.2 },
    lunges: { name: 'Lunge Attack', color: '#F59E0B', difficulty: 2, caloriesPerRep: 0.25 },
    burpees: { name: 'Burpee Blast', color: '#EC4899', difficulty: 3, caloriesPerRep: 0.5 }
  };

  const gameModes = {
    endurance: { name: 'Endurance Challenge', description: 'Last as long as possible', multiplier: 1.0 },
    strength: { name: 'Power Mode', description: 'Maximum reps in time', multiplier: 1.5 },
    cardio: { name: 'Cardio Rush', description: 'Speed and agility', multiplier: 1.2 }
  };

  // Initialize pose detection
  useEffect(() => {
    const initializePoseNet = async () => {
      try {
        // Optimized PoseNet configuration for better performance
        const net = await posenet.load({
          architecture: 'MobileNetV1',
          outputStride: 32, // Increased for better performance
          inputResolution: { width: 320, height: 240 }, // Reduced resolution
          multiplier: 0.5 // Lower multiplier for speed
        });
        netRef.current = net;
        
        if (videoRef.current && canvasRef.current) {
          // Request lower resolution for better performance
          const stream = await navigator.mediaDevices.getUserMedia({
            video: { 
              width: { ideal: 320, max: 640 },
              height: { ideal: 240, max: 480 },
              facingMode: 'user'
            }
          });
          
          videoRef.current.srcObject = stream;
          await videoRef.current.play();
        }
      } catch (error) {
        console.error('Failed to initialize pose detection:', error);
      }
    };

    initializePoseNet();

    return () => {
      if (videoRef.current && videoRef.current.srcObject) {
        videoRef.current.srcObject.getTracks().forEach(track => track.stop());
      }
    };
  }, []);

  const renderGame = useCallback(() => {
    // Game rendering is handled in drawPose function
  }, []);

  // Game loop with performance optimization
  useEffect(() => {
    if (!isPlaying) return;

    let frameSkip = 0;
    const targetFPS = 30; // Reduced from 60 for better performance
    const frameInterval = 1000 / targetFPS;
    let then = performance.now();

    const gameLoop = () => {
      const now = performance.now();
      const elapsed = now - then;

      // Skip frames to maintain target FPS
      if (elapsed > frameInterval) {
        then = now - (elapsed % frameInterval);
        
        // Run pose detection every other frame for performance
        if (frameSkip % 2 === 0) {
          detectPose();
        }
        frameSkip++;
        
        updateGameLogic();
        renderGame();
      }
      
      animationRef.current = requestAnimationFrame(gameLoop);
    };

    gameLoop();

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [isPlaying]);

  const detectPose = async () => {
    if (!netRef.current || !videoRef.current || !canvasRef.current) return;

    try {
      const pose = await netRef.current.estimateSinglePose(videoRef.current, {
        flipHorizontal: true
      });

      if (pose && pose.keypoints) {
        drawPose(pose);
        analyzeExercise(pose.keypoints);
        lastPoseRef.current = pose;
      }
    } catch (error) {
      console.error('Pose detection error:', error);
    }
  };

  const drawPose = (pose) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    
    canvas.width = 640;
    canvas.height = 480;

    // Clear and draw video
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (videoRef.current) {
      ctx.save();
      ctx.scale(-1, 1);
      ctx.translate(-canvas.width, 0);
      ctx.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);
      ctx.restore();
    }

    // Draw game overlay
    drawGameOverlay(ctx);

    // Draw pose skeleton
    if (window.posenet && pose.keypoints) {
      ctx.strokeStyle = '#00FF00';
      ctx.lineWidth = 3;
      ctx.shadowColor = '#00FF00';
      ctx.shadowBlur = 10;

      const adjacentKeyPoints = window.posenet.getAdjacentKeyPoints(pose.keypoints, 0.5);
      adjacentKeyPoints.forEach(keypoints => {
        ctx.beginPath();
        ctx.moveTo(keypoints[0].position.x, keypoints[0].position.y);
        ctx.lineTo(keypoints[1].position.x, keypoints[1].position.y);
        ctx.stroke();
      });

      // Draw keypoints
      pose.keypoints.forEach(keypoint => {
        if (keypoint.score > 0.5) {
          ctx.fillStyle = isInTargetZone ? '#FFD700' : '#00FF00';
          ctx.beginPath();
          ctx.arc(keypoint.position.x, keypoint.position.y, 8, 0, 2 * Math.PI);
          ctx.fill();
        }
      });
    }
  };

  const drawGameOverlay = (ctx) => {
    // Draw target zone
    if (targetZone) {
      ctx.strokeStyle = isInTargetZone ? '#FFD700' : '#FF6B6B';
      ctx.lineWidth = 3;
      ctx.setLineDash([10, 5]);
      ctx.strokeRect(targetZone.x, targetZone.y, targetZone.width, targetZone.height);
      ctx.setLineDash([]);
    }

    // Draw particles
    particles.forEach(particle => {
      ctx.fillStyle = particle.color;
      ctx.globalAlpha = particle.alpha;
      ctx.beginPath();
      ctx.arc(particle.x, particle.y, particle.size, 0, 2 * Math.PI);
      ctx.fill();
    });
    ctx.globalAlpha = 1;

    // Draw power-ups
    powerUps.forEach(powerUp => {
      ctx.fillStyle = powerUp.color;
      ctx.shadowColor = powerUp.color;
      ctx.shadowBlur = 15;
      ctx.beginPath();
      ctx.arc(powerUp.x, powerUp.y, 15, 0, 2 * Math.PI);
      ctx.fill();
      ctx.shadowBlur = 0;
    });

    // Draw obstacles
    obstacles.forEach(obstacle => {
      ctx.fillStyle = obstacle.color;
      ctx.fillRect(obstacle.x, obstacle.y, obstacle.width, obstacle.height);
    });
  };

  const analyzeExercise = (keypoints) => {
    const exercise = exercises[currentExercise];
    let isInZone = false;
    let angle = 0;

    switch (currentExercise) {
      case 'squats':
        const leftHip = keypoints.find(kp => kp.part === 'leftHip');
        const leftKnee = keypoints.find(kp => kp.part === 'leftKnee');
        const leftAnkle = keypoints.find(kp => kp.part === 'leftAnkle');
        
        if (leftHip && leftKnee && leftAnkle && leftHip.score > 0.5 && leftKnee.score > 0.5 && leftAnkle.score > 0.5) {
          angle = calculateAngle(leftHip.position, leftKnee.position, leftAnkle.position);
          isInZone = angle < 95 && angle > 85; // Target zone for squats
        }
        break;

      case 'pushups':
        const shoulder = keypoints.find(kp => kp.part === 'leftShoulder');
        const elbow = keypoints.find(kp => kp.part === 'leftElbow');
        const wrist = keypoints.find(kp => kp.part === 'leftWrist');
        
        if (shoulder && elbow && wrist && shoulder.score > 0.5 && elbow.score > 0.5 && wrist.score > 0.5) {
          angle = calculateAngle(shoulder.position, elbow.position, wrist.position);
          isInZone = angle < 100 && angle > 90; // Target zone for pushups
        }
        break;

      case 'jumping_jacks':
        const leftShoulderJJ = keypoints.find(kp => kp.part === 'leftShoulder');
        const leftWristJJ = keypoints.find(kp => kp.part === 'leftWrist');
        const leftHipJJ = keypoints.find(kp => kp.part === 'leftHip');
        
        if (leftShoulderJJ && leftWristJJ && leftHipJJ && leftShoulderJJ.score > 0.5 && leftWristJJ.score > 0.5 && leftHipJJ.score > 0.5) {
          const armAngle = calculateAngle(leftHipJJ.position, leftShoulderJJ.position, leftWristJJ.position);
          isInZone = armAngle > 120; // Arms up for jumping jacks
        }
        break;
    }

    setIsInTargetZone(isInZone);
    
    if (isInZone && !isInTargetZone) {
      onTargetZoneHit();
    }
  };

  const calculateAngle = (pointA, pointB, pointC) => {
    const radians = Math.atan2(pointC.y - pointB.y, pointC.x - pointB.x) -
                    Math.atan2(pointA.y - pointB.y, pointA.x - pointB.x);
    let angle = Math.abs(radians * 180.0 / Math.PI);
    if (angle > 180.0) angle = 360 - angle;
    return angle;
  };

  const onTargetZoneHit = () => {
    const exercise = exercises[currentExercise];
    const mode = gameModes[gameMode];
    
    // Calculate score
    const baseScore = 10 * exercise.difficulty;
    const comboBonus = combo * 5;
    const streakBonus = streak * 2;
    const modeMultiplier = mode.multiplier;
    
    const totalScore = Math.round((baseScore + comboBonus + streakBonus) * modeMultiplier);
    setScore(prev => prev + totalScore);
    
    // Update stats
    setStreak(prev => prev + 1);
    setCombo(prev => prev + 1);
    setCalories(prev => prev + exercise.caloriesPerRep);
    
    // Create particles
    createParticles();
    
    // Check for power-up collection
    checkPowerUpCollection();
    
    // Play sound
    if (soundEnabled) {
      playSuccessSound();
    }
    
    // Level up check
    if (score > level * 100) {
      levelUp();
    }
  };

  const createParticles = () => {
    const newParticles = [];
    for (let i = 0; i < 10; i++) {
      newParticles.push({
        x: 320 + (Math.random() - 0.5) * 100,
        y: 240 + (Math.random() - 0.5) * 100,
        vx: (Math.random() - 0.5) * 5,
        vy: (Math.random() - 0.5) * 5,
        size: Math.random() * 5 + 2,
        color: exercises[currentExercise].color,
        alpha: 1,
        life: 30
      });
    }
    setParticles(prev => [...prev, ...newParticles]);
  };

  const updateGameLogic = () => {
    // Update game time
    setGameTime(prev => prev + 1);
    
    // Update particles
    setParticles(prev => prev
      .map(p => ({
        ...p,
        x: p.x + p.vx,
        y: p.y + p.vy,
        vy: p.vy + 0.2, // gravity
        alpha: p.alpha - 0.03,
        life: p.life - 1
      }))
      .filter(p => p.life > 0)
    );
    
    // Spawn power-ups
    if (Math.random() < 0.01) {
      spawnPowerUp();
    }
    
    // Spawn obstacles
    if (Math.random() < 0.005) {
      spawnObstacle();
    }
    
    // Update heart rate simulation
    setHeartRate(120 + Math.sin(Date.now() * 0.001) * 20 + Math.random() * 10);
  };

  const spawnPowerUp = () => {
    const types = ['double_points', 'slow_time', 'shield', 'magnet'];
    const colors = ['#FFD700', '#00FF00', '#00FFFF', '#FF69B4'];
    const type = types[Math.floor(Math.random() * types.length)];
    
    setPowerUps(prev => [...prev, {
      id: Date.now(),
      x: Math.random() * 600 + 20,
      y: Math.random() * 400 + 40,
      type: type,
      color: colors[types.indexOf(type)],
      duration: 300
    }]);
  };

  const spawnObstacle = () => {
    setObstacles(prev => [...prev, {
      id: Date.now(),
      x: Math.random() * 600 + 20,
      y: Math.random() * 400 + 40,
      width: 50,
      height: 50,
      color: '#FF6B6B',
      duration: 200
    }]);
  };

  const checkPowerUpCollection = () => {
    // Simple proximity check for power-up collection
    setPowerUps(prev => prev.filter(powerUp => {
      const distance = Math.sqrt(
        Math.pow(powerUp.x - 320, 2) + Math.pow(powerUp.y - 240, 2)
      );
      return distance > 50; // Collect if close enough
    }));
  };

  const levelUp = () => {
    setLevel(prev => prev + 1);
    createParticles();
    if (soundEnabled) {
      playLevelUpSound();
    }
  };

  const playSuccessSound = () => {
    // Create a simple success sound using Web Audio API
    const audioContext = new (window.AudioContext || window.webkitAudioContext)();
    const oscillator = audioContext.createOscillator();
    const gainNode = audioContext.createGain();
    
    oscillator.connect(gainNode);
    gainNode.connect(audioContext.destination);
    
    oscillator.frequency.value = 800;
    oscillator.type = 'sine';
    gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
    gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.1);
    
    oscillator.start(audioContext.currentTime);
    oscillator.stop(audioContext.currentTime + 0.1);
  };

  const playLevelUpSound = () => {
    const audioContext = new (window.AudioContext || window.webkitAudioContext)();
    const notes = [523, 659, 784]; // C, E, G
    
    notes.forEach((freq, index) => {
      const oscillator = audioContext.createOscillator();
      const gainNode = audioContext.createGain();
      
      oscillator.connect(gainNode);
      gainNode.connect(audioContext.destination);
      
      oscillator.frequency.value = freq;
      oscillator.type = 'sine';
      gainNode.gain.setValueAtTime(0.2, audioContext.currentTime + index * 0.1);
      gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + index * 0.1 + 0.2);
      
      oscillator.start(audioContext.currentTime + index * 0.1);
      oscillator.stop(audioContext.currentTime + index * 0.1 + 0.2);
    });
  };

  const startGame = () => {
    setIsPlaying(true);
    setScore(0);
    setLevel(1);
    setStreak(0);
    setCombo(0);
    setGameTime(0);
    setParticles([]);
    setPowerUps([]);
    setObstacles([]);
  };

  const pauseGame = () => {
    setIsPlaying(false);
  };

  const resetGame = () => {
    setIsPlaying(false);
    setScore(0);
    setLevel(1);
    setStreak(0);
    setCombo(0);
    setGameTime(0);
    setCalories(0);
    setParticles([]);
    setPowerUps([]);
    setObstacles([]);
  };

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div
      id="fitness-gaming"
      onMouseDown={onMouseDown}
      className={`absolute bg-black/90 backdrop-blur-xl border border-white/20 rounded-xl shadow-2xl transition-all duration-200 ${
        activeDragElement === 'fitness-gaming' ? 'ring-2 ring-purple-500 bg-purple-500/10' : 'ring-1 ring-white/10'
      }`}
      style={{
        left: position.x,
        top: position.y,
        transform: 'translate(-50%, -50%)',
        width: '800px',
        height: '600px',
        zIndex: zIndex
      }}
    >
      {/* Header */}
      <div 
        className="flex items-center justify-between p-3 border-b border-white/10 cursor-move"
        onMouseDown={onMouseDown}
      >
        <div className="flex items-center space-x-2">
          <Gamepad2 className="w-4 h-4 text-purple-400" />
          <h3 className="text-white font-semibold">Fitness Gaming</h3>
        </div>
        <div className="flex items-center space-x-2">
          <button
            onClick={() => setSoundEnabled(!soundEnabled)}
            className="p-1 hover:bg-white/10 rounded-lg transition-colors"
          >
            {soundEnabled ? <Volume2 size={16} className="text-gray-400" /> : <VolumeX size={16} className="text-gray-400" />}
          </button>
          <button onClick={onClose} className="p-1 hover:bg-white/10 rounded-lg transition-colors">
            <X size={16} className="text-gray-400" />
          </button>
        </div>
      </div>

      {/* Game Stats */}
      <div className="p-3 border-b border-white/10">
        <div className="grid grid-cols-6 gap-2 text-center">
          <div className="bg-black/50 rounded-lg p-2">
            <div className="text-yellow-400 text-lg font-bold">{score}</div>
            <div className="text-xs text-gray-400">Score</div>
          </div>
          <div className="bg-black/50 rounded-lg p-2">
            <div className="text-purple-400 text-lg font-bold">{level}</div>
            <div className="text-xs text-gray-400">Level</div>
          </div>
          <div className="bg-black/50 rounded-lg p-2">
            <div className="text-orange-400 text-lg font-bold">{streak}</div>
            <div className="text-xs text-gray-400">Streak</div>
          </div>
          <div className="bg-black/50 rounded-lg p-2">
            <div className="text-pink-400 text-lg font-bold">{combo}x</div>
            <div className="text-xs text-gray-400">Combo</div>
          </div>
          <div className="bg-black/50 rounded-lg p-2">
            <div className="text-red-400 text-lg font-bold">{Math.round(calories)}</div>
            <div className="text-xs text-gray-400">Calories</div>
          </div>
          <div className="bg-black/50 rounded-lg p-2">
            <div className="text-green-400 text-lg font-bold">{Math.round(heartRate)}</div>
            <div className="text-xs text-gray-400">BPM</div>
          </div>
        </div>
      </div>

      {/* Game Controls */}
      <div className="p-3 border-b border-white/10">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <select
              value={currentExercise}
              onChange={(e) => setCurrentExercise(e.target.value)}
              className="bg-black/50 border border-white/20 rounded px-2 py-1 text-sm text-white"
            >
              {Object.entries(exercises).map(([key, exercise]) => (
                <option key={key} value={key}>{exercise.name}</option>
              ))}
            </select>
            
            <select
              value={gameMode}
              onChange={(e) => setGameMode(e.target.value)}
              className="bg-black/50 border border-white/20 rounded px-2 py-1 text-sm text-white"
            >
              {Object.entries(gameModes).map(([key, mode]) => (
                <option key={key} value={key}>{mode.name}</option>
              ))}
            </select>
          </div>

          <div className="flex items-center space-x-2">
            <div className="text-cyan-400 text-sm font-mono">
              {formatTime(gameTime)}
            </div>
            
            {!isPlaying ? (
              <button
                onClick={startGame}
                className="flex items-center space-x-1 px-3 py-1 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors"
              >
                <Play size={16} />
                <span>Start</span>
              </button>
            ) : (
              <button
                onClick={pauseGame}
                className="flex items-center space-x-1 px-3 py-1 bg-yellow-600 hover:bg-yellow-700 text-white rounded-lg transition-colors"
              >
                <Pause size={16} />
                <span>Pause</span>
              </button>
            )}
            
            <button
              onClick={resetGame}
              className="flex items-center space-x-1 px-3 py-1 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors"
            >
              <RotateCcw size={16} />
              <span>Reset</span>
            </button>
          </div>
        </div>
      </div>

      {/* Game Canvas */}
      <div className="flex-1 p-3">
        <div className="relative w-full h-full bg-black/50 rounded-lg overflow-hidden">
          <video ref={videoRef} className="hidden" autoPlay playsInline muted />
          <canvas ref={canvasRef} className="w-full h-full" />
          
          {!isPlaying && (
            <div className="absolute inset-0 flex items-center justify-center bg-black/70 rounded-lg">
              <div className="text-center">
                <Trophy className="w-16 h-16 text-yellow-400 mx-auto mb-4" />
                <h4 className="text-white text-xl font-bold mb-2">Fitness Gaming</h4>
                <p className="text-gray-400 text-sm mb-4">Hit the target zones to score points!</p>
                <div className="text-left bg-black/50 rounded p-3 text-xs text-gray-300">
                  <p>🎯 Hit target zones for points</p>
                  <p>⚡ Build combos for multipliers</p>
                  <p>🏆 Level up for challenges</p>
                  <p>💪 Track calories burned</p>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* High Score */}
      {highScore > 0 && (
        <div className="p-2 border-t border-white/10 text-center">
          <div className="text-yellow-400 text-sm">
            🏆 High Score: {highScore}
          </div>
        </div>
      )}
    </div>
  );
};

export default FitnessGaming;
