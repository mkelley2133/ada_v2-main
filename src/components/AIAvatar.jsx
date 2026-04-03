import React, { useState, useEffect, useRef } from 'react';
import { Mic, MicOff, Settings, X, Minus, Power, Video, VideoOff, Layout, Hand, Printer, Clock } from 'lucide-react';

const AI_AVATAR_STATES = {
    IDLE: {
        expression: 'neutral',
        mouthShape: 'closed',
        eyePosition: 'center',
        color: '#60a5fa'
    },
    LISTENING: {
        expression: 'attentive',
        mouthShape: 'slightly_open',
        eyePosition: 'focused',
        color: '#3b82f6'
    },
    THINKING: {
        expression: 'thoughtful',
        mouthShape: 'pursed',
        eyePosition: 'up_left',
        color: '#f59e0b'
    },
    SPEAKING: {
        expression: 'animated',
        mouthShape: 'talking',
        eyePosition: 'animated',
        color: '#10b981'
    },
    PROCESSING: {
        expression: 'focused',
        mouthShape: 'slightly_open',
        eyePosition: 'concentrated',
        color: '#8b5cf6'
    }
};

function AIAvatar({ state, isMuted, isConnected, size = 120 }) {
    const [currentExpression, setCurrentExpression] = useState(state.expression);
    const [mouthAnimation, setMouthAnimation] = useState(state.mouthShape);
    const [eyeBlink, setEyeBlink] = useState(false);

    // Auto-blink effect
    useEffect(() => {
        const blinkInterval = setInterval(() => {
            setEyeBlink(true);
            setTimeout(() => setEyeBlink(false), 150);
        }, 3000 + Math.random() * 2000); // Random blink between 3-5 seconds

        return () => clearInterval(blinkInterval);
    }, []);

    return (
        <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
            {/* Avatar Container */}
            <div className="relative">
                {/* Face Background */}
                <div 
                    className="absolute inset-0 rounded-full transition-all duration-300"
                    style={{ 
                        backgroundColor: state.color,
                        boxShadow: `0 4px 20px ${state.color}40`
                    }}
                />
                
                {/* Face */}
                <div className="absolute inset-2 flex items-center justify-center">
                    {/* Eyes */}
                    <div className="relative flex gap-4">
                        {/* Left Eye */}
                        <div className="relative">
                            <div 
                                className={`w-6 h-6 rounded-full bg-white transition-all duration-200 ${
                                    eyeBlink ? 'scale-y-0' : 'scale-y-100'
                                }`}
                                style={{
                                    boxShadow: '0 2px 4px rgba(0,0,0,0.3)',
                                    transform: state.eyePosition === 'animated' ? 'translate(2px, 0)' : 'none'
                                }}
                            >
                                {/* Pupil */}
                                <div 
                                    className={`w-3 h-3 rounded-full transition-all duration-100 ${
                                        eyeBlink ? 'opacity-0' : 'opacity-100'
                                    }`}
                                    style={{
                                        backgroundColor: '#1f2937',
                                        transform: state.eyePosition === 'up_left' ? 'translateX(-2px)' : 
                                               state.eyePosition === 'focused' ? 'translateX(0)' :
                                               state.eyePosition === 'animated' ? 'translateX(1px)' : 'none'
                                    }}
                                />
                            </div>
                        </div>
                        
                        {/* Right Eye */}
                        <div className="relative">
                            <div 
                                className={`w-6 h-6 rounded-full bg-white transition-all duration-200 ${
                                    eyeBlink ? 'scale-y-0' : 'scale-y-100'
                                }`}
                                style={{
                                    boxShadow: '0 2px 4px rgba(0,0,0,0.3)',
                                    transform: state.eyePosition === 'animated' ? 'translate(-2px, 0)' : 'none'
                                }}
                            >
                                {/* Pupil */}
                                <div 
                                    className={`w-3 h-3 rounded-full transition-all duration-100 ${
                                        eyeBlink ? 'opacity-0' : 'opacity-100'
                                    }`}
                                    style={{
                                        backgroundColor: '#1f2937',
                                        transform: state.eyePosition === 'up_left' ? 'translateX(-2px)' : 
                                               state.eyePosition === 'focused' ? 'translateX(0)' :
                                               state.eyePosition === 'animated' ? 'translateX(-1px)' : 'none'
                                    }}
                                />
                            </div>
                        </div>
                    </div>
                    
                    {/* Mouth */}
                    <div className="absolute bottom-8 left-1/2 right-1/2 flex justify-center">
                        <div 
                            className={`w-16 h-8 rounded-full transition-all duration-300 ${
                                mouthAnimation === 'talking' ? 'animate-pulse' : ''
                            }`}
                            style={{
                                backgroundColor: '#1f2937',
                                border: '2px solid #374151',
                                transform: `
                                    ${mouthAnimation === 'talking' ? 'scaleY(1.1)' : 'scaleY(1)'}
                                    ${mouthAnimation === 'slightly_open' ? 'translateY(-1px)' : ''}
                                    ${mouthAnimation === 'pursed' ? 'translateY(2px)' : ''}
                                    ${mouthAnimation === 'closed' ? 'translateY(3px)' : ''}
                                `
                            }}
                        >
                            {/* Mouth Opening */}
                            <div 
                                className={`w-12 h-1 rounded-full transition-all duration-200 ${
                                    mouthAnimation === 'talking' ? 'animate-bounce' : ''
                                }`}
                                style={{
                                    backgroundColor: '#000000',
                                    transform: mouthAnimation === 'talking' ? 'scaleX(1.2)' : 'scaleX(1)'
                                }}
                            />
                        </div>
                    </div>
                    
                    {/* Status Indicator */}
                    <div className="absolute -top-4 left-1/2 right-1/2 flex justify-center">
                        <div className={`px-2 py-1 rounded-full text-xs font-medium ${
                            isConnected ? 'bg-green-500' : 'bg-gray-500'
                        }`}>
                            <div className={`w-2 h-2 rounded-full ${
                                isConnected ? 'bg-green-400 animate-pulse' : 'bg-gray-400'
                            }`} />
                        </div>
                    </div>
                    
                    {/* Muted Indicator */}
                    {isMuted && (
                        <div className="absolute top-2 right-2">
                            <MicOff className="w-6 h-6 text-red-500" />
                        </div>
                    )}
                </div>
            </div>
            
            {/* CSS Animations */}
            <style jsx>{`
                @keyframes animate-pulse {
                    0%, 100% { opacity: 1; }
                    50% { opacity: 0.5; }
                }
                
                @keyframes animate-bounce {
                    0%, 100% { transform: translateY(0); }
                    50% { transform: translateY(-2px); }
                }
            `}</style>
        </div>
    );
}

export default AIAvatar;
