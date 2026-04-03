import React, { useState, useRef, useCallback, useEffect } from 'react';
import { Activity, Cpu, MemoryStick, Wifi, Zap, AlertTriangle, CheckCircle, TrendingUp, Gauge, Eye, Brain, Target, X } from 'lucide-react';

const PerformanceMonitor = ({ socket, onClose, position, onMouseDown, activeDragElement, setActiveDragElement, zIndex }) => {
  const [fps, setFps] = useState(0);
  const [cpuUsage, setCpuUsage] = useState(0);
  const [memoryUsage, setMemoryUsage] = useState(0);
  const [networkLatency, setNetworkLatency] = useState(0);
  const [poseDetectionTime, setPoseDetectionTime] = useState(0);
  const [renderTime, setRenderTime] = useState(0);
  const [activeFeatures, setActiveFeatures] = useState([]);
  const [performanceScore, setPerformanceScore] = useState(100);
  const [alerts, setAlerts] = useState([]);
  const frameCount = useRef(0);
  const lastTime = useRef(performance.now());
  const animationRef = useRef(null);

  // Performance monitoring loop
  useEffect(() => {
    const monitorPerformance = () => {
      const currentTime = performance.now();
      const deltaTime = currentTime - lastTime.current;
      
      // Calculate FPS
      frameCount.current++;
      if (deltaTime >= 1000) {
        const currentFpsCalculated = Math.round((frameCount.current * 1000) / deltaTime);
        setFps(currentFpsCalculated);
        frameCount.current = 0;
        lastTime.current = currentTime;
      }

      // Simulate CPU usage (in real app, would use actual CPU monitoring)
      setCpuUsage(Math.round(20 + Math.random() * 30 + (activeFeatures.length * 5)));
      
      // Simulate memory usage
      if (performance.memory) {
        const used = Math.round((performance.memory.usedJSHeapSize / 1048576));
        const total = Math.round((performance.memory.totalJSHeapSize / 1048576));
        setMemoryUsage(Math.round((used / total) * 100));
      }

      // Simulate network latency
      setNetworkLatency(Math.round(10 + Math.random() * 20));

      // Calculate overall performance score
      const score = Math.round(
        (currentFpsCalculated / 60) * 40 + // FPS weight
        ((100 - cpuUsage) / 100) * 30 + // CPU weight
        ((100 - memoryUsage) / 100) * 20 + // Memory weight
        ((100 - networkLatency) / 100) * 10 // Network weight
      );
      setPerformanceScore(Math.max(0, Math.min(100, score)));

      // Generate alerts for performance issues
      const newAlerts = [];
      if (currentFpsCalculated < 30) newAlerts.push({ type: 'warning', message: 'Low FPS detected', icon: AlertTriangle });
      if (cpuUsage > 80) newAlerts.push({ type: 'error', message: 'High CPU usage', icon: AlertTriangle });
      if (memoryUsage > 85) newAlerts.push({ type: 'error', message: 'High memory usage', icon: AlertTriangle });
      if (networkLatency > 50) newAlerts.push({ type: 'warning', message: 'High network latency', icon: AlertTriangle });
      
      setAlerts(newAlerts.slice(0, 3)); // Keep only latest 3 alerts

      animationRef.current = requestAnimationFrame(monitorPerformance);
    };

    animationRef.current = requestAnimationFrame(monitorPerformance);

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [activeFeatures]);

  // Simulate active features detection
  useEffect(() => {
    const features = [];
    if (document.querySelector('#fitness-gaming')) features.push('Fitness Gaming');
    if (document.querySelector('#sketch-converter')) features.push('Sketch Converter');
    if (document.querySelector('#workout-tracker')) features.push('Workout Tracker');
    if (document.querySelector('#hand-tracking-indicator')) features.push('Hand Tracking');
    setActiveFeatures(features);
  }, []);

  const getPerformanceColor = (score) => {
    if (score >= 80) return 'text-green-400';
    if (score >= 60) return 'text-yellow-400';
    return 'text-red-400';
  };

  const getPerformanceIcon = (score) => {
    if (score >= 80) return CheckCircle;
    if (score >= 60) return AlertTriangle;
    return AlertTriangle;
  };

  const PerformanceIcon = getPerformanceIcon(performanceScore);

  return (
    <div
      id="performance-monitor"
      onMouseDown={onMouseDown}
      className={`absolute bg-black/90 backdrop-blur-xl border border-white/20 rounded-xl shadow-2xl transition-all duration-200 ${
        activeDragElement === 'performance-monitor' ? 'ring-2 ring-cyan-500 bg-cyan-500/10' : 'ring-1 ring-white/10'
      }`}
      style={{
        left: position.x,
        top: position.y,
        transform: 'translate(-50%, -50%)',
        width: '700px',
        height: '500px',
        zIndex: zIndex
      }}
    >
      {/* Header */}
      <div 
        className="flex items-center justify-between p-3 border-b border-white/10 cursor-move"
        onMouseDown={onMouseDown}
      >
        <div className="flex items-center space-x-2">
          <Gauge className="w-4 h-4 text-cyan-400" />
          <h3 className="text-white font-semibold">Performance Monitor</h3>
        </div>
        <button onClick={onClose} className="p-1 hover:bg-white/10 rounded-lg transition-colors">
          <X size={16} className="text-gray-400" />
        </button>
      </div>

      {/* Main Content */}
      <div className="p-4 space-y-4">
        {/* Performance Score */}
        <div className="bg-black/50 rounded-lg p-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <PerformanceIcon size={32} className={getPerformanceColor(performanceScore)} />
              <div>
                <div className={`text-3xl font-bold ${getPerformanceColor(performanceScore)}`}>
                  {performanceScore}%
                </div>
                <div className="text-xs text-gray-400">Overall Performance</div>
              </div>
            </div>
            <div className="text-right">
              <div className="text-sm text-gray-400">Active Features</div>
              <div className="text-xs text-cyan-400">
                {activeFeatures.length} running
              </div>
            </div>
          </div>
        </div>

        {/* Metrics Grid */}
        <div className="grid grid-cols-2 gap-3">
          {/* FPS */}
          <div className="bg-black/50 rounded-lg p-3">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center space-x-2">
                <Activity size={16} className="text-green-400" />
                <span className="text-sm text-gray-300">FPS</span>
              </div>
              <span className={`text-lg font-bold ${fps >= 50 ? 'text-green-400' : fps >= 30 ? 'text-yellow-400' : 'text-red-400'}`}>
                {fps}
              </span>
            </div>
            <div className="w-full bg-black/70 rounded-full h-2">
              <div 
                className={`h-full rounded-full transition-all duration-300 ${
                  fps >= 50 ? 'bg-green-400' : fps >= 30 ? 'bg-yellow-400' : 'bg-red-400'
                }`}
                style={{ width: `${Math.min(100, (fps / 60) * 100)}%` }}
              />
            </div>
          </div>

          {/* CPU Usage */}
          <div className="bg-black/50 rounded-lg p-3">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center space-x-2">
                <Cpu size={16} className="text-blue-400" />
                <span className="text-sm text-gray-300">CPU</span>
              </div>
              <span className={`text-lg font-bold ${cpuUsage <= 60 ? 'text-green-400' : cpuUsage <= 80 ? 'text-yellow-400' : 'text-red-400'}`}>
                {cpuUsage}%
              </span>
            </div>
            <div className="w-full bg-black/70 rounded-full h-2">
              <div 
                className={`h-full rounded-full transition-all duration-300 ${
                  cpuUsage <= 60 ? 'bg-green-400' : cpuUsage <= 80 ? 'bg-yellow-400' : 'bg-red-400'
                }`}
                style={{ width: `${cpuUsage}%` }}
              />
            </div>
          </div>

          {/* Memory Usage */}
          <div className="bg-black/50 rounded-lg p-3">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center space-x-2">
                <MemoryStick size={16} className="text-purple-400" />
                <span className="text-sm text-gray-300">Memory</span>
              </div>
              <span className={`text-lg font-bold ${memoryUsage <= 70 ? 'text-green-400' : memoryUsage <= 85 ? 'text-yellow-400' : 'text-red-400'}`}>
                {memoryUsage}%
              </span>
            </div>
            <div className="w-full bg-black/70 rounded-full h-2">
              <div 
                className={`h-full rounded-full transition-all duration-300 ${
                  memoryUsage <= 70 ? 'bg-green-400' : memoryUsage <= 85 ? 'bg-yellow-400' : 'bg-red-400'
                }`}
                style={{ width: `${memoryUsage}%` }}
              />
            </div>
          </div>

          {/* Network Latency */}
          <div className="bg-black/50 rounded-lg p-3">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center space-x-2">
                <Wifi size={16} className="text-cyan-400" />
                <span className="text-sm text-gray-300">Latency</span>
              </div>
              <span className={`text-lg font-bold ${networkLatency <= 30 ? 'text-green-400' : networkLatency <= 50 ? 'text-yellow-400' : 'text-red-400'}`}>
                {networkLatency}ms
              </span>
            </div>
            <div className="w-full bg-black/70 rounded-full h-2">
              <div 
                className={`h-full rounded-full transition-all duration-300 ${
                  networkLatency <= 30 ? 'bg-green-400' : networkLatency <= 50 ? 'bg-yellow-400' : 'bg-red-400'
                }`}
                style={{ width: `${Math.min(100, (networkLatency / 100) * 100)}%` }}
              />
            </div>
          </div>
        </div>

        {/* Active Features */}
        <div className="bg-black/50 rounded-lg p-3">
          <div className="flex items-center space-x-2 mb-2">
            <Zap size={16} className="text-yellow-400" />
            <span className="text-sm text-gray-300">Active Features</span>
          </div>
          <div className="flex flex-wrap gap-2">
            {activeFeatures.map((feature, index) => (
              <span key={index} className="px-2 py-1 bg-cyan-500/20 text-cyan-400 text-xs rounded-full border border-cyan-500/30">
                {feature}
              </span>
            ))}
            {activeFeatures.length === 0 && (
              <span className="text-xs text-gray-500">No active features</span>
            )}
          </div>
        </div>

        {/* Performance Alerts */}
        {alerts.length > 0 && (
          <div className="bg-black/50 rounded-lg p-3">
            <div className="flex items-center space-x-2 mb-2">
              <AlertTriangle size={16} className="text-orange-400" />
              <span className="text-sm text-gray-300">Performance Alerts</span>
            </div>
            <div className="space-y-1">
              {alerts.map((alert, index) => (
                <div key={index} className={`flex items-center space-x-2 text-xs ${
                  alert.type === 'error' ? 'text-red-400' : 'text-yellow-400'
                }`}>
                  <alert.icon size={12} />
                  <span>{alert.message}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Optimization Suggestions */}
        <div className="bg-gradient-to-r from-blue-500/10 to-purple-500/10 rounded-lg p-3 border border-blue-500/20">
          <div className="flex items-center space-x-2 mb-2">
            <Brain size={16} className="text-blue-400" />
            <span className="text-sm text-gray-300">AI Optimization Tips</span>
          </div>
          <div className="text-xs text-gray-400 space-y-1">
            {performanceScore < 60 && (
              <>
                <p>• Consider closing unused features to improve performance</p>
                <p>• Reduce video resolution for better FPS</p>
              </>
            )}
            {memoryUsage > 80 && (
              <p>• High memory usage detected - try refreshing the page</p>
            )}
            {cpuUsage > 70 && (
              <p>• Close background applications to reduce CPU load</p>
            )}
            {performanceScore >= 80 && (
              <p>• Excellent performance! System is running optimally</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default PerformanceMonitor;
