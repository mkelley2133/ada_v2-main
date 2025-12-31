import React from 'react';
import { Mic, MicOff, Settings, Power, Video, VideoOff, Hand, Lightbulb, Printer, Globe, Box } from 'lucide-react';

const ToolsModule = ({
    isConnected,
    isMuted,
    isVideoOn,
    isHandTrackingEnabled,
    showSettings,
    onTogglePower,
    onToggleMute,
    onToggleVideo,
    onToggleSettings,

    onToggleHand,
    onToggleKasa,
    showKasaWindow,
    onTogglePrinter,
    showPrinterWindow,
    onToggleCad,
    showCadWindow,
    onToggleBrowser,
    showBrowserWindow,
    activeDragElement,

    position,
    onMouseDown
}) => {
    return (
        <div
            id="tools"
            onMouseDown={onMouseDown}
            className={`absolute px-6 py-3 transition-all duration-200 
                        backdrop-blur-xl bg-black/40 border border-white/10 shadow-2xl rounded-full`}
            style={{
                left: position.x,
                top: position.y,
                transform: 'translate(-50%, -50%)',
                pointerEvents: 'auto'
            }}
        >
            <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-5 pointer-events-none mix-blend-overlay rounded-full"></div>

            <div className="flex justify-center gap-6 relative z-10">
                {/* Power Button */}
                <button
                    onClick={onTogglePower}
                    className={`p-4 rounded-full border-2 transition-all duration-500 hover:scale-110 shadow-lg ${
                        isConnected
                            ? 'border-green-500 bg-green-500/20 text-green-400 hover:bg-green-500/30 shadow-[0_0_25px_rgba(34,197,94,0.4)] animate-pulse'
                            : 'border-red-900 text-red-700 hover:border-red-500 hover:text-red-500 hover:bg-red-500/10 hover:shadow-[0_0_15px_rgba(239,68,68,0.3)]'
                        } `}
                >
                    <Power size={28} className={isConnected ? 'animate-spin' : ''} />
                </button>

                {/* Mute Button */}
                <button
                    onClick={onToggleMute}
                    disabled={!isConnected}
                    className={`p-4 rounded-full border-2 transition-all duration-500 hover:scale-110 shadow-lg ${
                        !isConnected
                            ? 'border-gray-800 text-gray-800 cursor-not-allowed opacity-50'
                            : isMuted
                                ? 'border-red-500 bg-red-500/20 text-red-400 hover:bg-red-500/30 shadow-[0_0_25px_rgba(239,68,68,0.4)]'
                                : 'border-green-500 bg-green-500/20 text-green-400 hover:bg-green-500/30 shadow-[0_0_25px_rgba(34,197,94,0.4)]'
                        } `}
                >
                    {isMuted ? <MicOff size={28} /> : <Mic size={28} />}
                </button>

                {/* Video Button */}
                <button
                    onClick={onToggleVideo}
                    className={`p-3 rounded-full border-2 transition-all duration-300 ${isVideoOn
                        ? 'border-purple-500 bg-purple-500/10 text-purple-500 hover:bg-purple-500/20 shadow-[0_0_15px_rgba(168,85,247,0.3)]'
                        : 'border-red-900 text-red-700 hover:border-red-500 hover:text-red-500'
                        } `}
                >
                    {isVideoOn ? <Video size={24} /> : <VideoOff size={24} />}
                </button>

                {/* Settings Button */}
                <button
                    onClick={onToggleSettings}
                    className={`p-3 rounded-full border-2 transition-all ${showSettings ? 'border-red-400 text-red-400 bg-red-900/20' : 'border-red-900 text-red-700 hover:border-red-500 hover:text-red-500'
                        } `}
                >
                    <Settings size={24} />
                </button>

                {/* Jarvis Gesture Control */}
                <button
                    onClick={onToggleHand}
                    className={`p-4 rounded-full border-2 transition-all duration-500 hover:scale-110 shadow-lg ${isHandTrackingEnabled
                        ? 'border-blue-500 bg-blue-500/20 text-blue-400 hover:bg-blue-500/30 shadow-[0_0_25px_rgba(59,130,246,0.4)] animate-pulse'
                        : 'border-red-900 text-red-700 hover:border-red-500 hover:text-red-500 hover:bg-red-500/10 hover:shadow-[0_0_15px_rgba(239,68,68,0.3)]'
                        } `}
                >
                    <Hand size={28} />
                </button>

                {/* Kasa Light Control */}
                <button
                    onClick={onToggleKasa}
                    className={`p-3 rounded-full border-2 transition-all duration-300 ${showKasaWindow
                        ? 'border-yellow-300 bg-yellow-300/10 text-yellow-300 hover:bg-yellow-300/20 shadow-[0_0_15px_rgba(253,224,71,0.3)]'
                        : 'border-red-900 text-red-700 hover:border-red-500 hover:text-red-500'
                        } `}
                >
                    <Lightbulb size={24} />
                </button>

                {/* 3D Printer Control */}
                <button
                    onClick={onTogglePrinter}
                    className={`p-3 rounded-full border-2 transition-all duration-300 ${showPrinterWindow
                        ? 'border-green-400 bg-green-400/10 text-green-400 hover:bg-green-400/20'
                        : 'border-red-900 text-red-700 hover:border-green-500 hover:text-green-500'
                        } `}
                >
                    <Printer size={24} />
                </button>

                {/* CAD Agent Toggle */}
                <button
                    onClick={onToggleCad}
                    className={`p-3 rounded-full border-2 transition-all duration-300 ${showCadWindow
                        ? 'border-red-400 bg-red-400/10 text-red-400 hover:bg-red-400/20 shadow-[0_0_15px_rgba(239,68,68,0.3)]'
                        : 'border-red-900 text-red-700 hover:border-red-500 hover:text-red-500'
                        } `}
                >
                    <Box size={24} />
                </button>

                {/* Web Agent Toggle */}
                <button
                    onClick={onToggleBrowser}
                    className={`p-3 rounded-full border-2 transition-all duration-300 ${showBrowserWindow
                        ? 'border-blue-400 bg-blue-400/10 text-blue-400 hover:bg-blue-400/20 shadow-[0_0_15px_rgba(96,165,250,0.3)]'
                        : 'border-red-900 text-red-700 hover:border-blue-500 hover:text-blue-500'
                        } `}
                >
                    <Globe size={24} />
                </button>
            </div>
        </div>
    );
};

export default ToolsModule;
