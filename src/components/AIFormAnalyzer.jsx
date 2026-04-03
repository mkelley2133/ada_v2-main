import React, { useState, useRef, useCallback, useEffect } from 'react';
import { Brain, Target, TrendingUp, AlertTriangle, CheckCircle, Activity, Zap, Award, BarChart3, X } from 'lucide-react';
import * as posenet from '@tensorflow-models/posenet';
import '@tensorflow/tfjs';

const AIFormAnalyzer = ({ socket, onClose, position, onMouseDown, activeDragElement, setActiveDragElement, zIndex }) => {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [currentExercise, setCurrentExercise] = useState('squats');
  const [formScore, setFormScore] = useState(0);
  const [formFeedback, setFormFeedback] = useState([]);
  const [jointAngles, setJointAngles] = useState({});
  const [movementAnalysis, setMovementAnalysis] = useState({});
  const [recommendations, setRecommendations] = useState([]);
  const [exerciseHistory, setExerciseHistory] = useState([]);
  const [personalBest, setPersonalBest] = useState({});
  const [realTimeTips, setRealTimeTips] = useState([]);
  const [difficulty, setDifficulty] = useState('beginner');
  const [aiInsights, setAiInsights] = useState([]);
  const netRef = useRef(null);
  const analysisHistory = useRef([]);
  const lastAiAnalysisTime = useRef(0);

  const exercises = {
    squats: {
      name: 'Squats',
      joints: ['leftHip', 'leftKnee', 'leftAnkle', 'rightHip', 'rightKnee', 'rightAnkle'],
      idealAngles: { knee: 90, hip: 45 },
      commonMistakes: ['knees_valgus', 'leaning_forward', 'insufficient_depth', 'heel_lift']
    },
    pushups: {
      name: 'Pushups',
      joints: ['leftShoulder', 'leftElbow', 'leftWrist', 'rightShoulder', 'rightElbow', 'rightWrist'],
      idealAngles: { elbow: 90, shoulder: 180 },
      commonMistakes: ['sagging_hips', 'incomplete_rep', 'flared_elbows', 'head_position']
    },
    lunges: {
      name: 'Lunges',
      joints: ['leftHip', 'leftKnee', 'leftAnkle', 'rightHip', 'rightKnee', 'rightAnkle'],
      idealAngles: { knee: 90, hip: 90 },
      commonMistakes: ['knee_over_toe', 'leaning_torso', 'unstable_balance', 'shallow_lunge']
    },
    planks: {
      name: 'Planks',
      joints: ['leftShoulder', 'leftHip', 'leftAnkle', 'rightShoulder', 'rightHip', 'rightAnkle'],
      idealAngles: { shoulder: 180, hip: 180 },
      commonMistakes: ['sagging_hips', 'raised_head', 'arched_back', 'shoulder_elevation']
    }
  };

  const difficulties = {
    beginner: { name: 'Beginner', tolerance: 15, feedbackLevel: 'detailed' },
    intermediate: { name: 'Intermediate', tolerance: 10, feedbackLevel: 'normal' },
    advanced: { name: 'Advanced', tolerance: 5, feedbackLevel: 'minimal' }
  };

  // Initialize pose detection
  useEffect(() => {
    const initializeAnalyzer = async () => {
      try {
        const net = await posenet.load({
          architecture: 'MobileNetV1',
          outputStride: 16,
          inputResolution: { width: 640, height: 480 },
          multiplier: 0.75
        });
        netRef.current = net;

        const stream = await navigator.mediaDevices.getUserMedia({
          video: { width: 640, height: 480, facingMode: 'user' }
        });
        
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          
          // Wait for video to be ready before playing
          videoRef.current.onloadedmetadata = () => {
            videoRef.current.play().then(() => {
              console.log('AIFormAnalyzer: Video playing successfully');
            }).catch(err => {
              console.error('AIFormAnalyzer: Video play failed:', err);
            });
          };
        }
      } catch (error) {
        console.error('Failed to initialize AI Form Analyzer:', error);
      }
    };

    initializeAnalyzer();

    // Listen for AI analysis responses
    if (socket) {
      socket.on('form_analysis_response', (data) => {
        console.log('[AI Form Analyzer] Received AI analysis:', data);
        if (data.insights) {
          setAiInsights(data.insights);
        }
        if (data.recommendations) {
          setRecommendations(prev => [...prev, ...data.recommendations]);
        }
      });
    }

    return () => {
      if (videoRef.current && videoRef.current.srcObject) {
        videoRef.current.srcObject.getTracks().forEach(track => track.stop());
      }
      if (socket) {
        socket.off('form_analysis_response');
      }
    };
  }, [socket]);

  // Real-time analysis loop
  useEffect(() => {
    if (!isAnalyzing) return;

    const analyzeForm = async () => {
      if (!netRef.current || !videoRef.current) return;

      try {
        const pose = await netRef.current.estimateSinglePose(videoRef.current, {
          flipHorizontal: true
        });

        if (pose && pose.keypoints) {
          analyzeExerciseForm(pose.keypoints);
          drawAnalysis(pose);
        } else {
          console.warn('Pose detected but no keypoints available');
        }
      } catch (error) {
        console.error('Form analysis error:', error);
      }

      setTimeout(analyzeForm, 100); // Analyze at 10 FPS
    };

    analyzeForm();
  }, [isAnalyzing, currentExercise, difficulty]);

  const analyzeExerciseForm = (keypoints) => {
    const exercise = exercises[currentExercise];
    const difficultySettings = difficulties[difficulty];
    const angles = calculateJointAngles(keypoints, exercise.joints);
    
    setJointAngles(angles);

    // Calculate basic form score
    let score = 100;
    const feedback = [];
    const tips = [];

    // Analyze each joint angle
    Object.entries(exercise.idealAngles).forEach(([joint, idealAngle]) => {
      const currentAngle = angles[joint];
      if (currentAngle) {
        const deviation = Math.abs(currentAngle - idealAngle);
        const tolerance = difficultySettings.tolerance;
        
        if (deviation > tolerance) {
          score -= Math.min(20, deviation - tolerance);
          feedback.push(`${joint}: ${Math.round(deviation)}° off ideal`);
          
          // Generate real-time tips
          if (deviation > tolerance) {
            if (joint === 'knee' && currentExercise === 'squats') {
              tips.push('Keep your knees aligned with your feet');
            } else if (joint === 'elbow' && currentExercise === 'pushups') {
              tips.push('Keep elbows at 90° angle');
            }
          }
        }
      }
    });

    // Detect common mistakes
    const mistakes = detectCommonMistakes(keypoints, exercise.commonMistakes);
    mistakes.forEach(mistake => {
      score -= 10;
      feedback.push({
        type: 'mistake',
        message: mistake.description,
        severity: mistake.severity
      });
    });

    // Analyze movement patterns
    const movement = analyzeMovementPatterns(keypoints);
    setMovementAnalysis(movement);

    // Generate recommendations
    const recs = generateRecommendations(score, feedback, movement);
    setRecommendations(recs);

    setFormScore(Math.max(0, Math.round(score)));
    setFormFeedback(feedback);
    setRealTimeTips(tips);

    // Update exercise history
    updateExerciseHistory(score);
  };

  const calculateJointAngles = (keypoints, relevantJoints) => {
    const angles = {};
    const points = {};

    // Extract relevant keypoints
    relevantJoints.forEach(joint => {
      const keypoint = keypoints.find(kp => kp.part === joint);
      if (keypoint && keypoint.score > 0.5) {
        points[joint] = keypoint.position;
      }
    });

    // Calculate angles based on exercise type
    if (currentExercise === 'squats') {
      if (points.leftHip && points.leftKnee && points.leftAnkle) {
        angles.knee = calculateAngle(points.leftHip, points.leftKnee, points.leftAnkle);
      }
      if (points.leftShoulder && points.leftHip && points.leftKnee) {
        angles.hip = calculateAngle(points.leftShoulder, points.leftHip, points.leftKnee);
      }
    } else if (currentExercise === 'pushups') {
      if (points.leftShoulder && points.leftElbow && points.leftWrist) {
        angles.elbow = calculateAngle(points.leftShoulder, points.leftElbow, points.leftWrist);
      }
      if (points.leftElbow && points.leftShoulder && points.leftHip) {
        angles.shoulder = calculateAngle(points.leftElbow, points.leftShoulder, points.leftHip);
      }
    }

    return angles;
  };

  const calculateAngle = (pointA, pointB, pointC) => {
    const radians = Math.atan2(pointC.y - pointB.y, pointC.x - pointB.x) -
                    Math.atan2(pointA.y - pointB.y, pointA.x - pointB.x);
    let angle = Math.abs(radians * 180.0 / Math.PI);
    if (angle > 180.0) angle = 360 - angle;
    return angle;
  };

  const detectCommonMistakes = (keypoints, mistakeTypes) => {
    const mistakes = [];
    
    mistakeTypes.forEach(mistake => {
      if (detectMistake(keypoints, mistake)) {
        mistakes.push({
          type: mistake,
          description: getMistakeDescription(mistake),
          severity: 'medium'
        });
      }
    });

    return mistakes;
  };

  const detectMistake = (keypoints, mistakeType) => {
    // Simplified mistake detection logic
    switch (mistakeType) {
      case 'knees_valgus':
        // Check if knees are caving inward
        const leftKnee = keypoints.find(kp => kp.part === 'leftKnee');
        const rightKnee = keypoints.find(kp => kp.part === 'rightKnee');
        return leftKnee && rightKnee && Math.abs(leftKnee.position.x - rightKnee.position.x) < 50;
      
      case 'sagging_hips':
        // Check if hips are too low
        const leftHip = keypoints.find(kp => kp.part === 'leftHip');
        const leftShoulder = keypoints.find(kp => kp.part === 'leftShoulder');
        return leftHip && leftShoulder && leftHip.position.y > leftShoulder.position.y + 100;
      
      case 'flared_elbows':
        // Check if elbows are too wide
        const leftElbow = keypoints.find(kp => kp.part === 'leftElbow');
        const rightElbow = keypoints.find(kp => kp.part === 'rightElbow');
        return leftElbow && rightElbow && 
               Math.abs(leftElbow.position.x - rightElbow.position.x) > 150;
      
      default:
        return false;
    }
  };

  const getMistakeDescription = (mistakeType) => {
    const descriptions = {
      knees_valgus: 'Knees are caving inward - keep them aligned with feet',
      sagging_hips: 'Hips are too low - maintain a straight line',
      flared_elbows: 'Elbows are too wide - keep them closer to body',
      leaning_forward: 'Leaning too far forward - keep torso upright',
      insufficient_depth: 'Not going deep enough - increase range of motion',
      heel_lift: 'Heels are lifting - keep feet flat on ground'
    };
    return descriptions[mistakeType] || 'Form issue detected';
  };

  const analyzeMovementPatterns = (keypoints) => {
    // Store current pose in history for movement analysis
    analysisHistory.current.push({
      timestamp: Date.now(),
      keypoints: keypoints
    });

    // Keep only last 2 seconds of history
    const twoSecondsAgo = Date.now() - 2000;
    analysisHistory.current = analysisHistory.current.filter(pose => pose.timestamp > twoSecondsAgo);

    // Analyze movement consistency
    if (analysisHistory.current.length > 10) {
      const recentAngles = analysisHistory.current.slice(-10).map(pose => 
        calculateJointAngles(pose.keypoints, exercises[currentExercise].joints)
      );
      
      const consistency = calculateConsistency(recentAngles);
      const smoothness = calculateSmoothness(recentAngles);
      
      return {
        consistency: consistency,
        smoothness: smoothness,
        tempo: calculateTempo(analysisHistory.current)
      };
    }

    return { consistency: 0, smoothness: 0, tempo: 0 };
  };

  const calculateConsistency = (anglesArray) => {
    if (anglesArray.length < 2) return 0;
    
    // Calculate variance in angles
    const variances = Object.keys(anglesArray[0]).map(joint => {
      const values = anglesArray.map(angles => angles[joint] || 0);
      const mean = values.reduce((a, b) => a + b, 0) / values.length;
      const variance = values.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / values.length;
      return variance;
    });
    
    const avgVariance = variances.reduce((a, b) => a + b, 0) / variances.length;
    return Math.max(0, 100 - Math.sqrt(avgVariance));
  };

  const calculateSmoothness = (anglesArray) => {
    if (anglesArray.length < 3) return 0;
    
    let totalJerk = 0;
    let count = 0;
    
    Object.keys(anglesArray[0]).forEach(joint => {
      for (let i = 1; i < anglesArray.length - 1; i++) {
        const prev = anglesArray[i - 1][joint] || 0;
        const curr = anglesArray[i][joint] || 0;
        const next = anglesArray[i + 1][joint] || 0;
        
        const jerk = Math.abs(next - 2 * curr + prev);
        totalJerk += jerk;
        count++;
      }
    });
    
    return Math.max(0, 100 - (totalJerk / count));
  };

  const calculateTempo = (poses) => {
    if (poses.length < 2) return 0;
    
    const timeSpan = poses[poses.length - 1].timestamp - poses[0].timestamp;
    const reps = estimateRepCount(poses);
    
    return Math.round((reps / timeSpan) * 60000); // Reps per minute
  };

  const estimateRepCount = (poses) => {
    // Simplified rep counting based on movement patterns
    let reps = 0;
    let inBottomPosition = false;
    
    poses.forEach(pose => {
      const angles = calculateJointAngles(pose.keypoints, exercises[currentExercise].joints);
      const mainJoint = Object.keys(angles)[0];
      const angle = angles[mainJoint];
      
      if (angle && angle < 70 && !inBottomPosition) {
        inBottomPosition = true;
      } else if (angle && angle > 120 && inBottomPosition) {
        reps++;
        inBottomPosition = false;
      }
    });
    
    return reps;
  };

  const generateRecommendations = (score, feedback, movement) => {
    const recs = [];
    
    if (score < 60) {
      recs.push({
        type: 'critical',
        title: 'Form Needs Major Improvement',
        description: 'Focus on basic movement patterns before increasing intensity'
      });
    } else if (score < 80) {
      recs.push({
        type: 'warning',
        title: 'Form Can Be Improved',
        description: 'Pay attention to the highlighted feedback areas'
      });
    } else {
      recs.push({
        type: 'success',
        title: 'Good Form',
        description: 'Maintain this form and focus on consistency'
      });
    }

    if (movement.consistency < 70) {
      recs.push({
        type: 'tip',
        title: 'Improve Consistency',
        description: 'Try to maintain the same movement pattern throughout'
      });
    }

    if (movement.smoothness < 60) {
      recs.push({
        type: 'tip',
        title: 'Smoother Movements',
        description: 'Focus on controlled, smooth transitions'
      });
    }

    return recs;
  };

  const updateExerciseHistory = (score) => {
    const newEntry = {
      exercise: currentExercise,
      score: score,
      timestamp: Date.now(),
      difficulty: difficulty
    };
    
    setExerciseHistory(prev => [...prev.slice(-19), newEntry]);
    
    // Update personal best
    const bestKey = `${currentExercise}_${difficulty}`;
    const currentBest = personalBest[bestKey] || 0;
    if (score > currentBest) {
      setPersonalBest(prev => ({
        ...prev,
        [bestKey]: score
      }));
    }
  };

  const drawAnalysis = (pose) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    
    const ctx = canvas.getContext('2d');
    canvas.width = 640;
    canvas.height = 480;

    // Draw video
    ctx.save();
    ctx.scale(-1, 1);
    ctx.translate(-canvas.width, 0);
    ctx.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);
    ctx.restore();

    // Draw pose skeleton with form analysis
    if (pose.keypoints) {
      // Draw skeleton
      ctx.strokeStyle = formScore > 80 ? '#00ff00' : formScore > 60 ? '#ffff00' : '#ff0000';
      ctx.lineWidth = 3;
      ctx.shadowColor = ctx.strokeStyle;
      ctx.shadowBlur = 10;

      const adjacentKeyPoints = posenet.getAdjacentKeyPoints(pose.keypoints, 0.5);
      adjacentKeyPoints.forEach(keypoints => {
        ctx.beginPath();
        ctx.moveTo(keypoints[0].position.x, keypoints[0].position.y);
        ctx.lineTo(keypoints[1].position.x, keypoints[1].position.y);
        ctx.stroke();
      });

      // Draw keypoints with color coding
      pose.keypoints.forEach(keypoint => {
        if (keypoint.score > 0.5) {
          const exercise = exercises[currentExercise];
          const isRelevant = exercise.joints.includes(keypoint.part);
          
          ctx.fillStyle = isRelevant ? '#00ffff' : '#ffffff';
          ctx.beginPath();
          ctx.arc(keypoint.position.x, keypoint.position.y, isRelevant ? 8 : 5, 0, 2 * Math.PI);
          ctx.fill();
        }
      });

      // Draw angle indicators
      Object.entries(jointAngles).forEach(([joint, angle]) => {
        const keypoint = pose.keypoints.find(kp => kp.part.includes(joint));
        if (keypoint && angle) {
          ctx.fillStyle = '#ffff00';
          ctx.font = 'bold 16px Arial';
          ctx.fillText(`${Math.round(angle)}°`, keypoint.position.x + 15, keypoint.position.y - 15);
        }
      });
    }
  };

  const startAnalysis = () => {
    console.log('Start Analysis button clicked');
    setIsAnalyzing(true);
    analysisHistory.current = [];
  };

  const stopAnalysis = () => {
    console.log('Stop Analysis button clicked');
    setIsAnalyzing(false);
  };

  const getScoreColor = (score) => {
    if (score >= 80) return 'text-green-400';
    if (score >= 60) return 'text-yellow-400';
    return 'text-red-400';
  };

  const getScoreIcon = (score) => {
    if (score >= 80) return CheckCircle;
    if (score >= 60) return AlertTriangle;
    return AlertTriangle;
  };

  const ScoreIcon = getScoreIcon(formScore);

  return (
    <div
      id="ai-form-analyzer"
      onMouseDown={onMouseDown}
      className={`absolute bg-black/90 backdrop-blur-xl border border-white/20 rounded-xl shadow-2xl transition-all duration-200 ${
        activeDragElement === 'ai-form-analyzer' ? 'ring-2 ring-green-500 bg-green-500/10' : 'ring-1 ring-white/10'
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
        className="flex items-center justify-between p-3 border-b border-white/10 cursor-move"
        onMouseDown={onMouseDown}
        data-drag-handle
      >
        <div className="flex items-center space-x-2">
          <Brain className="w-4 h-4 text-green-400" />
          <h3 className="text-white font-semibold">AI Form Analyzer</h3>
        </div>
        <button onClick={onClose} className="p-1 hover:bg-white/10 rounded-lg transition-colors">
          <X size={16} className="text-gray-400" />
        </button>
      </div>

      {/* Controls */}
      <div className="p-4 border-b border-white/10">
        <div className="grid grid-cols-4 gap-4">
          {/* Exercise Selection */}
          <div>
            <label className="text-xs text-gray-400 block mb-2">Exercise</label>
            <select
              value={currentExercise}
              onChange={(e) => setCurrentExercise(e.target.value)}
              className="w-full bg-black/50 border border-white/20 rounded px-2 py-1 text-sm text-white"
            >
              {Object.entries(exercises).map(([key, exercise]) => (
                <option key={key} value={key}>{exercise.name}</option>
              ))}
            </select>
          </div>

          {/* Difficulty */}
          <div>
            <label className="text-xs text-gray-400 block mb-2">Difficulty</label>
            <select
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
              className="w-full bg-black/50 border border-white/20 rounded px-2 py-1 text-sm text-white"
            >
              {Object.entries(difficulties).map(([key, diff]) => (
                <option key={key} value={key}>{diff.name}</option>
              ))}
            </select>
          </div>

          {/* Control Buttons */}
          <div className="col-span-2 flex items-end space-x-2">
            <div className="text-white text-xs mb-2">
              Debug: isAnalyzing = {isAnalyzing.toString()}
            </div>
            {!isAnalyzing ? (
              <button
                onClick={startAnalysis}
                className="flex-1 px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors font-semibold"
              >
                Start Analysis
              </button>
            ) : (
              <button
                onClick={stopAnalysis}
                className="flex-1 px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors font-semibold"
              >
                Stop Analysis
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 p-4">
        <div className="grid grid-cols-2 gap-4 h-full">
          {/* Video/Analysis */}
          <div className="bg-black/50 rounded-lg overflow-hidden">
            <video ref={videoRef} className="hidden" autoPlay playsInline muted />
            <canvas ref={canvasRef} className="w-full h-full" />
            
            {!isAnalyzing && (
              <div className="absolute inset-0 flex items-center justify-center bg-black/70">
                <div className="text-center">
                  <Target className="w-16 h-16 text-green-400 mx-auto mb-4" />
                  <h4 className="text-white text-xl font-bold mb-2">AI Form Analysis</h4>
                  <p className="text-gray-400 text-sm mb-4">Real-time exercise form evaluation</p>
                  <div className="text-left bg-black/50 rounded p-3 text-xs text-gray-300">
                    <p>🧠 Advanced AI-powered form analysis</p>
                    <p>📊 Real-time joint angle tracking</p>
                    <p>⚡ Instant feedback and corrections</p>
                    <p>🏆 Personal best tracking</p>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Analysis Panel */}
          <div className="space-y-3">
            {/* Form Score */}
            <div className="bg-black/50 rounded-lg p-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <ScoreIcon size={32} className={getScoreColor(formScore)} />
                  <div>
                    <div className={`text-3xl font-bold ${getScoreColor(formScore)}`}>
                      {formScore}%
                    </div>
                    <div className="text-xs text-gray-400">Form Score</div>
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-sm text-gray-400">Personal Best</div>
                  <div className="text-lg text-cyan-400 font-bold">
                    {personalBest[`${currentExercise}_${difficulty}`] || 0}%
                  </div>
                </div>
              </div>
            </div>

            {/* Joint Angles */}
            <div className="bg-black/50 rounded-lg p-3">
              <div className="flex items-center space-x-2 mb-2">
                <Activity size={16} className="text-blue-400" />
                <span className="text-sm text-gray-300">Joint Angles</span>
              </div>
              <div className="space-y-1">
                {Object.entries(jointAngles).map(([joint, angle]) => (
                  <div key={joint} className="flex justify-between text-xs">
                    <span className="text-gray-400 capitalize">{joint}:</span>
                    <span className="text-cyan-400 font-mono">{Math.round(angle) || '--'}°</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Real-time Tips */}
            {realTimeTips.length > 0 && (
              <div className="bg-black/50 rounded-lg p-3">
                <div className="flex items-center space-x-2 mb-2">
                  <Zap size={16} className="text-yellow-400" />
                  <span className="text-sm text-gray-300">Real-time Tips</span>
                </div>
                <div className="space-y-1">
                  {realTimeTips.slice(0, 3).map((tip, index) => (
                    <div key={index} className="text-xs text-yellow-400">
                      • {tip}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Movement Analysis */}
            <div className="bg-black/50 rounded-lg p-3">
              <div className="flex items-center space-x-2 mb-2">
                <TrendingUp size={16} className="text-purple-400" />
                <span className="text-sm text-gray-300">Movement Analysis</span>
              </div>
              <div className="space-y-1">
                <div className="flex justify-between text-xs">
                  <span className="text-gray-400">Consistency:</span>
                  <span className={`font-mono ${
                    movementAnalysis.consistency > 80 ? 'text-green-400' : 
                    movementAnalysis.consistency > 60 ? 'text-yellow-400' : 'text-red-400'
                  }`}>
                    {Math.round(movementAnalysis.consistency || 0)}%
                  </span>
                </div>
                <div className="flex justify-between text-xs">
                  <span className="text-gray-400">Smoothness:</span>
                  <span className={`font-mono ${
                    movementAnalysis.smoothness > 80 ? 'text-green-400' : 
                    movementAnalysis.smoothness > 60 ? 'text-yellow-400' : 'text-red-400'
                  }`}>
                    {Math.round(movementAnalysis.smoothness || 0)}%
                  </span>
                </div>
                <div className="flex justify-between text-xs">
                  <span className="text-gray-400">Tempo:</span>
                  <span className="text-cyan-400 font-mono">
                    {Math.round(movementAnalysis.tempo || 0)} RPM
                  </span>
                </div>
              </div>
            </div>

            {/* AI Insights */}
            {aiInsights.length > 0 && (
              <div className="bg-black/50 rounded-lg p-3">
                <div className="flex items-center space-x-2 mb-2">
                  <Brain size={16} className="text-blue-400" />
                  <span className="text-sm text-gray-300">AI Insights</span>
                </div>
                <div className="space-y-2">
                  {aiInsights.slice(0, 2).map((insight, index) => (
                    <div key={index} className="p-2 rounded bg-blue-500/10 border border-blue-500/30">
                      <div className="text-xs text-blue-400 font-semibold mb-1">{insight.title}</div>
                      <div className="text-gray-300 text-xs">{insight.description}</div>
                      {insight.confidence && (
                        <div className="text-xs text-gray-500 mt-1">
                          Confidence: {Math.round(insight.confidence * 100)}%
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Recommendations */}
            {recommendations.length > 0 && (
              <div className="bg-black/50 rounded-lg p-3">
                <div className="flex items-center space-x-2 mb-2">
                  <Award size={16} className="text-green-400" />
                  <span className="text-sm text-gray-300">Recommendations</span>
                </div>
                <div className="space-y-2">
                  {recommendations.slice(0, 2).map((rec, index) => (
                    <div key={index} className={`p-2 rounded text-xs ${
                      rec.type === 'success' ? 'bg-green-500/20 text-green-400' :
                      rec.type === 'warning' ? 'bg-yellow-500/20 text-yellow-400' :
                      rec.type === 'critical' ? 'bg-red-500/20 text-red-400' :
                      'bg-blue-500/20 text-blue-400'
                    }`}>
                      <div className="font-semibold mb-1">{rec.title}</div>
                      <div className="text-gray-400">{rec.description}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default AIFormAnalyzer;
