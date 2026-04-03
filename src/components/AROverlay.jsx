import React, { useState, useRef, useCallback, useEffect } from 'react';
import { Layers, Eye, Target, Zap, Palette, Box, Sparkles, Wind, Shield, Star, X } from 'lucide-react';

const AROverlay = ({ socket, onClose, position, onMouseDown, activeDragElement, setActiveDragElement, zIndex }) => {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [isARActive, setIsARActive] = useState(false);
  const [overlayType, setOverlayType] = useState('particles'); // particles, geometry, filters, effects
  const [intensity, setIntensity] = useState(50);
  const [particleCount, setParticleCount] = useState(100);
  const [effectColor, setEffectColor] = useState('#00ffff');
  const [geometryType, setGeometryType] = useState('cubes'); // cubes, spheres, lines
  const [filterType, setFilterType] = useState('cyberpunk'); // cyberpunk, vintage, thermal, xray
  const [trackingPoints, setTrackingPoints] = useState([]);
  const [faceLandmarks, setFaceLandmarks] = useState([]);
  const [handGestures, setHandGestures] = useState([]);
  const animationRef = useRef(null);
  const particlesRef = useRef([]);
  const netRef = useRef(null);

  const overlayTypes = {
    particles: { name: 'Particle Effects', icon: Sparkles, description: 'Dynamic particle systems' },
    geometry: { name: '3D Geometry', icon: Box, description: 'Interactive 3D shapes' },
    filters: { name: 'Visual Filters', icon: Palette, description: 'Real-time video filters' },
    effects: { name: 'Special Effects', icon: Zap, description: 'Advanced visual effects' }
  };

  const filterTypes = {
    cyberpunk: { name: 'Cyberpunk', colors: ['#ff00ff', '#00ffff', '#ff00aa'] },
    vintage: { name: 'Vintage', colors: ['#8b7355', '#d4af37', '#cd853f'] },
    thermal: { name: 'Thermal', colors: ['#ff0000', '#ff6600', '#ffff00'] },
    xray: { name: 'X-Ray', colors: ['#00ff00', '#ffffff', '#00ffff'] }
  };

  // Initialize camera and AR
  useEffect(() => {
    const initializeAR = async () => {
      try {
        // Initialize camera
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { 
            width: { ideal: 640, max: 1280 },
            height: { ideal: 480, max: 720 },
            facingMode: 'user'
          }
        });
        
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play();
        }

        // Initialize pose detection for tracking
        if (window.posenet) {
          const net = await window.posenet.load({
            architecture: 'MobileNetV1',
            outputStride: 16,
            inputResolution: { width: 640, height: 480 },
            multiplier: 0.75
          });
          netRef.current = net;
        }

        // Initialize particles
        initializeParticles();
      } catch (error) {
        console.error('Failed to initialize AR:', error);
      }
    };

    initializeAR();

    return () => {
      if (videoRef.current && videoRef.current.srcObject) {
        videoRef.current.srcObject.getTracks().forEach(track => track.stop());
      }
    };
  }, []);

  const initializeParticles = () => {
    const particles = [];
    for (let i = 0; i < particleCount; i++) {
      particles.push({
        x: Math.random() * 640,
        y: Math.random() * 480,
        vx: (Math.random() - 0.5) * 2,
        vy: (Math.random() - 0.5) * 2,
        size: Math.random() * 3 + 1,
        color: effectColor,
        alpha: Math.random() * 0.5 + 0.5,
        life: Math.random() * 100 + 50
      });
    }
    particlesRef.current = particles;
  };

  // AR rendering loop
  useEffect(() => {
    if (!isARActive) return;

    const renderLoop = () => {
      renderAR();
      animationRef.current = requestAnimationFrame(renderLoop);
    };

    renderLoop();

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [isARActive, overlayType, intensity, effectColor]);

  const renderAR = () => {
    const canvas = canvasRef.current;
    const video = videoRef.current;
    if (!canvas || !video) return;

    const ctx = canvas.getContext('2d');
    canvas.width = 640;
    canvas.height = 480;

    // Draw video feed
    ctx.save();
    ctx.scale(-1, 1);
    ctx.translate(-canvas.width, 0);
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    ctx.restore();

    // Apply AR overlay based on type
    switch (overlayType) {
      case 'particles':
        renderParticles(ctx);
        break;
      case 'geometry':
        renderGeometry(ctx);
        break;
      case 'filters':
        renderFilters(ctx);
        break;
      case 'effects':
        renderEffects(ctx);
        break;
    }

    // Render tracking points
    renderTrackingPoints(ctx);
  };

  const renderParticles = (ctx) => {
    const canvas = ctx.canvas; // Get canvas from context
    particlesRef.current.forEach((particle, index) => {
      // Update particle physics
      particle.x += particle.vx * (intensity / 50);
      particle.y += particle.vy * (intensity / 50);
      particle.vy += 0.1; // gravity
      particle.life--;
      particle.alpha = particle.life / 100;

      // Wrap around edges
      if (particle.x < 0) particle.x = canvas.width;
      if (particle.x > canvas.width) particle.x = 0;
      if (particle.y > canvas.height) {
        particle.y = 0;
        particle.vy = (Math.random() - 0.5) * 2;
      }

      // Respawn dead particles
      if (particle.life <= 0) {
        particle.x = Math.random() * canvas.width;
        particle.y = 0;
        particle.vx = (Math.random() - 0.5) * 2;
        particle.vy = Math.random() * 2;
        particle.life = Math.random() * 100 + 50;
        particle.alpha = 1;
      }

      // Draw particle
      ctx.save();
      ctx.globalAlpha = particle.alpha;
      ctx.fillStyle = particle.color;
      ctx.shadowColor = particle.color;
      ctx.shadowBlur = 10;
      ctx.beginPath();
      ctx.arc(particle.x, particle.y, particle.size, 0, 2 * Math.PI);
      ctx.fill();
      ctx.restore();
    });
  };

  const renderGeometry = (ctx) => {
    const time = Date.now() * 0.001;
    const centerX = canvas.width / 2;
    const centerY = canvas.height / 2;

    ctx.save();
    ctx.strokeStyle = effectColor;
    ctx.lineWidth = 2;
    ctx.shadowColor = effectColor;
    ctx.shadowBlur = 15;

    switch (geometryType) {
      case 'cubes':
        for (let i = 0; i < 5; i++) {
          const x = centerX + Math.cos(time + i) * 100;
          const y = centerY + Math.sin(time + i) * 100;
          const size = 30 + Math.sin(time * 2 + i) * 10;
          
          ctx.strokeRect(x - size/2, y - size/2, size, size);
        }
        break;
      case 'spheres':
        for (let i = 0; i < 5; i++) {
          const x = centerX + Math.cos(time + i * 0.5) * 120;
          const y = centerY + Math.sin(time + i * 0.5) * 120;
          const radius = 20 + Math.sin(time * 3 + i) * 8;
          
          ctx.beginPath();
          ctx.arc(x, y, radius, 0, Math.PI * 2);
          ctx.stroke();
        }
        break;
      case 'lines':
        for (let i = 0; i < 8; i++) {
          const angle = (Math.PI * 2 / 8) * i + time;
          const x1 = centerX + Math.cos(angle) * 50;
          const y1 = centerY + Math.sin(angle) * 50;
          const x2 = centerX + Math.cos(angle) * 150;
          const y2 = centerY + Math.sin(angle) * 150;
          
          ctx.beginPath();
          ctx.moveTo(x1, y1);
          ctx.lineTo(x2, y2);
          ctx.stroke();
        }
        break;
    }
    
    ctx.restore();
  };

  const renderFilters = (ctx) => {
    const filter = filterTypes[filterType];
    const canvas = ctx.canvas; // Get canvas from context
    
    // Apply color filter
    ctx.save();
    ctx.globalCompositeOperation = 'overlay';
    ctx.fillStyle = filter.colors[0] + '33'; // Add transparency
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    
    // Add scan lines for cyberpunk effect
    if (filterType === 'cyberpunk') {
      ctx.strokeStyle = filter.colors[1] + '44';
      ctx.lineWidth = 1;
      for (let y = 0; y < canvas.height; y += 4) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(canvas.width, y);
        ctx.stroke();
      }
    }
    
    // Add vignette
    const gradient = ctx.createRadialGradient(
      canvas.width / 2, canvas.height / 2, 0,
      canvas.width / 2, canvas.height / 2, canvas.width / 2
    );
    gradient.addColorStop(0, 'transparent');
    gradient.addColorStop(0.7, 'transparent');
    gradient.addColorStop(1, 'black');
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    
    ctx.restore();
  };

  const renderEffects = (ctx) => {
    const time = Date.now() * 0.001;
    const canvas = ctx.canvas; // Get canvas from context
    
    // Glitch effect
    if (Math.random() < 0.1) {
      const glitchHeight = Math.random() * 50 + 10;
      const glitchY = Math.random() * canvas.height;
      const imageData = ctx.getImageData(0, glitchY, canvas.width, glitchHeight);
      ctx.putImageData(imageData, Math.random() * 20 - 10, glitchY);
    }
    
    // Chromatic aberration
    ctx.save();
    ctx.globalCompositeOperation = 'screen';
    ctx.fillStyle = effectColor + '22';
    ctx.translate(Math.sin(time) * 2, 0);
    ctx.drawImage(canvas, 0, 0);
    ctx.translate(-Math.sin(time) * 4, 0);
    ctx.drawImage(canvas, 0, 0);
    ctx.restore();
    
    // Noise overlay
    const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
    const data = imageData.data;
    for (let i = 0; i < data.length; i += 4) {
      const noise = (Math.random() - 0.5) * intensity;
      data[i] = Math.max(0, Math.min(255, data[i] + noise));
      data[i + 1] = Math.max(0, Math.min(255, data[i + 1] + noise));
      data[i + 2] = Math.max(0, Math.min(255, data[i + 2] + noise));
    }
    ctx.putImageData(imageData, 0, 0);
  };

  const renderTrackingPoints = (ctx) => {
    // Render pose tracking points
    trackingPoints.forEach(point => {
      ctx.save();
      ctx.fillStyle = '#00ff00';
      ctx.shadowColor = '#00ff00';
      ctx.shadowBlur = 10;
      ctx.beginPath();
      ctx.arc(point.x, point.y, 5, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    });

    // Render face landmarks
    faceLandmarks.forEach(landmark => {
      ctx.save();
      ctx.fillStyle = '#ff00ff';
      ctx.shadowColor = '#ff00ff';
      ctx.shadowBlur = 8;
      ctx.beginPath();
      ctx.arc(landmark.x, landmark.y, 3, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    });

    // Render hand gestures
    handGestures.forEach(gesture => {
      ctx.save();
      ctx.strokeStyle = '#ffff00';
      ctx.lineWidth = 2;
      ctx.shadowColor = '#ffff00';
      ctx.shadowBlur = 15;
      ctx.font = '16px Arial';
      ctx.fillStyle = '#ffff00';
      ctx.fillText(gesture.type, gesture.x, gesture.y);
      ctx.restore();
    });
  };

  const startAR = () => {
    setIsARActive(true);
  };

  const stopAR = () => {
    setIsARActive(false);
  };

  return (
    <div
      id="ar-overlay"
      onMouseDown={onMouseDown}
      className={`absolute bg-black/90 backdrop-blur-xl border border-white/20 rounded-xl shadow-2xl transition-all duration-200 ${
        activeDragElement === 'ar-overlay' ? 'ring-2 ring-purple-500 bg-purple-500/10' : 'ring-1 ring-white/10'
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
          <Layers className="w-4 h-4 text-purple-400" />
          <h3 className="text-white font-semibold">AR Overlay</h3>
        </div>
        <button onClick={onClose} className="p-1 hover:bg-white/10 rounded-lg transition-colors">
          <X size={16} className="text-gray-400" />
        </button>
      </div>

      {/* Controls */}
      <div className="p-4 border-b border-white/10">
        <div className="grid grid-cols-4 gap-4">
          {/* Overlay Type */}
          <div>
            <label className="text-xs text-gray-400 block mb-2">Overlay Type</label>
            <select
              value={overlayType}
              onChange={(e) => setOverlayType(e.target.value)}
              className="w-full bg-black/50 border border-white/20 rounded px-2 py-1 text-sm text-white"
            >
              {Object.entries(overlayTypes).map(([key, type]) => (
                <option key={key} value={key}>{type.name}</option>
              ))}
            </select>
          </div>

          {/* Intensity */}
          <div>
            <label className="text-xs text-gray-400 block mb-2">Intensity: {intensity}%</label>
            <input
              type="range"
              min="0"
              max="100"
              value={intensity}
              onChange={(e) => setIntensity(Number(e.target.value))}
              className="w-full"
            />
          </div>

          {/* Effect Color */}
          <div>
            <label className="text-xs text-gray-400 block mb-2">Effect Color</label>
            <input
              type="color"
              value={effectColor}
              onChange={(e) => setEffectColor(e.target.value)}
              className="w-full h-8 bg-black/50 border border-white/20 rounded"
            />
          </div>

          {/* Control Buttons */}
          <div className="flex items-end space-x-2">
            {!isARActive ? (
              <button
                onClick={startAR}
                className="flex-1 px-3 py-1 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors text-sm"
              >
                Start AR
              </button>
            ) : (
              <button
                onClick={stopAR}
                className="flex-1 px-3 py-1 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors text-sm"
              >
                Stop AR
              </button>
            )}
          </div>
        </div>

        {/* Type-specific controls */}
        {overlayType === 'particles' && (
          <div className="mt-4 grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-gray-400 block mb-2">Particle Count: {particleCount}</label>
              <input
                type="range"
                min="10"
                max="500"
                value={particleCount}
                onChange={(e) => {
                  setParticleCount(Number(e.target.value));
                  initializeParticles();
                }}
                className="w-full"
              />
            </div>
          </div>
        )}

        {overlayType === 'geometry' && (
          <div className="mt-4">
            <label className="text-xs text-gray-400 block mb-2">Geometry Type</label>
            <select
              value={geometryType}
              onChange={(e) => setGeometryType(e.target.value)}
              className="w-full bg-black/50 border border-white/20 rounded px-2 py-1 text-sm text-white"
            >
              <option value="cubes">Cubes</option>
              <option value="spheres">Spheres</option>
              <option value="lines">Lines</option>
            </select>
          </div>
        )}

        {overlayType === 'filters' && (
          <div className="mt-4">
            <label className="text-xs text-gray-400 block mb-2">Filter Type</label>
            <select
              value={filterType}
              onChange={(e) => setFilterType(e.target.value)}
              className="w-full bg-black/50 border border-white/20 rounded px-2 py-1 text-sm text-white"
            >
              {Object.entries(filterTypes).map(([key, filter]) => (
                <option key={key} value={key}>{filter.name}</option>
              ))}
            </select>
          </div>
        )}
      </div>

      {/* AR Canvas */}
      <div className="flex-1 p-4">
        <div className="relative w-full h-full bg-black/50 rounded-lg overflow-hidden">
          <video ref={videoRef} className="hidden" autoPlay playsInline muted />
          <canvas ref={canvasRef} className="w-full h-full" />
          
          {!isARActive && (
            <div className="absolute inset-0 flex items-center justify-center bg-black/70 rounded-lg">
              <div className="text-center">
                <Eye className="w-16 h-16 text-purple-400 mx-auto mb-4" />
                <h4 className="text-white text-xl font-bold mb-2">AR Overlay System</h4>
                <p className="text-gray-400 text-sm mb-4">Real-time augmented reality effects</p>
                <div className="text-left bg-black/50 rounded p-3 text-xs text-gray-300">
                  <p>🎨 Multiple overlay types: Particles, 3D Geometry, Filters, Effects</p>
                  <p>🎯 Real-time pose tracking integration</p>
                  <p>✨ Customizable effects and colors</p>
                  <p>🔬 Advanced visual processing</p>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default AROverlay;
