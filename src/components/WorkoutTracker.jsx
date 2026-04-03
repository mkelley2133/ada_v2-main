import React, { useState, useEffect, useRef } from 'react';
import * as posenet from '@tensorflow-models/posenet';
import '@tensorflow/tfjs';

// Workout tracker using TensorFlow.js PoseNet for form-based counting
export const WorkoutTracker = ({ isActive, exerciseType, onRepComplete, socket }) => {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const netRef = useRef(null);
  const animationRef = useRef(null);
  const cameraRef = useRef(null);
  const lastStateRef = useRef('up');
  
  const [reps, setReps] = useState(0);
  const [state, setState] = useState('up');
  const [feedback, setFeedback] = useState('Position yourself in frame');
  const [poseQuality, setPoseQuality] = useState(0);
  const [currentAngle, setCurrentAngle] = useState(0);
  const [repProgress, setRepProgress] = useState(0);
  const [isPoseReady, setIsPoseReady] = useState(false);
  const [bodyDetected, setBodyDetected] = useState(false);
  const [isTracking, setIsTracking] = useState(false);

  const EXERCISE_CONFIGS = {
    pushups: {
      thresholds: { elbow: 100, shoulder: 70 }, // More sensitive thresholds
      feedback: {
        up: 'Lower your body',
        down: 'Push back up',
        good: 'Good form!'
      }
    },
    squats: {
      thresholds: { knee: 95, hip: 85 }, // More sensitive
      feedback: {
        up: 'Squat down',
        down: 'Stand up',
        good: 'Nice squat!'
      }
    },
    situps: {
      thresholds: { torso: 50, hip: 35 }, // More sensitive
      feedback: {
        up: 'Lie down',
        down: 'Sit up',
        good: 'Great sit-up!'
      }
    }
  };

  useEffect(() => {
    if (!isActive) {
      stopCamera();
      return;
    }
    startCamera();
    return () => stopCamera();
  }, [isActive]);

  const startCamera = async () => {
    try {
      // Stop any existing camera stream
      if (cameraRef.current) {
        cameraRef.current.getTracks().forEach(track => track.stop());
        cameraRef.current = null;
      }
      
      const stream = await navigator.mediaDevices.getUserMedia({ 
        video: { 
          width: 640, 
          height: 480,
          facingMode: 'user'
        } 
      });
      
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        cameraRef.current = stream;
        
        // Wait for video to be ready before playing
        videoRef.current.onloadedmetadata = () => {
          videoRef.current.play().then(() => {
            console.log('WorkoutTracker: Video playing successfully');
            initializePoseNet();
          }).catch(err => {
            console.error('WorkoutTracker: Video play failed:', err);
            setFeedback('Video playback failed');
          });
        };
      }
    } catch (err) {
      console.error('WorkoutTracker: Camera access failed:', err);
      setFeedback('Camera access denied');
    }
  };

  const stopCamera = () => {
    if (animationRef.current) {
      cancelAnimationFrame(animationRef.current);
      animationRef.current = null;
    }
    if (cameraRef.current) {
      cameraRef.current.getTracks().forEach(track => track.stop());
      cameraRef.current = null;
    }
    netRef.current = null;
    setIsPoseReady(false);
  };

  const initializePoseNet = async () => {
    try {
      console.log('WorkoutTracker: Loading PoseNet...');
      const net = await posenet.load({
        architecture: 'MobileNetV1',
        outputStride: 16,
        inputResolution: { width: 640, height: 480 },
        multiplier: 0.75
      });
      netRef.current = net;
      setIsPoseReady(true);
      console.log('WorkoutTracker: PoseNet loaded successfully');
      detectPose();
    } catch (err) {
      console.error('WorkoutTracker: Failed to load PoseNet:', err);
      setFeedback('Failed to load pose detection');
    }
  };

  // Fallback function for roundRect (not supported in all browsers)
  const drawRoundedRect = (ctx, x, y, width, height, radius) => {
    ctx.beginPath();
    ctx.moveTo(x + radius, y);
    ctx.lineTo(x + width - radius, y);
    ctx.quadraticCurveTo(x + width, y, x + width, y + radius);
    ctx.lineTo(x + width, y + height - radius);
    ctx.quadraticCurveTo(x + width, y + height, x + width - radius, y + height);
    ctx.lineTo(x + radius, y + height);
    ctx.quadraticCurveTo(x, y + height, x, y + height - radius);
    ctx.lineTo(x, y + radius);
    ctx.quadraticCurveTo(x, y, x + radius, y);
    ctx.closePath();
  };

  const detectPose = async () => {
    if (!netRef.current || !videoRef.current || !isActive) {
      console.log('WorkoutTracker: Skipping pose detection - net:', !!netRef.current, 'video:', !!videoRef.current, 'active:', isActive);
      return;
    }

    // Check if video is ready
    if (videoRef.current.readyState !== 4) {
      console.log('WorkoutTracker: Video not ready yet, readyState:', videoRef.current.readyState);
      if (isActive) {
        animationRef.current = requestAnimationFrame(detectPose);
      }
      return;
    }

    try {
      console.log('WorkoutTracker: Detecting pose...');
      const pose = await netRef.current.estimateSinglePose(videoRef.current, {
        flipHorizontal: false
      });

      console.log('WorkoutTracker: Pose detected, keypoints:', pose?.keypoints?.length || 0);

      if (pose && pose.keypoints) {
        // Check if body is detected (similar to hand tracking)
        const visiblePoints = pose.keypoints.filter(kp => kp.score > 0.3).length;
        const totalPoints = pose.keypoints.length;
        const quality = Math.round((visiblePoints / totalPoints) * 100);
        setPoseQuality(quality);
        
        // Auto-detect body in frame (like hand tracking)
        const wasBodyDetected = bodyDetected;
        const isBodyCurrentlyDetected = visiblePoints >= 10 && quality >= 30; // Need at least 10 points with 30% quality
        
        setBodyDetected(isBodyCurrentlyDetected);
        
        if (isBodyCurrentlyDetected && !wasBodyDetected) {
          setFeedback('Body detected! Starting tracking...');
          setIsTracking(true);
          console.log('WorkoutTracker: Body detected in frame!');
        } else if (!isBodyCurrentlyDetected && wasBodyDetected) {
          setFeedback('Body lost - Position yourself in frame');
          setIsTracking(false);
          console.log('WorkoutTracker: Body lost from frame');
        }
        
        // Only analyze exercise if body is detected and tracking
        if (isBodyCurrentlyDetected && isTracking) {
          drawPose(pose);
          
          console.log('WorkoutTracker: Pose quality:', quality, 'visible points:', visiblePoints);
          
          const exerciseState = analyzeExercise(pose.keypoints);
          if (exerciseState) {
            setState(exerciseState.state);
            setFeedback(exerciseState.feedback);
            if (exerciseState.angle) {
              setCurrentAngle(Math.round(exerciseState.angle));
            }
            if (exerciseState.repComplete) {
              setReps(prev => prev + 1);
              setRepProgress(0); // Reset progress after completing a rep
              if (onRepComplete) onRepComplete(exerciseState.state);
              console.log('WorkoutTracker: Rep completed! Total reps:', exerciseState.reps);
            }
          } else {
            console.log('WorkoutTracker: No exercise state detected');
          }
        } else if (isBodyCurrentlyDetected) {
          // Draw pose even if not tracking exercise yet
          drawPose(pose);
          setFeedback('Body detected - Get into pushup position');
        } else {
          // Clear canvas when no body detected
          if (canvasRef.current) {
            const canvas = canvasRef.current;
            const ctx = canvas.getContext('2d');
            ctx.clearRect(0, 0, canvas.width, canvas.height);
          }
          setFeedback('Position yourself in frame');
        }
      } else {
        console.log('WorkoutTracker: No pose data received');
        setBodyDetected(false);
        setIsTracking(false);
      }
    } catch (err) {
      console.error('WorkoutTracker: Pose detection error:', err);
      setFeedback('Pose detection error');
      setBodyDetected(false);
      setIsTracking(false);
    }

    // Run at higher frequency for smoother tracking like hand tracking
    if (isActive) {
      animationRef.current = requestAnimationFrame(detectPose);
    }
  };

  const drawPose = (pose) => {
    if (!canvasRef.current || !videoRef.current) return;

    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    canvas.width = videoRef.current.videoWidth;
    canvas.height = videoRef.current.videoHeight;

    // Clear and draw video
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);

    // Draw keypoints with enhanced visibility and styling
    pose.keypoints.forEach(keypoint => {
      if (keypoint.score > 0.3) { // Lower threshold for more points
        // Use original coordinates (no transformation needed)
        const x = keypoint.position.x;
        const y = keypoint.position.y;
        const confidence = keypoint.score;
        
        // Enhanced sizing based on confidence and importance
        let radius, color, glowColor;
        
        // Check if this is a pushup-critical point
        const isPushupPoint = keypoint.part.includes('Shoulder') || 
                             keypoint.part.includes('Elbow') || 
                             keypoint.part.includes('Wrist');
        
        if (confidence > 0.7) {
          radius = isPushupPoint ? 14 : 10;
          color = isPushupPoint ? '#00FF00' : '#00FFFF';
          glowColor = color;
        } else if (confidence > 0.5) {
          radius = isPushupPoint ? 12 : 8;
          color = isPushupPoint ? '#FFA500' : '#FFFF00';
          glowColor = color;
        } else {
          radius = isPushupPoint ? 10 : 6;
          color = isPushupPoint ? '#FF6B6B' : '#FF9999';
          glowColor = color;
        }
        
        // Draw enhanced glow effect for pushup points
        if (isPushupPoint && confidence > 0.5) {
          // Outer glow
          ctx.shadowColor = glowColor;
          ctx.shadowBlur = 25;
          ctx.beginPath();
          ctx.arc(x, y, radius + 8, 0, 2 * Math.PI);
          ctx.fillStyle = glowColor + '20'; // Very transparent
          ctx.fill();
          
          // Middle glow
          ctx.shadowBlur = 15;
          ctx.beginPath();
          ctx.arc(x, y, radius + 4, 0, 2 * Math.PI);
          ctx.fillStyle = glowColor + '40'; // More transparent
          ctx.fill();
          ctx.shadowBlur = 0;
        }
        
        // Draw main keypoint circle with gradient
        const gradient = ctx.createRadialGradient(x, y, 0, x, y, radius);
        gradient.addColorStop(0, '#FFFFFF');
        gradient.addColorStop(0.3, color);
        gradient.addColorStop(1, color + 'CC');
        
        ctx.beginPath();
        ctx.arc(x, y, radius, 0, 2 * Math.PI);
        ctx.fillStyle = gradient;
        ctx.fill();
        
        // Draw border with enhanced styling
        ctx.strokeStyle = '#FFFFFF';
        ctx.lineWidth = isPushupPoint ? 3 : 2;
        ctx.stroke();
        
        // Draw enhanced keypoint labels for important joints
        if (keypoint.part.includes('Shoulder') || keypoint.part.includes('Elbow') || 
            keypoint.part.includes('Wrist') || keypoint.part.includes('Hip') || 
            keypoint.part.includes('Knee') || keypoint.part.includes('Ankle')) {
          
          // Create enhanced label background
          const labelText = keypoint.part.replace('left', 'L-').replace('right', 'R-');
          ctx.font = isPushupPoint ? 'bold 12px Arial' : 'bold 10px Arial';
          const textWidth = ctx.measureText(labelText).width;
          const padding = isPushupPoint ? 8 : 6;
          const boxHeight = isPushupPoint ? 18 : 14;
          
          // Draw label background with rounded corners
          ctx.fillStyle = 'rgba(0, 0, 0, 0.8)';
          ctx.strokeStyle = isPushupPoint ? color : '#666666';
          ctx.lineWidth = 2;
          
          // Rounded rectangle for label
          const labelX = x + radius + padding;
          const labelY = y - radius - boxHeight;
          
          ctx.beginPath();
          drawRoundedRect(ctx, labelX - 2, labelY - 2, textWidth + 4, boxHeight, 4);
          ctx.fill();
          ctx.stroke();
          
          // Draw label text with enhanced styling
          ctx.fillStyle = isPushupPoint ? '#FFFFFF' : '#CCCCCC';
          ctx.font = isPushupPoint ? 'bold 12px Arial' : 'bold 10px Arial';
          ctx.fillText(labelText, labelX, labelY + boxHeight - 4);
        }
        
        // Draw confidence score with enhanced styling
        const confidenceText = `${Math.round(confidence * 100)}%`;
        ctx.font = 'bold 9px Arial';
        const confWidth = ctx.measureText(confidenceText).width;
        const confBoxHeight = 12;
        
        // Confidence box with gradient
        const confGradient = ctx.createLinearGradient(x - confWidth/2 - 2, y + radius + 8, 
                                                      x + confWidth/2 + 2, y + radius + 8 + confBoxHeight);
        confGradient.addColorStop(0, confidence > 0.7 ? '#00FF0040' : confidence > 0.5 ? '#FFA50040' : '#FF6B6B40');
        confGradient.addColorStop(1, confidence > 0.7 ? '#00FF0080' : confidence > 0.5 ? '#FFA50080' : '#FF6B6B80');
        
        ctx.fillStyle = confGradient;
        ctx.fillRect(x - confWidth/2 - 2, y + radius + 8, confWidth + 4, confBoxHeight);
        
        // Confidence text
        ctx.fillStyle = confidence > 0.7 ? '#00FF00' : confidence > 0.5 ? '#FFA500' : '#FF6B6B';
        ctx.fillText(confidenceText, x - confWidth/2, y + radius + 8 + confBoxHeight - 2);
      }
    });

    // Draw skeleton with enhanced confidence-based styling
    const adjacentKeyPoints = posenet.getAdjacentKeyPoints(pose.keypoints, 0.3);
    adjacentKeyPoints.forEach(keypoints => {
      const [kp1, kp2] = keypoints;
      const avgScore = (kp1.score + kp2.score) / 2;
      
      // Use original coordinates (no transformation needed)
      const x1 = kp1.position.x;
      const y1 = kp1.position.y;
      const x2 = kp2.position.x;
      const y2 = kp2.position.y;
      
      // Check if this is a pushup-critical connection
      const isPushupConnection = 
        (kp1.part.includes('Shoulder') && kp2.part.includes('Elbow')) ||
        (kp1.part.includes('Elbow') && kp2.part.includes('Wrist')) ||
        (kp1.part.includes('Shoulder') && kp2.part.includes('Shoulder'));
      
      let color, lineWidth, glowColor;
      
      if (avgScore > 0.7) {
        color = isPushupConnection ? '#00FF00' : '#00FFFF';
        lineWidth = isPushupConnection ? 6 : 4;
        glowColor = color;
      } else if (avgScore > 0.5) {
        color = isPushupConnection ? '#FFA500' : '#FFFF00';
        lineWidth = isPushupConnection ? 5 : 3;
        glowColor = color;
      } else {
        color = isPushupConnection ? '#FF6B6B' : '#FF9999';
        lineWidth = isPushupConnection ? 4 : 2;
        glowColor = color;
      }
      
      // Draw glow effect for pushup connections
      if (isPushupConnection && avgScore > 0.5) {
        ctx.shadowColor = glowColor;
        ctx.shadowBlur = 20;
        ctx.strokeStyle = glowColor + '40';
        ctx.lineWidth = lineWidth + 4;
        drawSegment(ctx, {x: x1, y: y1}, {x: x2, y: y2}, glowColor + '40', lineWidth + 4);
        ctx.shadowBlur = 0;
      }
      
      // Draw main skeleton segment with gradient
      const gradient = ctx.createLinearGradient(x1, y1, x2, y2);
      gradient.addColorStop(0, color + 'CC');
      gradient.addColorStop(0.5, color);
      gradient.addColorStop(1, color + 'CC');
      
      ctx.strokeStyle = gradient;
      ctx.lineWidth = lineWidth;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
      
      drawSegment(ctx, {x: x1, y: y1}, {x: x2, y: y2}, gradient, lineWidth);
    });

    // Draw enhanced legend for pose detection
    ctx.fillStyle = 'rgba(0, 0, 0, 0.85)';
    ctx.fillRect(10, 10, 200, 120);
    ctx.strokeStyle = '#FFFFFF';
    ctx.lineWidth = 2;
    ctx.strokeRect(10, 10, 200, 120);
    
    ctx.fillStyle = '#FFFFFF';
    ctx.font = 'bold 14px Arial';
    ctx.fillText('Pushup Tracking', 20, 35);
    
    // Enhanced legend items
    const legendItems = [
      { color: '#00FF00', text: 'Pushup Points (High)', desc: 'Shoulders, Elbows, Wrists' },
      { color: '#FFA500', text: 'Pushup Points (Med)', desc: 'Shoulders, Elbows, Wrists' },
      { color: '#FF6B6B', text: 'Pushup Points (Low)', desc: 'Shoulders, Elbows, Wrists' },
      { color: '#00FFFF', text: 'Other Points (High)', desc: 'Body tracking points' }
    ];
    
    legendItems.forEach((item, index) => {
      const y = 55 + index * 15;
      
      // Draw color sample with glow effect
      if (item.text.includes('Pushup')) {
        ctx.shadowColor = item.color;
        ctx.shadowBlur = 10;
      }
      ctx.fillStyle = item.color;
      ctx.fillRect(20, y - 8, 12, 12);
      ctx.shadowBlur = 0;
      
      // Draw text
      ctx.fillStyle = '#FFFFFF';
      ctx.font = 'bold 10px Arial';
      ctx.fillText(item.text, 38, y);
      
      // Draw description
      ctx.fillStyle = '#CCCCCC';
      ctx.font = '8px Arial';
      ctx.fillText(item.desc, 38, y + 10);
    });

    // Draw enhanced exercise-specific angle indicator for pushups
    if (exerciseType === 'pushups') {
      const leftShoulder = pose.keypoints.find(kp => kp.part === 'leftShoulder');
      const leftElbow = pose.keypoints.find(kp => kp.part === 'leftElbow');
      const leftWrist = pose.keypoints.find(kp => kp.part === 'leftWrist');
      
      if (leftShoulder && leftElbow && leftWrist && 
          leftShoulder.score > 0.5 && leftElbow.score > 0.5 && leftWrist.score > 0.5) {
        const angle = calculateAngle(leftShoulder.position, leftElbow.position, leftWrist.position);
        
        // Use original coordinates (no transformation needed)
        const elbowX = leftElbow.position.x;
        const elbowY = leftElbow.position.y;
        const shoulderX = leftShoulder.position.x;
        const shoulderY = leftShoulder.position.y;
        const wristX = leftWrist.position.x;
        const wristY = leftWrist.position.y;
        
        // Draw enhanced angle arc with glow
        ctx.save();
        
        // Glow effect for angle arc
        ctx.shadowColor = state === 'down' ? '#FF6B6B' : '#00FF00';
        ctx.shadowBlur = 20;
        
        // Draw multiple arc layers for depth
        for (let i = 3; i >= 0; i--) {
          ctx.strokeStyle = state === 'down' ? `rgba(255, 107, 107, ${0.2 + i * 0.2})` : `rgba(0, 255, 0, ${0.2 + i * 0.2})`;
          ctx.lineWidth = 8 + i * 2;
          ctx.beginPath();
          ctx.arc(elbowX, elbowY, 30 + i * 3, 
                  Math.atan2(shoulderY - elbowY, shoulderX - elbowX),
                  Math.atan2(wristY - elbowY, wristX - elbowX));
          ctx.stroke();
        }
        
        ctx.shadowBlur = 0;
        
        // Draw angle text with enhanced styling
        const angleText = `${Math.round(angle)}°`;
        const angleX = elbowX + 50;
        const angleY = elbowY - 15;
        
        // Background for angle text
        ctx.fillStyle = 'rgba(0, 0, 0, 0.8)';
        ctx.strokeStyle = state === 'down' ? '#FF6B6B' : '#00FF00';
        ctx.lineWidth = 2;
        ctx.beginPath();
        drawRoundedRect(ctx, angleX - 5, angleY - 20, 60, 25, 5);
        ctx.fill();
        ctx.stroke();
        
        // Angle text
        ctx.fillStyle = state === 'down' ? '#FF6B6B' : '#00FF00';
        ctx.font = 'bold 18px Arial';
        ctx.fillText(angleText, angleX, angleY);
        
        // Add "ELBOW ANGLE" label
        ctx.fillStyle = '#FFFFFF';
        ctx.font = 'bold 10px Arial';
        ctx.fillText('ELBOW', angleX, angleY - 8);
        
        ctx.restore();
        
        // Draw tracking lines to show the angle calculation
        ctx.save();
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.3)';
        ctx.lineWidth = 1;
        ctx.setLineDash([5, 5]);
        
        // Line from shoulder to elbow
        ctx.beginPath();
        ctx.moveTo(shoulderX, shoulderY);
        ctx.lineTo(elbowX, elbowY);
        ctx.stroke();
        
        // Line from elbow to wrist
        ctx.beginPath();
        ctx.moveTo(elbowX, elbowY);
        ctx.lineTo(wristX, wristY);
        ctx.stroke();
        
        ctx.setLineDash([]);
        ctx.restore();
      }
    } else if (exerciseType === 'squats') {
      const leftHip = pose.keypoints.find(kp => kp.part === 'leftHip');
      const leftKnee = pose.keypoints.find(kp => kp.part === 'leftKnee');
      const leftAnkle = pose.keypoints.find(kp => kp.part === 'leftAnkle');
      
      if (leftHip && leftKnee && leftAnkle && 
          leftHip.score > 0.5 && leftKnee.score > 0.5 && leftAnkle.score > 0.5) {
        const angle = calculateAngle(leftHip.position, leftKnee.position, leftAnkle.position);
        
        // Enhanced angle arc for squats
        ctx.save();
        ctx.shadowColor = state === 'down' ? '#FF6B6B' : '#00FF00';
        ctx.shadowBlur = 20;
        
        for (let i = 3; i >= 0; i--) {
          ctx.strokeStyle = state === 'down' ? `rgba(255, 107, 107, ${0.2 + i * 0.2})` : `rgba(0, 255, 0, ${0.2 + i * 0.2})`;
          ctx.lineWidth = 8 + i * 2;
          ctx.beginPath();
          ctx.arc(leftKnee.position.x, leftKnee.position.y, 30 + i * 3, 
                  Math.atan2(leftHip.position.y - leftKnee.position.y, leftHip.position.x - leftKnee.position.x),
                  Math.atan2(leftAnkle.position.y - leftKnee.position.y, leftAnkle.position.x - leftKnee.position.x));
          ctx.stroke();
        }
        
        ctx.shadowBlur = 0;
        
        // Angle text for squats
        const angleText = `${Math.round(angle)}°`;
        const angleX = leftKnee.position.x + 50;
        const angleY = leftKnee.position.y - 15;
        
        ctx.fillStyle = 'rgba(0, 0, 0, 0.8)';
        ctx.strokeStyle = state === 'down' ? '#FF6B6B' : '#00FF00';
        ctx.lineWidth = 2;
        ctx.beginPath();
        drawRoundedRect(ctx, angleX - 5, angleY - 20, 60, 25, 5);
        ctx.fill();
        ctx.stroke();
        
        ctx.fillStyle = state === 'down' ? '#FF6B6B' : '#00FF00';
        ctx.font = 'bold 18px Arial';
        ctx.fillText(angleText, angleX, angleY);
        
        ctx.fillStyle = '#FFFFFF';
        ctx.font = 'bold 10px Arial';
        ctx.fillText('KNEE', angleX, angleY - 8);
        
        ctx.restore();
      }
    }
  };

  const drawSegment = (ctx, pointA, pointB, color, lineWidth = 2) => {
    ctx.beginPath();
    ctx.moveTo(pointA.x, pointA.y);
    ctx.lineTo(pointB.x, pointB.y);
    ctx.lineWidth = lineWidth;
    ctx.strokeStyle = color;
    ctx.stroke();
  };

  const analyzeExercise = (keypoints) => {
    const config = EXERCISE_CONFIGS[exerciseType];
    if (!config) return null;

    // Get key points by name with lower confidence threshold
    const getPoint = (partName) => {
      const point = keypoints.find(kp => kp.part === partName);
      return point && point.score > 0.3 ? point.position : null;
    };

    let angle, isDown, newState, repComplete = false;

    switch (exerciseType) {
      case 'pushups':
        const leftShoulder = getPoint('leftShoulder');
        const leftElbow = getPoint('leftElbow');
        const leftWrist = getPoint('leftWrist');
        console.log('WorkoutTracker: Pushup points - Shoulder:', !!leftShoulder, 'Elbow:', !!leftElbow, 'Wrist:', !!leftWrist);
        
        if (leftShoulder && leftElbow && leftWrist) {
          angle = calculateAngle(leftShoulder, leftElbow, leftWrist);
          const threshold = config.thresholds.elbow;
          const hysteresis = 5;
          
          console.log('WorkoutTracker: Pushup angle:', Math.round(angle), 'threshold:', threshold, 'lastState:', lastStateRef.current);
          
          // Calculate progress (0-100) based on how close to threshold
          const maxAngle = 160; // Starting position (straight arm)
          const minAngle = 60;  // Fully down position
          const progressRange = maxAngle - minAngle;
          const currentProgress = Math.max(0, Math.min(100, 
            ((maxAngle - angle) / progressRange) * 100
          ));
          setRepProgress(currentProgress);
          
          if (lastStateRef.current === 'up') {
            isDown = angle < threshold - hysteresis;
          } else {
            isDown = angle < threshold + hysteresis;
          }
          newState = isDown ? 'down' : 'up';
          repComplete = lastStateRef.current === 'down' && newState === 'up';
          
          console.log('WorkoutTracker: Pushup analysis - isDown:', isDown, 'newState:', newState, 'repComplete:', repComplete);
        } else {
          console.log('WorkoutTracker: Missing required pushup points');
        }
        break;

      case 'squats':
        const leftHip = getPoint('leftHip');
        const leftKnee = getPoint('leftKnee');
        const leftAnkle = getPoint('leftAnkle');
        if (leftHip && leftKnee && leftAnkle) {
          angle = calculateAngle(leftHip, leftKnee, leftAnkle);
          const threshold = config.thresholds.knee;
          const hysteresis = 5;
          
          // Calculate progress (0-100) based on how close to threshold
          const maxAngle = 170; // Starting position (straight legs)
          const minAngle = 70;  // Fully down position
          const progressRange = maxAngle - minAngle;
          const currentProgress = Math.max(0, Math.min(100, 
            ((maxAngle - angle) / progressRange) * 100
          ));
          setRepProgress(currentProgress);
          
          if (lastStateRef.current === 'up') {
            isDown = angle < threshold - hysteresis;
          } else {
            isDown = angle < threshold + hysteresis;
          }
          newState = isDown ? 'down' : 'up';
          repComplete = lastStateRef.current === 'down' && newState === 'up';
        }
        break;

      case 'situps':
        const rightShoulder = getPoint('rightShoulder');
        const rightHip = getPoint('rightHip');
        const vertical = { x: rightHip?.x || 0, y: (rightHip?.y || 0) - 100 };
        if (rightShoulder && rightHip) {
          angle = calculateAngle(rightShoulder, rightHip, vertical);
          const threshold = config.thresholds.torso;
          const hysteresis = 5;
          if (lastStateRef.current === 'up') {
            isDown = angle > threshold + hysteresis;
          } else {
            isDown = angle > threshold - hysteresis;
          }
          newState = isDown ? 'down' : 'up';
          repComplete = lastStateRef.current === 'down' && newState === 'up';
        }
        break;

      default:
        return null;
    }

    if (!newState) return null;

    // Update last state if changed
    if (newState !== lastStateRef.current) {
      lastStateRef.current = newState;
    }

    let feedbackMsg = config.feedback[newState];
    if (angle && Math.abs(angle - config.thresholds[exerciseType === 'pushups' ? 'elbow' : exerciseType === 'squats' ? 'knee' : 'torso']) < 10) {
      feedbackMsg = config.feedback.good;
    }

    return { state: newState, feedback: feedbackMsg, repComplete, angle };
  };

  const calculateAngle = (a, b, c) => {
    const radians = Math.atan2(c.y - b.y, c.x - b.x) - Math.atan2(a.y - b.y, a.x - b.x);
    let angle = Math.abs(radians * 180.0 / Math.PI);
    if (angle > 180.0) angle = 360 - angle;
    return angle;
  };

  const reset = () => {
    setReps(0);
    setState('up');
    lastStateRef.current = 'up';
    setFeedback('');
    setRepProgress(0);
  };

  return (
    <div className="workout-tracker bg-black/80 backdrop-blur-md rounded-xl p-4 border border-white/20">
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-white font-semibold capitalize">{exerciseType} Tracker</h3>
        <div className="flex items-center space-x-4">
          <span className="text-2xl font-bold text-green-400">{reps}</span>
          <button onClick={reset} className="px-3 py-1 bg-red-600 hover:bg-red-700 text-white rounded-lg text-sm">Reset</button>
        </div>
      </div>

      {/* Body Detection Status - Similar to Hand Tracking */}
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center space-x-2">
          <div className={`w-2 h-2 rounded-full ${bodyDetected ? 'bg-green-400' : 'bg-red-400'} ${isTracking ? 'animate-pulse' : ''}`}></div>
          <span className={`text-xs font-medium ${bodyDetected ? 'text-green-400' : 'text-red-400'}`}>
            {bodyDetected ? (isTracking ? 'BODY TRACKING ACTIVE' : 'BODY DETECTED') : 'NO BODY DETECTED'}
          </span>
        </div>
        <div className="text-xs text-gray-400">
          Quality: {poseQuality}%
        </div>
      </div>

      {/* Dynamic Progress Bar for Pushups and Squats */}
      {(exerciseType === 'pushups' || exerciseType === 'squats') && (
        <div className="mb-4">
          <div className="flex justify-between items-center mb-1">
            <span className="text-xs text-gray-400">
              {exerciseType === 'pushups' ? 'Pushup Depth' : 'Squat Depth'}
            </span>
            <span className="text-xs text-cyan-400">{Math.round(repProgress)}%</span>
          </div>
          <div className="w-full bg-gray-700 rounded-full h-3 overflow-hidden">
            <div 
              className={`h-full transition-all duration-300 ease-out rounded-full ${
                exerciseType === 'pushups' 
                  ? 'bg-gradient-to-r from-blue-500 to-cyan-400' 
                  : 'bg-gradient-to-r from-purple-500 to-pink-400'
              }`}
              style={{ width: `${repProgress}%` }}
            >
              <div className="h-full bg-white/20 animate-pulse"></div>
            </div>
          </div>
          <div className="flex justify-between mt-1">
            <span className="text-xs text-gray-500">Up</span>
            <span className="text-xs text-gray-500">Down</span>
          </div>
        </div>
      )}

      <div className="relative">
        <video ref={videoRef} className="hidden" autoPlay playsInline muted />
        <canvas ref={canvasRef} className="w-full rounded-lg" />
        {!isPoseReady && (
          <div className="absolute inset-0 flex items-center justify-center bg-black/50 rounded-lg">
            <div className="text-white">Loading pose detection...</div>
          </div>
        )}
      </div>

      {feedback && (
        <div className={`mt-2 text-center text-sm font-medium ${
          feedback.includes('Good') || feedback.includes('Nice') || feedback.includes('Great') ? 'text-green-400' : 'text-yellow-300'
        }`}>
          {feedback}
        </div>
      )}

      <div className="mt-2 flex justify-center items-center space-x-4 text-xs text-gray-400">
        <div className="flex items-center space-x-2">
          <div className={`px-2 py-1 rounded transition-colors duration-200 ${state === 'up' ? 'bg-green-600 text-white' : 'bg-gray-700'}`}>Up</div>
          <div className={`px-2 py-1 rounded transition-colors duration-200 ${state === 'down' ? 'bg-red-600 text-white' : 'bg-gray-700'}`}>Down</div>
        </div>
        {currentAngle && (
          <div className="text-cyan-400 font-mono">
            {currentAngle}°
          </div>
        )}
        <div className="flex items-center space-x-1">
          <span className="text-gray-500">Quality:</span>
          <div className={`px-2 py-1 rounded font-mono ${
            poseQuality > 70 ? 'bg-green-600 text-white' : 
            poseQuality > 40 ? 'bg-yellow-600 text-white' : 
            'bg-red-600 text-white'
          }`}>
            {poseQuality}%
          </div>
        </div>
      </div>
    </div>
  );
};

export default WorkoutTracker;
