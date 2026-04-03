import React, { useState, useRef, useCallback, useEffect } from 'react';
import { Hand, Pen, Eraser, Palette, RotateCw, RotateCcw, Save, Download, Trash2, Undo, Redo, ZoomIn, ZoomOut, Move, Circle, Square, Triangle, Type, Brush, Droplet, Sparkles, Eye, EyeOff, Volume2, VolumeX, X } from 'lucide-react';

const HandTrackingCanvas = ({ socket, onClose, position, onMouseDown, activeDragElement, setActiveDragElement, zIndex }) => {
  const canvasRef = useRef(null);
  const [isDrawing, setIsDrawing] = useState(false);
  const [currentTool, setCurrentTool] = useState('pen');
  const [brushSize, setBrushSize] = useState(3);
  const [brushColor, setBrushColor] = useState('#00ffff');
  const [brushOpacity, setBrushOpacity] = useState(1.0);
  const [layers, setLayers] = useState([]);
  const [currentLayer, setCurrentLayer] = useState(0);
  const [history, setHistory] = useState([]);
  const [historyStep, setHistoryStep] = useState(-1);
  const [showGrid, setShowGrid] = useState(false);
  const [showRulers, setShowRulers] = useState(false);
  const [canvasSize, setCanvasSize] = useState({ width: 800, height: 600 });
  const [zoom, setZoom] = useState(1.0);
  const [pan, setPan] = useState({ x: 0, y: 0 });

  const drawingTools = [
    { id: 'pen', name: 'Pen', icon: Pen, category: 'drawing' },
    { id: 'brush', name: 'Brush', icon: Brush, category: 'drawing' },
    { id: 'eraser', name: 'Eraser', icon: Eraser, category: 'drawing' },
    { id: 'line', name: 'Line', icon: Move, category: 'drawing' },
    { id: 'rectangle', name: 'Rectangle', icon: Square, category: 'drawing' },
    { id: 'circle', name: 'Circle', icon: Circle, category: 'drawing' },
    { id: 'triangle', name: 'Triangle', icon: Triangle, category: 'drawing' },
    { id: 'text', name: 'Text', icon: Type, category: 'drawing' },
    { id: 'fill', name: 'Fill', icon: Droplet, category: 'drawing' },
    { id: 'eyedropper', name: 'Eyedropper', icon: Eye, category: 'tools' },
    { id: 'move', name: 'Move', icon: Move, category: 'tools' }
  ];

  const colorPresets = [
    '#00ffff', '#ff00ff', '#00ff00', '#ffff00', '#ff0080', 
    '#0080ff', '#8000ff', '#ff0080', '#80ff00', '#00ff80',
    '#000000', '#ffffff', '#808080', '#ff6b6b', '#4ecdc4', '#45b7d1',
    '#96ceb4', '#d63031', '#f7cac9', '#ff6347', '#c0c0c0'
  ];

  const brushSizes = [1, 2, 3, 5, 8, 12, 16, 24, 32, 48, 64];

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // Set canvas size
    canvas.width = canvasSize.width;
    canvas.height = canvasSize.height;

    // Initialize layers
    if (layers.length === 0) {
      setLayers([{
        id: 0,
        name: 'Layer 1',
        visible: true,
        locked: false,
        data: null
      }]);
    }

    // Drawing setup
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';

    const handleCanvasResize = () => {
      const rect = canvas.getBoundingClientRect();
      setCanvasSize({ width: rect.width, height: rect.height });
    };

    window.addEventListener('resize', handleCanvasResize);
    handleCanvasResize();

    return () => {
      window.removeEventListener('resize', handleCanvasResize);
    };
  }, []);

  const getMousePos = (e) => {
    const rect = canvasRef.current.getBoundingClientRect();
    return {
      x: (e.clientX - rect.left) / zoom - pan.x,
      y: (e.clientY - rect.top) / zoom - pan.y
    };
  };

  const startDrawing = (e) => {
    if (currentTool === 'move' || currentTool === 'eyedropper') return;
    
    setIsDrawing(true);
    const pos = getMousePos(e);
    
    if (currentLayer !== null) {
      const newHistory = [...history.slice(0, historyStep + 1)];
      newHistory.push({
        tool: currentTool,
        action: 'start',
        position: pos,
        layer: currentLayer,
        timestamp: Date.now()
      });
      setHistory(newHistory);
      setHistoryStep(historyStep + 1);
    }

    if (currentTool === 'pen' || currentTool === 'brush') {
      ctx.beginPath();
      ctx.moveTo(pos.x, pos.y);
      ctx.globalAlpha = brushOpacity;
      ctx.strokeStyle = brushColor;
      ctx.lineWidth = brushSize;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';
    } else if (currentTool === 'eraser') {
      ctx.globalCompositeOperation = 'destination-out';
      ctx.beginPath();
      ctx.moveTo(pos.x, pos.y);
      ctx.globalAlpha = 1.0;
      ctx.strokeStyle = '#000000';
      ctx.lineWidth = brushSize * 2;
    } else if (currentTool === 'line') {
      ctx.beginPath();
      ctx.moveTo(pos.x, pos.y);
      ctx.globalAlpha = brushOpacity;
      ctx.strokeStyle = brushColor;
      ctx.lineWidth = brushSize;
    } else if (currentTool === 'rectangle') {
      ctx.beginPath();
      ctx.globalAlpha = brushOpacity;
      ctx.strokeStyle = brushColor;
      ctx.lineWidth = brushSize;
      setLayers(layers.map((layer, index) => {
        if (layer.id === currentLayer) {
          return { ...layer, data: { startX: pos.x, startY: pos.y } };
        }
        return layer;
      }));
    } else if (currentTool === 'circle') {
      ctx.beginPath();
      ctx.globalAlpha = brushOpacity;
      ctx.strokeStyle = brushColor;
      ctx.lineWidth = brushSize;
      setLayers(layers.map((layer, index) => {
        if (layer.id === currentLayer) {
          return { ...layer, data: { centerX: pos.x, centerY: pos.y } };
        }
        return layer;
      }));
    } else if (currentTool === 'triangle') {
      ctx.beginPath();
      ctx.globalAlpha = brushOpacity;
      ctx.strokeStyle = brushColor;
      ctx.lineWidth = brushSize;
      setLayers(layers.map((layer, index) => {
        if (layer.id === currentLayer) {
          return { ...layer, data: { points: [pos] } };
        }
        return layer;
      }));
    } else if (currentTool === 'text') {
      setLayers(layers.map((layer, index) => {
        if (layer.id === currentLayer) {
          return { ...layer, data: { text: '', position: pos, fontSize: 16 } };
        }
        return layer;
      }));
    }
  };

  const draw = (e) => {
    if (!isDrawing) return;
    
    const pos = getMousePos(e);
    const currentLayerData = layers[currentLayer]?.data;
    
    if (currentTool === 'pen' || currentTool === 'brush') {
      ctx.lineTo(pos.x, pos.y);
      ctx.stroke();
    } else if (currentTool === 'eraser') {
      ctx.lineTo(pos.x, pos.y);
      ctx.stroke();
    } else if (currentTool === 'line') {
      if (currentLayerData && currentLayerData.startX !== undefined) {
        ctx.lineTo(pos.x, pos.y);
        ctx.stroke();
      }
    } else if (currentTool === 'rectangle') {
      if (currentLayerData && currentLayerData.startX !== undefined) {
        const width = pos.x - currentLayerData.startX;
        const height = pos.y - currentLayerData.startY;
        ctx.strokeRect(currentLayerData.startX, currentLayerData.startY, width, height);
      }
    } else if (currentTool === 'circle') {
      if (currentLayerData && currentLayerData.centerX !== undefined) {
        const radius = Math.sqrt(
          Math.pow(pos.x - currentLayerData.centerX, 2) + 
          Math.pow(pos.y - currentLayerData.centerY, 2)
        );
        ctx.arc(currentLayerData.centerX, currentLayerData.centerY, radius, 0, Math.PI * 2);
        ctx.stroke();
      }
    } else if (currentTool === 'triangle') {
      if (currentLayerData && currentLayerData.points && currentLayerData.points.length > 0) {
        ctx.lineTo(pos.x, pos.y);
        ctx.stroke();
        setLayers(layers.map((layer, index) => {
          if (layer.id === currentLayer) {
            return { ...layer, data: { ...layer.data, points: [...layer.data.points, pos] } };
          }
          return layer;
        }));
      }
    } else if (currentTool === 'text') {
      if (currentLayerData) {
        setLayers(layers.map((layer, index) => {
          if (layer.id === currentLayer) {
            return { ...layer, data: { ...layer.data, text: 'Sample Text' } };
          }
          return layer;
        }));
      }
    }
  };

  const stopDrawing = (e) => {
    if (!isDrawing) return;
    
    setIsDrawing(false);
    const pos = getMousePos(e);
    
    if (currentTool === 'text') {
      // Finalize text position
      setLayers(layers.map((layer, index) => {
        if (layer.id === currentLayer) {
          return { ...layer, data: { ...layer.data, finalized: true } };
        }
        return layer;
      }));
    }
  };

  const handleCanvasClick = (e) => {
    const pos = getMousePos(e);
    
    if (currentTool === 'eyedropper') {
      const canvas = canvasRef.current;
      const ctx = canvas.getContext('2d');
      const imageData = ctx.getImageData(pos.x * zoom, pos.y * zoom, 1, 1);
      const pixel = imageData.data;
      const index = (pos.y * canvas.width + pos.x) * 4;
      const r = pixel[index];
      const g = pixel[index + 1];
      const b = pixel[index + 2];
      const hex = '#' + ((1 << 24) + (r << 16) + (g << 8) + b).toString(16).padStart(6, '0');
      setBrushColor(hex);
    } else if (currentTool === 'move') {
      // Move tool - could be used for panning
      setPan({ x: pos.x, y: pos.y });
    }
  };

  const addLayer = () => {
    const newLayer = {
      id: Date.now(),
      name: `Layer ${layers.length + 1}`,
      visible: true,
      locked: false,
      data: null
    };
    setLayers([...layers, newLayer]);
    if (currentLayer === null) {
      setCurrentLayer(layers.length);
    }
  };

  const deleteLayer = (layerId) => {
    setLayers(layers.filter(layer => layer.id !== layerId));
    if (currentLayer === layerId) {
      setCurrentLayer(layers.length > 1 ? layers[0].id : null);
    }
  };

  const toggleLayerVisibility = (layerId) => {
    setLayers(layers.map(layer => 
      layer.id === layerId ? { ...layer, visible: !layer.visible } : layer
    ));
  };

  const toggleLayerLock = (layerId) => {
    setLayers(layers.map(layer => 
      layer.id === layerId ? { ...layer, locked: !layer.locked } : layer
    ));
  };

  const clearCanvas = () => {
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
  };

  const saveCanvas = () => {
    const canvas = canvasRef.current;
    const link = document.createElement('a');
    link.download = `hand-drawing_${Date.now()}.png`;
    link.href = canvas.toDataURL();
    link.click();
  };

  const undo = () => {
    if (historyStep > 0) {
      setHistoryStep(historyStep - 1);
      // Redraw canvas up to previous step
      redrawCanvas(historyStep - 1);
    }
  };

  const redo = () => {
    if (historyStep < history.length - 1) {
      setHistoryStep(historyStep + 1);
      // Redraw canvas up to next step
      redrawCanvas(historyStep + 1);
    }
  };

  const redrawCanvas = (step) => {
    clearCanvas();
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    
    for (let i = 0; i <= step; i++) {
      const action = history[i];
      if (!action) continue;
      
      ctx.save();
      ctx.globalAlpha = brushOpacity;
      ctx.strokeStyle = brushColor;
      ctx.lineWidth = brushSize;
      
      if (action.tool === 'pen' || action.tool === 'brush') {
        if (action.action === 'start') {
          ctx.beginPath();
          ctx.moveTo(action.position.x, action.position.y);
        } else if (action.action === 'draw') {
          ctx.lineTo(action.position.x, action.position.y);
          ctx.stroke();
        }
      } else if (action.tool === 'eraser') {
        ctx.globalCompositeOperation = 'destination-out';
        if (action.action === 'start') {
          ctx.beginPath();
          ctx.moveTo(action.position.x, action.position.y);
        } else if (action.action === 'draw') {
          ctx.lineTo(action.position.x, action.position.y);
          ctx.stroke();
        }
        ctx.globalCompositeOperation = 'source-over';
      }
      // Add other tool implementations as needed
      
      ctx.restore();
    }
  };

  const renderCanvas = () => {
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    if (!canvas || !ctx) return;

    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Apply zoom and pan
    ctx.save();
    ctx.translate(pan.x * zoom, pan.y * zoom);
    ctx.scale(zoom, zoom);

    // Draw grid if enabled
    if (showGrid) {
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.1)';
      ctx.lineWidth = 1;
      const gridSize = 20 * zoom;
      
      for (let x = 0; x <= canvas.width; x += gridSize) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, canvas.height);
        ctx.stroke();
      }
      
      for (let y = 0; y <= canvas.height; y += gridSize) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(canvas.width, y);
        ctx.stroke();
      }
    }

    // Draw rulers if enabled
    if (showRulers) {
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.5)';
      ctx.fillStyle = 'rgba(255, 255, 255, 0.8)';
      ctx.font = '12px monospace';
      ctx.lineWidth = 1;
      
      // Horizontal ruler
      ctx.beginPath();
      ctx.moveTo(0, 20);
      ctx.lineTo(canvas.width, 20);
      ctx.stroke();
      
      // Vertical ruler
      for (let x = 0; x <= canvas.width; x += 50) {
        ctx.fillText(x.toString(), 5, 15);
        ctx.beginPath();
        ctx.moveTo(x, 10);
        ctx.lineTo(x, 30);
        ctx.stroke();
      }
    }

    // Draw layers
    layers.forEach((layer, index) => {
      if (!layer.visible || !layer.data) return;
      
      ctx.save();
      ctx.globalAlpha = layer.locked ? 0.5 : 1.0;
      
      if (layer.data.startX !== undefined) {
        // Drawing in progress
        ctx.strokeStyle = brushColor;
        ctx.lineWidth = brushSize;
        ctx.lineCap = 'round';
        ctx.lineJoin = 'round';
        
        if (layer.data.tool === 'pen' || layer.data.tool === 'brush') {
          ctx.beginPath();
          ctx.moveTo(layer.data.startX, layer.data.startY);
          if (layer.data.points && layer.data.points.length > 0) {
            ctx.lineTo(layer.data.points[layer.data.points.length - 1].x, layer.data.points[layer.data.points.length - 1].y);
          }
          ctx.stroke();
        } else if (layer.data.tool === 'rectangle') {
          const width = layer.data.points?.[0]?.x - layer.data.startX || 0;
          const height = layer.data.points?.[0]?.y - layer.data.startY || 0;
          ctx.strokeRect(layer.data.startX, layer.data.startY, width, height);
        } else if (layer.data.tool === 'circle') {
          const radius = layer.data.radius || 20;
          ctx.beginPath();
          ctx.arc(layer.data.centerX, layer.data.centerY, radius, 0, Math.PI * 2);
          ctx.stroke();
        } else if (layer.data.tool === 'triangle') {
          if (layer.data.points && layer.data.points.length >= 2) {
            ctx.beginPath();
            ctx.moveTo(layer.data.points[0].x, layer.data.points[0].y);
            ctx.lineTo(layer.data.points[1].x, layer.data.points[1].y);
            if (layer.data.points[2]) {
              ctx.lineTo(layer.data.points[2].x, layer.data.points[2].y);
            }
            ctx.closePath();
            ctx.stroke();
          }
        } else if (layer.data.tool === 'text' && layer.data.text) {
          ctx.font = `${layer.data.fontSize || 16}px Arial`;
          ctx.fillStyle = brushColor;
          ctx.fillText(layer.data.text, layer.data.position.x, layer.data.position.y);
        }
      }
      
      // Draw layer border
      if (layer.locked) {
        ctx.strokeStyle = '#ff0000';
        ctx.lineWidth = 2;
        ctx.setLineDash([5, 5]);
        ctx.strokeRect(
          (index % 3) * (canvas.width / 3) + 10, 
          (Math.floor(index / 3)) * (canvas.height / 4) + 10, 
          canvas.width / 3 - 20, 
          canvas.height / 4 - 20
        );
        ctx.setLineDash([]);
      }
      
      ctx.restore();
    });

    // Draw current drawing preview
    if (isDrawing && (currentTool === 'pen' || currentTool === 'brush' || currentTool === 'eraser')) {
      ctx.save();
      ctx.globalAlpha = 0.5;
      ctx.strokeStyle = currentTool === 'eraser' ? '#000000' : brushColor;
      ctx.lineWidth = currentTool === 'eraser' ? brushSize * 2 : brushSize;
      ctx.setLineDash([5, 5]);
      
      // Draw preview cursor
      const canvas = canvasRef.current;
      const rect = canvas.getBoundingClientRect();
      const mouseX = (lastMousePos?.x || 0) * zoom + pan.x;
      const mouseY = (lastMousePos?.y || 0) * zoom + pan.y;
      
      ctx.beginPath();
      ctx.arc(mouseX, mouseY, brushSize * 2, 0, Math.PI * 2);
      ctx.stroke();
      
      ctx.setLineDash([]);
      ctx.restore();
    }

    ctx.restore();
  };

  let lastMousePos = null;

  const handleMouseMove = (e) => {
    lastMousePos = getMousePos(e);
    if (isDrawing) {
      draw(e);
    }
    renderCanvas();
  };

  const handleWheel = (e) => {
    e.preventDefault();
    const delta = e.deltaY > 0 ? 0.9 : 1.1;
    const newZoom = Math.max(0.1, Math.min(5, zoom * delta));
    setZoom(newZoom);
  };

  return (
    <div
      id="hand-tracking-canvas"
      onMouseDown={onMouseDown}
      className={`absolute bg-black/90 backdrop-blur-xl border border-white/20 rounded-xl shadow-2xl transition-all duration-200 ${
        activeDragElement === 'hand-tracking-canvas' ? 'ring-2 ring-purple-500 bg-purple-500/10' : 'ring-1 ring-white/10'
      }`}
      style={{
        left: position.x,
        top: position.y,
        transform: 'translate(-50%, -50%)',
        width: '1200px',
        height: '800px',
        zIndex: zIndex
      }}
    >
      {/* Header */}
      <div 
        className="flex items-center justify-between p-3 border-b border-white/10 cursor-move"
        onMouseDown={onMouseDown}
      >
        <div className="flex items-center space-x-3">
          <Hand className="w-5 h-5 text-purple-400" />
          <h3 className="text-white font-semibold">Hand Tracking Canvas</h3>
          <span className="text-xs text-gray-400">Advanced Drawing</span>
        </div>
        <button onClick={onClose} className="p-1 hover:bg-white/10 rounded-lg transition-colors">
          <X size={16} className="text-gray-400" />
        </button>
      </div>

      {/* Toolbar */}
      <div className="p-4 border-b border-white/10">
        <div className="grid grid-cols-2 gap-4">
          {/* Drawing Tools */}
          <div className="space-y-3">
            <div className="text-xs text-gray-400 mb-2">Drawing Tools</div>
            <div className="grid grid-cols-4 gap-2">
              {drawingTools.map(tool => (
                <button
                  key={tool.id}
                  onClick={() => setCurrentTool(tool.id)}
                  className={`p-2 rounded transition-colors ${
                    currentTool === tool.id
                      ? 'bg-blue-600 text-white'
                      : 'bg-black/70 text-gray-300 hover:bg-white/10'
                  }`}
                  title={tool.name}
                >
                  <tool.icon size={16} />
                </button>
              ))}
            </div>

            {/* Brush Settings */}
            <div className="space-y-3 mt-4">
              <div className="text-xs text-gray-400 mb-2">Brush Settings</div>
              
              {/* Brush Size */}
              <div className="flex items-center justify-between mb-2">
                <label className="text-xs text-gray-400">Size</label>
                <input
                  type="range"
                  min="1"
                  max="64"
                  value={brushSize}
                  onChange={(e) => setBrushSize(Number(e.target.value))}
                  className="w-32 bg-black/70 border border-white/20 rounded px-2 py-1 text-white text-sm"
                />
                <span className="text-xs text-gray-400 w-8">{brushSize}px</span>
              </div>

              {/* Brush Color */}
              <div className="flex items-center justify-between mb-2">
                <label className="text-xs text-gray-400">Color</label>
                <div className="flex items-center space-x-2">
                  <input
                    type="color"
                    value={brushColor}
                    onChange={(e) => setBrushColor(e.target.value)}
                    className="w-16 h-8 bg-black/70 border border-white/20 rounded"
                  />
                  <div className="grid grid-cols-8 gap-1">
                    {colorPresets.map(color => (
                      <button
                        key={color}
                        onClick={() => setBrushColor(color)}
                        className={`w-6 h-6 rounded border-2 transition-colors ${
                          brushColor === color ? 'border-blue-400' : 'border-gray-600'
                        }`}
                        style={{ backgroundColor: color }}
                      />
                    ))}
                  </div>
                </div>
              </div>

              {/* Brush Opacity */}
              <div className="flex items-center justify-between mb-2">
                <label className="text-xs text-gray-400">Opacity</label>
                <input
                  type="range"
                  min="0.1"
                  max="1.0"
                  step="0.1"
                  value={brushOpacity}
                  onChange={(e) => setBrushOpacity(Number(e.target.value))}
                  className="w-32 bg-black/70 border border-white/20 rounded px-2 py-1 text-white text-sm"
                />
                <span className="text-xs text-gray-400 w-8">{Math.round(brushOpacity * 100)}%</span>
              </div>
            </div>
          </div>

          {/* Canvas Tools */}
          <div className="space-y-3">
            <div className="text-xs text-gray-400 mb-2">Canvas Tools</div>
            <div className="grid grid-cols-3 gap-2">
              <button
                onClick={() => setShowGrid(!showGrid)}
                className={`p-2 rounded transition-colors ${
                  showGrid ? 'bg-blue-600 text-white' : 'bg-black/70 text-gray-300 hover:bg-white/10'
                }`}
              >
                <div className="flex flex-col items-center">
                  <div className="w-4 h-4 mb-1">Grid</div>
                  <div className={`w-8 h-1 rounded ${
                    showGrid ? 'bg-green-400' : 'bg-gray-600'
                  }`} />
                </div>
              </button>

              <button
                onClick={() => setShowRulers(!showRulers)}
                className={`p-2 rounded transition-colors ${
                  showRulers ? 'bg-blue-600 text-white' : 'bg-black/70 text-gray-300 hover:bg-white/10'
                }`}
              >
                <div className="flex flex-col items-center">
                  <div className="w-4 h-4 mb-1">Rulers</div>
                  <div className={`w-8 h-1 rounded ${
                    showRulers ? 'bg-green-400' : 'bg-gray-600'
                  }`} />
                </div>
              </button>

              <button onClick={clearCanvas} className="p-2 bg-red-600 hover:bg-red-700 text-white rounded transition-colors">
                <Trash2 size={16} />
              </button>
            </div>

            {/* Zoom Controls */}
            <div className="flex items-center space-x-2">
              <button
                onClick={() => setZoom(Math.max(0.1, zoom - 0.1))}
                className="p-2 bg-black/70 text-gray-300 hover:bg-white/10 rounded"
              >
                <ZoomOut size={16} />
              </button>
              <span className="text-xs text-gray-400 w-12 text-center">{Math.round(zoom * 100)}%</span>
              <button
                onClick={() => setZoom(Math.min(5, zoom + 0.1))}
                className="p-2 bg-black/70 text-gray-300 hover:bg-white/10 rounded"
              >
                <ZoomIn size={16} />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Layers Panel */}
      <div className="p-4 border-b border-white/10">
        <div className="flex items-center justify-between mb-3">
          <div className="text-xs text-gray-400">Layers</div>
          <button
            onClick={addLayer}
            className="px-3 py-1 bg-blue-600 hover:bg-blue-700 text-white rounded text-sm transition-colors"
          >
            Add Layer
          </button>
        </div>
        
        <div className="space-y-2 max-h-48 overflow-y-auto">
          {layers.map((layer, index) => (
            <div
              key={layer.id}
              className={`flex items-center justify-between p-2 rounded cursor-pointer transition-colors ${
                currentLayer === layer.id ? 'bg-blue-600/20' : 'bg-black/70 hover:bg-white/10'
              }`}
              onClick={() => !layer.locked && setCurrentLayer(layer.id)}
            >
              <div className="flex items-center space-x-3">
                <div className="flex items-center space-x-2">
                  {layer.locked ? (
                    <EyeOff size={16} className="text-red-400" />
                  ) : (
                    <Eye size={16} className="text-green-400" />
                  )}
                  <span className="text-sm text-white">{layer.name}</span>
                </div>
                
                <div className="flex items-center space-x-2">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      toggleLayerVisibility(layer.id);
                    }}
                    className={`p-1 rounded transition-colors ${
                      layer.visible ? 'bg-green-600' : 'bg-gray-600'
                    }`}
                  >
                    {layer.visible ? (
                      <Eye size={14} className="text-white" />
                    ) : (
                      <EyeOff size={14} className="text-white" />
                    )}
                  </button>
                  
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      toggleLayerLock(layer.id);
                    }}
                    className={`p-1 rounded transition-colors ${
                      layer.locked ? 'bg-red-600' : 'bg-gray-600'
                    }`}
                  >
                    {layer.locked ? (
                      <RotateCw size={14} className="text-white" />
                    ) : (
                      <RotateCcw size={14} className="text-white" />
                    )}
                  </button>
                  
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      deleteLayer(layer.id);
                    }}
                    className="p-1 bg-red-600 hover:bg-red-700 text-white rounded transition-colors"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* History Controls */}
      <div className="p-4 border-b border-white/10">
        <div className="flex items-center justify-between mb-3">
          <div className="text-xs text-gray-400">History</div>
          <div className="flex items-center space-x-2">
            <button
              onClick={undo}
              disabled={historyStep <= 0}
              className="px-3 py-1 bg-gray-600 hover:bg-gray-700 text-white rounded text-sm transition-colors disabled:opacity-50"
            >
              <Undo size={16} />
            </button>
            <button
              onClick={redo}
              disabled={historyStep >= history.length - 1}
              className="px-3 py-1 bg-gray-600 hover:bg-gray-700 text-white rounded text-sm transition-colors disabled:opacity-50"
            >
              <Redo size={16} />
            </button>
          </div>
        </div>
        
        <div className="flex items-center justify-between">
          <div className="text-xs text-gray-400">Step {historyStep + 1} / {history.length}</div>
          <button
            onClick={saveCanvas}
            className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded text-sm transition-colors flex items-center space-x-2"
          >
            <Save size={16} />
            Save
          </button>
        </div>
      </div>

      {/* Canvas */}
      <div className="flex-1 p-4 bg-black rounded-lg overflow-hidden">
        <canvas
          ref={canvasRef}
          onMouseDown={handleCanvasClick}
          onMouseMove={handleMouseMove}
          onMouseUp={stopDrawing}
          onMouseWheel={handleWheel}
          className="w-full h-full cursor-crosshair bg-white"
          style={{
            cursor: currentTool === 'move' ? 'move' : 'crosshair'
          }}
        />
      </div>
    </div>
  );
};

export default HandTrackingCanvas;
