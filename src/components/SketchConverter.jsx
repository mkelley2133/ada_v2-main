import React, { useState, useRef, useCallback } from 'react';
import { Upload, Download, Palette, Wand2, Image as ImageIcon, Loader2, X } from 'lucide-react';

const SketchConverter = ({ socket, onClose, position, onMouseDown, activeDragElement, setActiveDragElement, zIndex }) => {
  const [originalImage, setOriginalImage] = useState(null);
  const [sketchImage, setSketchImage] = useState(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [sketchStyle, setSketchStyle] = useState('pencil');
  const [intensity, setIntensity] = useState(50);
  const canvasRef = useRef(null);
  const fileInputRef = useRef(null);

  const handleImageUpload = useCallback((event) => {
    const file = event.target.files[0];
    if (file && file.type.startsWith('image/')) {
      const reader = new FileReader();
      reader.onload = (e) => {
        setOriginalImage(e.target.result);
        setSketchImage(null);
      };
      reader.readAsDataURL(file);
    }
  }, []);

  const convertToSketch = useCallback(async () => {
    if (!originalImage || !canvasRef.current) return;

    setIsProcessing(true);
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');

    // Load original image
    const img = new Image();
    img.onload = () => {
      // Set canvas dimensions
      canvas.width = img.width;
      canvas.height = img.height;

      // Draw original image
      ctx.drawImage(img, 0, 0);

      // Get image data
      const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
      const data = imageData.data;

      // Apply sketch effect based on style
      switch (sketchStyle) {
        case 'pencil':
          applyPencilSketch(data, intensity);
          break;
        case 'charcoal':
          applyCharcoalSketch(data, intensity);
          break;
        case 'ink':
          applyInkSketch(data, intensity);
          break;
        case 'colored':
          applyColoredSketch(data, intensity);
          break;
      }

      // Put processed image data back
      ctx.putImageData(imageData, 0, 0);

      // Convert to data URL
      const sketchDataUrl = canvas.toDataURL('image/png');
      setSketchImage(sketchDataUrl);
      setIsProcessing(false);
    };

    img.src = originalImage;
  }, [originalImage, sketchStyle, intensity]);

  const applyPencilSketch = (data, intensity) => {
    const width = Math.sqrt(data.length / 4);
    const height = width;
    const output = new Uint8ClampedArray(data);

    // First pass: Convert to grayscale with enhanced contrast
    for (let i = 0; i < data.length; i += 4) {
      const gray = data[i] * 0.299 + data[i + 1] * 0.587 + data[i + 2] * 0.114;
      // Enhance contrast
      const enhanced = Math.pow(gray / 255, 0.5) * 255;
      data[i] = enhanced;
      data[i + 1] = enhanced;
      data[i + 2] = enhanced;
    }

    // Advanced edge detection with multiple kernels
    for (let y = 2; y < height - 2; y++) {
      for (let x = 2; x < width - 2; x++) {
        const idx = (y * width + x) * 4;
        
        // Sobel operators for stronger edge detection
        let sobelX = 0, sobelY = 0;
        
        // Sobel X kernel
        sobelX += -1 * data[((y - 1) * width + (x - 1)) * 4];
        sobelX += 1 * data[((y - 1) * width + (x + 1)) * 4];
        sobelX += -2 * data[(y * width + (x - 1)) * 4];
        sobelX += 2 * data[(y * width + (x + 1)) * 4];
        sobelX += -1 * data[((y + 1) * width + (x - 1)) * 4];
        sobelX += 1 * data[((y + 1) * width + (x + 1)) * 4];
        
        // Sobel Y kernel
        sobelY += -1 * data[((y - 1) * width + (x - 1)) * 4];
        sobelY += -2 * data[((y - 1) * width + x) * 4];
        sobelY += -1 * data[((y - 1) * width + (x + 1)) * 4];
        sobelY += 1 * data[((y + 1) * width + (x - 1)) * 4];
        sobelY += 2 * data[((y + 1) * width + x) * 4];
        sobelY += 1 * data[((y + 1) * width + (x + 1)) * 4];
        
        const edge = Math.sqrt(sobelX * sobelX + sobelY * sobelY);
        
        // Apply artistic pencil effect with variable line thickness
        const pencilStrength = Math.min(255, edge * (intensity / 20));
        const sketchValue = 255 - pencilStrength;
        
        // Add subtle texture for pencil effect
        const texture = Math.sin(x * 0.1) * Math.cos(y * 0.1) * 10;
        const finalValue = Math.max(0, Math.min(255, sketchValue + texture));
        
        output[idx] = finalValue;
        output[idx + 1] = finalValue;
        output[idx + 2] = finalValue;
      }
    }

    // Copy output back
    for (let i = 0; i < data.length; i++) {
      data[i] = output[i];
    }
  };

  const applyCharcoalSketch = (data, intensity) => {
    const width = Math.sqrt(data.length / 4);
    const height = width;
    
    // Convert to grayscale first
    for (let i = 0; i < data.length; i += 4) {
      const gray = data[i] * 0.299 + data[i + 1] * 0.587 + data[i + 2] * 0.114;
      data[i] = gray;
      data[i + 1] = gray;
      data[i + 2] = gray;
    }

    // Apply strong edge detection for charcoal effect
    const output = new Uint8ClampedArray(data);
    
    for (let y = 2; y < height - 2; y++) {
      for (let x = 2; x < width - 2; x++) {
        const idx = (y * width + x) * 4;
        
        // Enhanced edge detection for bold charcoal lines
        let edgeStrength = 0;
        
        // Multiple directional edge detection
        const directions = [
          [-1, 0], [1, 0], [0, -1], [0, 1],  // cardinal
          [-1, -1], [1, -1], [-1, 1], [1, 1] // diagonal
        ];
        
        for (const [dx, dy] of directions) {
          const neighborIdx = ((y + dy) * width + (x + dx)) * 4;
          edgeStrength += Math.abs(data[idx] - data[neighborIdx]);
        }
        
        // Apply charcoal effect with heavy texture
        const charcoalStrength = Math.min(255, edgeStrength * (intensity / 15));
        
        // Add random charcoal texture
        const texture = (Math.random() - 0.5) * 40;
        const smudge = Math.sin(x * 0.05) * Math.cos(y * 0.05) * 20;
        
        const charcoalValue = 255 - charcoalStrength + texture + smudge;
        const finalValue = Math.max(0, Math.min(255, charcoalValue));
        
        output[idx] = finalValue;
        output[idx + 1] = finalValue;
        output[idx + 2] = finalValue;
      }
    }

    // Apply smudging effect for charcoal
    for (let y = 1; y < height - 1; y++) {
      for (let x = 1; x < width - 1; x++) {
        const idx = (y * width + x) * 4;
        
        // Average with neighbors for smudge effect
        const neighbors = [
          ((y - 1) * width + x) * 4,
          ((y + 1) * width + x) * 4,
          (y * width + (x - 1)) * 4,
          (y * width + (x + 1)) * 4
        ];
        
        let avg = 0;
        for (const nIdx of neighbors) {
          avg += output[nIdx];
        }
        avg /= 4;
        
        // Blend original with smudged version
        const smudgeFactor = 0.3;
        data[idx] = output[idx] * (1 - smudgeFactor) + avg * smudgeFactor;
        data[idx + 1] = data[idx];
        data[idx + 2] = data[idx];
      }
    }
  };

  const applyInkSketch = (data, intensity) => {
    const width = Math.sqrt(data.length / 4);
    const height = width;
    
    // Convert to grayscale
    for (let i = 0; i < data.length; i += 4) {
      const gray = data[i] * 0.299 + data[i + 1] * 0.587 + data[i + 2] * 0.114;
      data[i] = gray;
      data[i + 1] = gray;
      data[i + 2] = gray;
    }

    // Advanced ink pen effect with variable line weights
    const output = new Uint8ClampedArray(data);
    
    for (let y = 1; y < height - 1; y++) {
      for (let x = 1; x < width - 1; x++) {
        const idx = (y * width + x) * 4;
        
        // Multi-directional edge detection for ink lines
        let edgeX = 0, edgeY = 0;
        
        // Horizontal edges
        edgeX += -2 * data[((y - 1) * width + (x - 1)) * 4];
        edgeX += 2 * data[((y - 1) * width + (x + 1)) * 4];
        edgeX += -3 * data[(y * width + (x - 1)) * 4];
        edgeX += 3 * data[(y * width + (x + 1)) * 4];
        edgeX += -2 * data[((y + 1) * width + (x - 1)) * 4];
        edgeX += 2 * data[((y + 1) * width + (x + 1)) * 4];
        
        // Vertical edges
        edgeY += -2 * data[((y - 1) * width + (x - 1)) * 4];
        edgeY += -3 * data[((y - 1) * width + x) * 4];
        edgeY += -2 * data[((y - 1) * width + (x + 1)) * 4];
        edgeY += 2 * data[((y + 1) * width + (x - 1)) * 4];
        edgeY += 3 * data[((y + 1) * width + x) * 4];
        edgeY += 2 * data[((y + 1) * width + (x + 1)) * 4];
        
        const edgeMagnitude = Math.sqrt(edgeX * edgeX + edgeY * edgeY);
        
        // Create variable line thickness based on edge strength
        const lineWeight = Math.min(255, edgeMagnitude * (intensity / 10));
        
        // Apply high contrast with artistic threshold
        const threshold = 180 - (intensity * 0.5);
        const inkValue = lineWeight > threshold ? 0 : 255;
        
        // Add subtle ink bleed effect
        const bleed = Math.random() < 0.05 ? 50 : 0;
        const finalValue = Math.max(0, Math.min(255, inkValue + bleed));
        
        output[idx] = finalValue;
        output[idx + 1] = finalValue;
        output[idx + 2] = finalValue;
      }
    }

    // Apply ink smoothing for more natural pen strokes
    for (let i = 0; i < data.length; i += 4) {
      data[i] = output[i];
      data[i + 1] = output[i + 1];
      data[i + 2] = output[i + 2];
    }
  };

  const applyColoredSketch = (data, intensity) => {
    const width = Math.sqrt(data.length / 4);
    const height = width;
    const originalData = new Uint8ClampedArray(data);
    
    // Apply artistic colored pencil effect
    for (let y = 1; y < height - 1; y++) {
      for (let x = 1; x < width - 1; x++) {
        const idx = (y * width + x) * 4;
        
        // Calculate edge strength for each color channel
        let totalEdgeStrength = 0;
        const channelEdges = [0, 0, 0]; // R, G, B edges
        
        for (let c = 0; c < 3; c++) {
          // Enhanced edge detection for colored pencils
          let sobelX = 0, sobelY = 0;
          
          // Sobel operators for each color channel
          sobelX += -1 * originalData[((y - 1) * width + (x - 1)) * 4 + c];
          sobelX += 1 * originalData[((y - 1) * width + (x + 1)) * 4 + c];
          sobelX += -2 * originalData[(y * width + (x - 1)) * 4 + c];
          sobelX += 2 * originalData[(y * width + (x + 1)) * 4 + c];
          sobelX += -1 * originalData[((y + 1) * width + (x - 1)) * 4 + c];
          sobelX += 1 * originalData[((y + 1) * width + (x + 1)) * 4 + c];
          
          sobelY += -1 * originalData[((y - 1) * width + (x - 1)) * 4 + c];
          sobelY += -2 * originalData[((y - 1) * width + x) * 4 + c];
          sobelY += -1 * originalData[((y - 1) * width + (x + 1)) * 4 + c];
          sobelY += 1 * originalData[((y + 1) * width + (x - 1)) * 4 + c];
          sobelY += 2 * originalData[((y + 1) * width + x) * 4 + c];
          sobelY += 1 * originalData[((y + 1) * width + (x + 1)) * 4 + c];
          
          channelEdges[c] = Math.sqrt(sobelX * sobelX + sobelY * sobelY);
          totalEdgeStrength += channelEdges[c];
        }
        
        // Apply artistic colored pencil effect
        const avgEdgeStrength = totalEdgeStrength / 3;
        const sketchFactor = Math.min(1, avgEdgeStrength / 200 * (intensity / 50));
        
        // Create colored pencil texture
        const texture = Math.sin(x * 0.15 + y * 0.1) * 15;
        const colorVariation = (Math.random() - 0.5) * 10;
        
        for (let c = 0; c < 3; c++) {
          // Preserve original color but add sketch-like qualities
          const originalColor = originalData[idx + c];
          
          // Enhance color saturation for artistic effect
          const enhancedColor = Math.pow(originalColor / 255, 0.8) * 255;
          
          // Apply sketch effect while maintaining color
          const sketchColor = enhancedColor * (1 - sketchFactor * 0.6) + 
                            (255 - sketchFactor * 100) * sketchFactor * 0.4;
          
          // Add artistic texture and variation
          const finalColor = Math.max(0, Math.min(255, 
            sketchColor + texture + colorVariation
          ));
          
          data[idx + c] = finalColor;
        }
        
        // Add cross-hatching effect for stronger edges
        if (avgEdgeStrength > 50) {
          const hatching = Math.sin(x * 0.3) * Math.cos(y * 0.3) > 0 ? -20 : 0;
          for (let c = 0; c < 3; c++) {
            data[idx + c] = Math.max(0, data[idx + c] + hatching);
          }
        }
      }
    }
  };

  const downloadSketch = useCallback(() => {
    if (!sketchImage) return;

    const link = document.createElement('a');
    link.download = `sketch-${Date.now()}.png`;
    link.href = sketchImage;
    link.click();
  }, [sketchImage]);

  const resetConverter = useCallback(() => {
    setOriginalImage(null);
    setSketchImage(null);
    setIsProcessing(false);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  }, []);

  return (
    <div
      id="sketch-converter"
      className={`absolute bg-black/90 backdrop-blur-xl border border-white/20 rounded-xl shadow-2xl transition-all duration-200 ${
        activeDragElement === 'sketch-converter' ? 'ring-2 ring-cyan-500 bg-cyan-500/10' : 'ring-1 ring-white/10'
      }`}
      style={{
        left: position.x,
        top: position.y,
        transform: 'translate(-50%, -50%)',
        width: '600px',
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
          <Palette className="w-4 h-4 text-cyan-400" />
          <h3 className="text-white font-semibold">Sketch Converter</h3>
        </div>
        <button
          onClick={onClose}
          className="p-1 hover:bg-white/10 rounded-lg transition-colors"
        >
          <X size={16} className="text-gray-400" />
        </button>
      </div>

      {/* Controls */}
      <div className="p-3 border-b border-white/10 space-y-3">
        <div className="flex items-center space-x-3">
          <input
            ref={fileInputRef}
            type="file"
            accept="image/*"
            onChange={handleImageUpload}
            className="hidden"
            id="sketch-upload"
          />
          <label
            htmlFor="sketch-upload"
            className="flex items-center space-x-2 px-3 py-2 bg-cyan-600 hover:bg-cyan-700 text-white rounded-lg cursor-pointer transition-colors"
          >
            <Upload size={16} />
            <span>Upload Image</span>
          </label>

          {originalImage && (
            <>
              <button
                onClick={convertToSketch}
                disabled={isProcessing}
                className="flex items-center space-x-2 px-3 py-2 bg-purple-600 hover:bg-purple-700 disabled:bg-gray-600 text-white rounded-lg transition-colors"
              >
                {isProcessing ? (
                  <Loader2 size={16} className="animate-spin" />
                ) : (
                  <Wand2 size={16} />
                )}
                <span>{isProcessing ? 'Processing...' : 'Convert'}</span>
              </button>

              {sketchImage && (
                <button
                  onClick={downloadSketch}
                  className="flex items-center space-x-2 px-3 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg transition-colors"
                >
                  <Download size={16} />
                  <span>Download</span>
                </button>
              )}

              <button
                onClick={resetConverter}
                className="flex items-center space-x-2 px-3 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors"
              >
                <X size={16} />
                <span>Reset</span>
              </button>
            </>
          )}
        </div>

        {originalImage && (
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2">
              <label className="text-xs text-gray-400">Style:</label>
              <select
                value={sketchStyle}
                onChange={(e) => setSketchStyle(e.target.value)}
                className="bg-black/50 border border-white/20 rounded px-2 py-1 text-xs text-white"
              >
                <option value="pencil">Pencil</option>
                <option value="charcoal">Charcoal</option>
                <option value="ink">Ink</option>
                <option value="colored">Colored</option>
              </select>
            </div>

            <div className="flex items-center space-x-2">
              <label className="text-xs text-gray-400">Intensity:</label>
              <input
                type="range"
                min="10"
                max="100"
                value={intensity}
                onChange={(e) => setIntensity(Number(e.target.value))}
                className="w-20"
              />
              <span className="text-xs text-cyan-400 w-8">{intensity}%</span>
            </div>
          </div>
        )}
      </div>

      {/* Image Display */}
      <div className="flex-1 p-3 overflow-hidden">
        {!originalImage ? (
          <div className="h-full flex flex-col items-center justify-center text-gray-500">
            <ImageIcon size={48} className="mb-2" />
            <p className="text-sm">Upload an image to convert to sketch</p>
          </div>
        ) : (
          <div className="h-full flex space-x-2">
            {/* Original Image */}
            <div className="flex-1 flex flex-col">
              <h4 className="text-xs text-gray-400 mb-1">Original</h4>
              <div className="flex-1 bg-black/50 rounded-lg overflow-hidden">
                <img
                  src={originalImage}
                  alt="Original"
                  className="w-full h-full object-contain"
                />
              </div>
            </div>

            {/* Sketch Result */}
            <div className="flex-1 flex flex-col">
              <h4 className="text-xs text-gray-400 mb-1">Sketch</h4>
              <div className="flex-1 bg-black/50 rounded-lg overflow-hidden">
                {sketchImage ? (
                  <img
                    src={sketchImage}
                    alt="Sketch"
                    className="w-full h-full object-contain"
                  />
                ) : isProcessing ? (
                  <div className="w-full h-full flex items-center justify-center">
                    <Loader2 size={32} className="text-cyan-400 animate-spin" />
                  </div>
                ) : (
                  <div className="w-full h-full flex items-center justify-center text-gray-600">
                    <ImageIcon size={32} />
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Hidden canvas for processing */}
      <canvas ref={canvasRef} className="hidden" />
    </div>
  );
};

export default SketchConverter;
