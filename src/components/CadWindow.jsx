import React, { useMemo, useState, useEffect, useRef } from 'react';
import { Canvas, useLoader, useFrame } from '@react-three/fiber';
import { OrbitControls, Center, Stage } from '@react-three/drei';
import * as THREE from 'three';
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader';
import { Printer } from 'lucide-react';

const GeometryModel = ({ geometry }) => {
    return (
        <mesh geometry={geometry} castShadow receiveShadow>
            <meshStandardMaterial color="#06b6d4" roughness={0.3} metalness={0.8} />
        </mesh>
    );
};

const LoadingCube = () => {
    const meshRef = React.useRef();
    useFrame((state, delta) => {
        meshRef.current.rotation.x += delta;
        meshRef.current.rotation.y += delta;
    });
    return (
        <mesh ref={meshRef}>
            <boxGeometry args={[10, 10, 10]} />
            <meshStandardMaterial wireframe color="cyan" transparent opacity={0.5} />
        </mesh>
    );
};

const CadWindow = ({ data, thoughts, retryInfo = {}, onClose, socket }) => {
    // data format: { format: "stl", data: "base64..." }
    const [isIterating, setIsIterating] = useState(false);
    const [prompt, setPrompt] = useState("");
    const [isSending, setIsSending] = useState(false);
    const [showBlenderWindow, setShowBlenderWindow] = useState(false);
    const [codePreview, setCodePreview] = useState(null); // { code, raw_content }
    const [error, setError] = useState(null);
    const thoughtsEndRef = useRef(null);

    // Debug log
    useEffect(() => {
        if (data) console.log("CadWindow Data:", data.format);
    }, [data]);

    // Error boundary for 3D rendering
    const [renderError, setRenderError] = useState(null);

    // Listen for generated code events
    useEffect(() => {
        if (!socket) return;

        const onCodeGenerated = (result) => {
            console.log("[CadWindow] Code generated:", result);
            setCodePreview(result);
            setIsSending(false);
        };

        socket.on('cad_code_generated', onCodeGenerated);

        return () => {
            socket.off('cad_code_generated', onCodeGenerated);
        };
    }, [socket]);

    // Auto-scroll thoughts panel
    useEffect(() => {
        if (thoughtsEndRef.current) {
            thoughtsEndRef.current.scrollIntoView({ behavior: 'smooth' });
        }
    }, [thoughts]);

    const geometry = useMemo(() => {
        if (!data || data.format !== 'stl' || !data.data) return null;

        try {
            const byteCharacters = atob(data.data);
            const byteNumbers = new Array(byteCharacters.length);
            for (let i = 0; i < byteCharacters.length; i++) {
                byteNumbers[i] = byteCharacters.charCodeAt(i);
            }
            const byteArray = new Uint8Array(byteNumbers);

            // Parse directly using THREE.STLLoader
            const loader = new STLLoader();
            const geom = loader.parse(byteArray.buffer);
            geom.center(); // Optional: Center the geometry
            setRenderError(null); // Clear any previous errors
            return geom;
        } catch (e) {
            console.error("Failed to decode/parse STL:", e);
            setRenderError("Failed to load 3D model: " + e.message);
            return null;
        }
    }, [data]);

    const handleGenerate = () => {
        if (!prompt.trim()) return;
        setIsSending(true);
        if (socket) {
            socket.emit('generate_cad', { prompt, showCode: false });
        } else {
            console.error("Socket not available in CadWindow");
        }
        setPrompt("");
    };

    const handleConfirmCode = () => {
        setShowCodeConfirmation(false);
        setIsSending(true);
        if (socket) {
            socket.emit('confirm_cad_execution', { code: generatedCode });
        }
    };

    const handleRejectCode = () => {
        setShowCodeConfirmation(false);
        setGeneratedCode("");
        setIsSending(false);
    };

    const handleOpenBlender = () => {
        if (socket) {
            socket.emit('open_blender_with_model', { data });
            setShowBlenderWindow(true);
        }
    };

    const handleIterate = () => {
        if (!prompt.trim()) return;
        setIsSending(true);
        // Assuming socket is passed as prop or available globally. 
        // If not, we might need to emit via window event or refactor App.jsx to pass it.
        // For now, looking at App.jsx structure, socket might not be prop. 
        // If socket is missing, we can use window.socket if available or emit a custom event.

        if (socket) {
            socket.emit('iterate_cad', { prompt, showCode: false });
        } else {
            console.error("Socket not available in CadWindow");
        }

        setIsIterating(false);
        setPrompt("");
        setIsSending(false);
    };

    return (
        <div className="w-full h-full relative group bg-gray-900 rounded-lg overflow-hidden border border-red-500/30">
            {/* Close Button */}
            <div className="absolute top-2 right-2 z-10 opacity-0 group-hover:opacity-100 transition-opacity">
                <button onClick={onClose} className="bg-red-500/20 hover:bg-red-500/50 text-red-500 p-1 rounded">X</button>
            </div>

            {/* Top Toolbar */}
            <div className="absolute top-2 left-2 z-10 opacity-0 group-hover:opacity-100 transition-opacity flex gap-2">
                <button
                    onClick={() => setIsIterating(true)}
                    className="bg-red-500/20 hover:bg-red-500/50 text-red-400 text-xs px-2 py-1 rounded border border-red-500/30 backdrop-blur-sm"
                >
                    ITERATE
                </button>
                <button
                    onClick={() => {
                        // Trigger print from current available data if possible, or just open printer window
                        // Since slicing requires backend file, we ideally emit an event or show UI
                        // For now we'll rely on voice or tool window, but user requested button here.
                        // Best approach: Open Printer Window + Auto-populate / Trigger
                        if (socket) socket.emit('request_print_window');
                    }}
                    className="bg-green-500/20 hover:bg-green-500/50 text-green-400 text-xs px-2 py-1 rounded border border-green-500/30 backdrop-blur-sm flex items-center gap-1"
                >
                    <Printer size={12} /> PRINT
                </button>
                {data && data.format === 'stl' && (
                    <button
                        onClick={handleOpenBlender}
                        className="bg-blue-500/20 hover:bg-blue-500/50 text-blue-400 text-xs px-2 py-1 rounded border border-blue-500/30 backdrop-blur-sm"
                    >
                        BLENDER
                    </button>
                )}
                <button
                    onClick={() => {
                        // Request code preview for the current prompt (showCode=true)
                        if (socket && prompt.trim()) {
                            const isIterate = !!data;
                            if (isIterate) {
                                socket.emit('iterate_cad', { prompt, showCode: true });
                            } else {
                                socket.emit('generate_cad', { prompt, showCode: true });
                            }
                            setIsSending(true);
                        }
                    }}
                    disabled={isSending || !prompt.trim()}
                    className="bg-purple-500/20 hover:bg-purple-500/50 text-purple-400 text-xs px-2 py-1 rounded border border-purple-500/30 backdrop-blur-sm disabled:opacity-50"
                >
                    SHOW CODE
                </button>
            </div>

            {/* Iteration / Generation Overlay */}
            {/* Show if iterating OR if no data exists (and not loading) */}
            {(isIterating || (!data && data?.format !== 'loading')) && (
                <div className={`absolute inset-0 z-20 ${!data ? 'bg-gray-900' : 'bg-black/80'} flex items-center justify-center p-4`}>
                    <div className="bg-gray-800 border border-red-500/50 rounded p-4 w-full max-w-sm pointer-events-auto shadow-[0_0_20px_rgba(239,68,68,0.2)]">
                        <h4 className="text-red-400 text-sm mb-2 font-mono">
                            {!data ? "New Design" : "Refine Design"}
                        </h4>
                        <textarea
                            value={prompt}
                            onChange={(e) => setPrompt(e.target.value)}
                            placeholder={!data ? "Describe what you want to create..." : "e.g., Make the wheels bigger..."}
                            className="w-full bg-gray-900 border border-gray-700 rounded p-2 text-white text-sm mb-3 focus:outline-none focus:border-red-500 h-24 resize-none"
                            autoFocus
                            onKeyDown={(e) => {
                                if (e.key === 'Enter' && !e.shiftKey) {
                                    e.preventDefault();
                                    !data ? handleGenerate() : handleIterate();
                                }
                            }}
                        />
                        <div className="flex justify-end gap-2">
                            {/* Only show cancel if we have data to go back to */}
                            {data && (
                                <button
                                    onClick={() => setIsIterating(false)}
                                    className="text-gray-400 text-xs hover:text-white px-2 py-1"
                                >
                                    Cancel
                                </button>
                            )}
                            <button
                                onClick={!data ? handleGenerate : handleIterate}
                                disabled={isSending}
                                className="bg-red-600 hover:bg-red-500 text-white text-xs px-3 py-1 rounded"
                            >
                                {isSending ? "Generating..." : (!data ? "Generate" : "Update")}
                            </button>
                        </div>
                    </div>
                </div>
            )}

            <Canvas
                dpr={[1, 1.25]}
                gl={{ antialias: false, powerPreference: 'low-power' }}
                shadows={false}
                camera={{ position: [4, 4, 4], fov: 45 }}
            >
                <color attach="background" args={['#101010']} />

                <ambientLight intensity={0.6} />
                <directionalLight position={[5, 8, 5]} intensity={0.9} />

                {data?.format === 'loading' ? (
                    <LoadingCube />
                ) : (
                    geometry && (
                        <Center>
                            <GeometryModel geometry={geometry} />
                        </Center>
                    )
                )}

                <OrbitControls autoRotate={!isIterating} autoRotateSpeed={1} makeDefault />
            </Canvas>

            {/* Streaming Thoughts Panel */}
            {data?.format === 'loading' && (
                <div className="absolute inset-y-0 right-0 w-2/5 p-4 bg-black/70 backdrop-blur-sm border-l border-green-500/30 overflow-hidden flex flex-col">
                    <div className="flex items-center justify-between mb-2">
                        <h4 className="text-green-400 text-xs font-mono tracking-widest uppercase flex items-center gap-2">
                            <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>
                            Designer Thinking...
                        </h4>
                        {retryInfo.attempt && (
                            <span className={`text-xs font-mono px-2 py-0.5 rounded ${retryInfo.error ? 'bg-yellow-500/20 text-yellow-400' : 'bg-red-500/20 text-red-400'}`}>
                                Attempt {retryInfo.attempt}/{retryInfo.maxAttempts || 3}
                            </span>
                        )}
                    </div>
                    {retryInfo.error && (
                        <div className="mb-2 p-2 bg-red-500/10 border border-red-500/30 rounded text-red-400 text-xs font-mono">
                            <span className="text-red-500 font-bold">⚠ Error:</span> {retryInfo.error}
                        </div>
                    )}
                    <div className="flex-1 overflow-y-auto text-green-400/80 text-xs font-mono whitespace-pre-wrap leading-relaxed scrollbar-thin scrollbar-thumb-green-500/30">
                        {thoughts}
                        <div ref={thoughtsEndRef} />
                    </div>
                </div>
            )}

            <div className="absolute bottom-2 left-2 text-[10px] text-red-500/50 font-mono tracking-widest pointer-events-none">
                CAD_ENGINE_V2: {data?.format?.toUpperCase() || "READY"}
            </div>

            {/* Code Preview Modal */}
            {codePreview && (
                <div className="absolute inset-0 z-30 bg-black/90 flex items-center justify-center p-4">
                    <div className="bg-gray-900 border border-purple-500/50 rounded p-4 w-full max-w-2xl max-h-[80vh] flex flex-col shadow-[0_0_20px_rgba(168,85,247,0.2)]">
                        <div className="flex items-center justify-between mb-2">
                            <h4 className="text-purple-400 text-sm font-mono">Generated Code</h4>
                            <button
                                onClick={() => setCodePreview(null)}
                                className="text-gray-400 hover:text-white text-xs px-2 py-1"
                            >
                                CLOSE
                            </button>
                        </div>
                        <pre className="flex-1 bg-gray-950 border border-gray-700 rounded p-3 text-xs text-green-300 font-mono overflow-auto whitespace-pre-wrap leading-relaxed scrollbar-thin scrollbar-thumb-purple-500/30">
                            {codePreview.code || codePreview.raw_content}
                        </pre>
                        <div className="flex justify-end gap-2 mt-2">
                            <button
                                onClick={() => {
                                    navigator.clipboard.writeText(codePreview.code || codePreview.raw_content);
                                    alert("Code copied to clipboard!");
                                }}
                                className="bg-purple-600 hover:bg-purple-500 text-white text-xs px-3 py-1 rounded"
                            >
                                COPY
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

export default CadWindow;
