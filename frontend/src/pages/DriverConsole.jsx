import React, { useState, useEffect, useRef } from 'react';
import { AlertTriangle, Navigation, Mic, MicOff, Volume2, MessageCircle, X, Send, Bot, Shield, Zap, Heart, Users, ChevronRight, Check, Bell } from 'lucide-react';
import clsx from 'clsx';

const BEACON_URL = 'http://localhost:8004';
const COPILOT_URL = 'http://localhost:8014';

const NUDGE_TYPE_CONFIG = {
    accessibility: { icon: '🦽', color: '#3b82f6', label: 'Accessibility' },
    courtesy: { icon: '😊', color: '#10b981', label: 'Courtesy' },
    safety: { icon: '🛡️', color: '#ef4444', label: 'Safety' },
    de_escalation: { icon: '💬', color: '#f59e0b', label: 'De-escalation' },
    crowding: { icon: '🚌', color: '#8b5cf6', label: 'Crowding' },
    positive: { icon: '⭐', color: '#10b981', label: 'Positive' }
};

export default function DriverConsole() {
    // Nudge state
    const [activeNudge, setActiveNudge] = useState(null);
    const [nudgeHistory, setNudgeHistory] = useState([]);
    const [wsConnected, setWsConnected] = useState(false);

    // Voice CoPilot state
    const [copilotOpen, setCopilotOpen] = useState(false);
    const [isListening, setIsListening] = useState(false);
    const [isProcessing, setIsProcessing] = useState(false);
    const [transcript, setTranscript] = useState('');
    const [messages, setMessages] = useState([
        { role: 'copilot', text: "Hello! I'm CoPilot, your driving assistant. Say 'Hey Civic' or click the mic to start." }
    ]);
    const [inputText, setInputText] = useState('');

    // Vehicle context (simulated)
    const [vehicleContext, setVehicleContext] = useState({
        speed: 32,
        nextStop: 'Jayanagar 4th Block',
        distanceToStop: 180,
        passengerCount: 42,
        capacity: 60,
        cognitiveLoad: 'low'
    });

    const messagesEndRef = useRef(null);
    const wsRef = useRef(null);
    const recognitionRef = useRef(null);

    // WebSocket connection to Beacon Engine
    useEffect(() => {
        const connectWS = () => {
            const ws = new WebSocket('ws://localhost:8004/ws/nudges');

            ws.onopen = () => {
                setWsConnected(true);
                console.log('Connected to Beacon Engine v2.0');
            };

            ws.onmessage = (event) => {
                const data = JSON.parse(event.data);

                if (data.type === 'nudge') {
                    const nudge = data.data;
                    setActiveNudge(nudge);
                    setNudgeHistory(prev => [nudge, ...prev].slice(0, 10));

                    // Play audio notification
                    playNudgeAudio(nudge);
                }
            };

            ws.onclose = () => {
                setWsConnected(false);
                setTimeout(connectWS, 3000);
            };

            wsRef.current = ws;
        };

        connectWS();
        return () => wsRef.current?.close();
    }, []);

    // Speech recognition setup
    useEffect(() => {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (SpeechRecognition) {
            recognitionRef.current = new SpeechRecognition();
            recognitionRef.current.continuous = false;
            recognitionRef.current.interimResults = true;
            recognitionRef.current.lang = 'en-IN';

            recognitionRef.current.onresult = (event) => {
                const current = event.resultIndex;
                const result = event.results[current];
                setTranscript(result[0].transcript);

                if (result.isFinal) {
                    handleVoiceCommand(result[0].transcript);
                }
            };

            recognitionRef.current.onend = () => setIsListening(false);
            recognitionRef.current.onerror = () => setIsListening(false);
        }
    }, []);

    // Scroll to bottom of messages
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages]);

    // List of stops to cycle through
    const STOPS = [
        'Jayanagar 4th Block',
        'Majestic Bus Stand',
        'Koramangala',
        'BTM Layout',
        'Silk Board Junction',
        'Electronic City',
        'Whitefield',
        'Indiranagar'
    ];
    const stopIndexRef = useRef(0);

    // Update speed and distance simulation - CYCLE STOPS when distance reaches 0
    useEffect(() => {
        const interval = setInterval(() => {
            setVehicleContext(prev => {
                let newDistance = prev.distanceToStop - Math.floor(Math.random() * 20 + 10);
                let newStop = prev.nextStop;

                // When we reach a stop, move to next stop
                if (newDistance <= 0) {
                    stopIndexRef.current = (stopIndexRef.current + 1) % STOPS.length;
                    newStop = STOPS[stopIndexRef.current];
                    newDistance = Math.floor(Math.random() * 300 + 200); // 200-500m to next stop
                }

                return {
                    ...prev,
                    speed: Math.max(15, Math.min(55, prev.speed + (Math.random() - 0.5) * 15)),
                    distanceToStop: Math.max(0, newDistance),
                    nextStop: newStop,
                    passengerCount: Math.max(10, Math.min(55, prev.passengerCount + Math.floor((Math.random() - 0.5) * 5)))
                };
            });
        }, 1500);
        return () => clearInterval(interval);
    }, []);

    // Track audio for cancellation - use state to force re-renders
    const audioTimeoutRef = useRef(null);
    const audioPlayCountRef = useRef(0);
    const isAudioActiveRef = useRef(false);

    const stopAllAudio = () => {
        console.log('STOPPING ALL AUDIO');
        isAudioActiveRef.current = false;
        audioPlayCountRef.current = 99; // Prevent any more plays

        // Cancel any pending timeout
        if (audioTimeoutRef.current) {
            clearTimeout(audioTimeoutRef.current);
            audioTimeoutRef.current = null;
        }

        // Stop speech synthesis completely
        if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel();
            // Force clear the queue
            window.speechSynthesis.pause();
            window.speechSynthesis.resume();
            window.speechSynthesis.cancel();
        }
    };

    const playNudgeAudio = (nudge) => {
        if (!('speechSynthesis' in window) || !nudge?.audio_message) return;

        // Stop any existing audio first
        stopAllAudio();

        // Reset counters
        audioPlayCountRef.current = 0;
        isAudioActiveRef.current = true;

        const playOnce = () => {
            // Check if we should still play
            if (!isAudioActiveRef.current || audioPlayCountRef.current >= 2) {
                console.log('Audio stopped - count:', audioPlayCountRef.current);
                return;
            }

            audioPlayCountRef.current += 1;
            console.log('Playing audio, count:', audioPlayCountRef.current);

            const utterance = new SpeechSynthesisUtterance(nudge.audio_message);
            utterance.rate = 0.9;
            utterance.pitch = 1.0;

            // Only schedule second play after first
            if (audioPlayCountRef.current === 1) {
                utterance.onend = () => {
                    if (isAudioActiveRef.current && audioPlayCountRef.current < 2) {
                        audioTimeoutRef.current = setTimeout(() => {
                            if (isAudioActiveRef.current) {
                                playOnce();
                            }
                        }, 2000);
                    }
                };
            }

            window.speechSynthesis.speak(utterance);
        };

        playOnce();
    };

    const acknowledgeNudge = async () => {
        if (!activeNudge) return;

        // STOP the audio immediately using our stopAllAudio function
        stopAllAudio();

        try {
            await fetch(`${BEACON_URL}/beacon/nudges/${activeNudge.nudge_id}/acknowledge`, {
                method: 'POST'
            });

            // Send acknowledgement via WebSocket
            if (wsRef.current?.readyState === WebSocket.OPEN) {
                wsRef.current.send(JSON.stringify({
                    type: 'acknowledge',
                    nudge_id: activeNudge.nudge_id
                }));
            }

            setActiveNudge(null);
        } catch (err) {
            console.error('Failed to acknowledge nudge:', err);
        }
    };

    const triggerDemoNudge = async (type) => {
        // Create immediate local nudge for instant feedback
        const typeToNudge = {
            'wheelchair_prediction': {
                nudge_type: 'accessibility',
                audio_message: 'Attention driver. A wheelchair passenger is likely at the next stop. Please deploy the ramp safely.',
                visual_message: '🦽 Wheelchair user expected at ' + vehicleContext.nextStop + '. Please prepare ramp deployment.',
                trigger_reason: 'Wheelchair user predicted'
            },
            'crowding': {
                nudge_type: 'crowding',
                audio_message: 'Bus is getting crowded. Please announce that passengers should move to the rear.',
                visual_message: '🚌 Bus is crowded. Please announce boarding rules and manage space.',
                trigger_reason: 'High passenger density'
            },
            'hotspot_entry': {
                nudge_type: 'courtesy',
                audio_message: 'You are entering a high traffic zone. Please announce stops clearly and greet passengers warmly.',
                visual_message: '😊 Approaching busy area. A friendly greeting makes every journey better!',
                trigger_reason: 'Entering complaint hotspot'
            },
            'complaint_density': {
                nudge_type: 'de_escalation',
                audio_message: 'This route has recent complaints. If a passenger seems upset, try saying: I understand your frustration.',
                visual_message: '💬 High complaint area. Consider: "I understand your concern. How can I help?"',
                trigger_reason: 'High complaint density zone'
            }
        };

        const nudgeConfig = typeToNudge[type] || typeToNudge['wheelchair_prediction'];

        const localNudge = {
            nudge_id: 'demo-' + Date.now(),
            vehicle_id: 'KA-01-F-1234',
            nudge_type: nudgeConfig.nudge_type,
            priority: 'high',
            visual_message: nudgeConfig.visual_message,
            audio_message: nudgeConfig.audio_message,
            trigger_reason: nudgeConfig.trigger_reason,
            coaching_tip: 'This improves your empathy score!'
        };

        // Set active nudge immediately 
        setActiveNudge(localNudge);
        setNudgeHistory(prev => [localNudge, ...prev].slice(0, 10));

        // Play audio immediately
        playNudgeAudio(localNudge);

        // Also call API (for backend logging)
        try {
            await fetch(`${BEACON_URL}/beacon/quick-trigger?vehicle_id=KA-01-F-1234&trigger_type=${type}`, {
                method: 'POST'
            });
        } catch (err) {
            console.log('API call optional, local nudge shown');
        }
    };

    const toggleListening = () => {
        if (isListening) {
            recognitionRef.current?.stop();
        } else {
            setTranscript('');
            try {
                recognitionRef.current?.start();
                setIsListening(true);
            } catch (err) {
                console.error('Failed to start recognition:', err);
            }
        }
    };

    const handleVoiceCommand = async (text) => {
        setIsProcessing(true);
        setMessages(prev => [...prev, { role: 'driver', text }]);

        try {
            const res = await fetch(`${COPILOT_URL}/copilot/voice`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text, driver_id: 'DRV001' })
            });

            const data = await res.json();

            setMessages(prev => [...prev, {
                role: 'copilot',
                text: data.response_text,
                intent: data.intent,
                suggestions: data.suggestions
            }]);

            if ('speechSynthesis' in window) {
                const utterance = new SpeechSynthesisUtterance(data.response_text);
                window.speechSynthesis.speak(utterance);
            }
        } catch (err) {
            setMessages(prev => [...prev, {
                role: 'copilot',
                text: "CoPilot service unavailable. Please check if it's running on port 8014."
            }]);
        }

        setIsProcessing(false);
        setTranscript('');
    };

    const handleTextSubmit = (e) => {
        e.preventDefault();
        if (inputText.trim()) {
            handleVoiceCommand(inputText.trim());
            setInputText('');
        }
    };

    const config = activeNudge ? NUDGE_TYPE_CONFIG[activeNudge.nudge_type] || NUDGE_TYPE_CONFIG.courtesy : null;

    return (
        <div className="h-[85vh] flex flex-col gap-4 relative">
            {/* Header */}
            <header className="flex justify-between items-center">
                <div>
                    <h2 className="text-3xl font-display font-bold text-white mb-1">Driver Pilot Console</h2>
                    <div className="flex items-center gap-4 text-sm">
                        <span className="text-gray-400">Vehicle: KA-01-F-1234</span>
                        <span className={clsx(
                            "flex items-center gap-1 px-2 py-0.5 rounded-full text-xs",
                            wsConnected ? "bg-green-500/20 text-green-400" : "bg-red-500/20 text-red-400"
                        )}>
                            <span className={clsx("w-2 h-2 rounded-full", wsConnected ? "bg-green-400" : "bg-red-400")} />
                            Beacon {wsConnected ? 'Connected' : 'Offline'}
                        </span>
                    </div>
                </div>

                <button
                    onClick={() => setCopilotOpen(!copilotOpen)}
                    className={clsx(
                        "flex items-center gap-2 px-4 py-3 rounded-xl font-semibold transition-all",
                        copilotOpen
                            ? "bg-blue-600 text-white"
                            : "bg-blue-500/20 text-blue-400 hover:bg-blue-500/30"
                    )}
                >
                    <Bot size={20} />
                    Voice CoPilot
                    {copilotOpen && <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />}
                </button>
            </header>

            <div className="grid grid-cols-3 gap-4 flex-1">
                {/* Main Navigation Area */}
                <div className="col-span-2 glass-panel relative overflow-hidden bg-gray-900 border-civil-500/30 border-2 rounded-2xl">
                    <div className="absolute inset-0 opacity-20 bg-[linear-gradient(to_right,#80808012_1px,transparent_1px),linear-gradient(to_bottom,#80808012_1px,transparent_1px)] bg-[size:24px_24px]" />

                    {/* Speed Display */}
                    <div className="absolute top-4 right-4 bg-black/60 px-6 py-3 rounded-2xl border border-white/10">
                        <div className="font-mono text-4xl text-green-400 font-bold">
                            {Math.round(vehicleContext.speed)}
                            <span className="text-lg ml-1">km/h</span>
                        </div>
                    </div>

                    {/* Safety Status */}
                    <div className="absolute top-4 left-4 flex flex-col gap-2">
                        <div className={clsx(
                            "flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium",
                            vehicleContext.speed <= 40 ? "bg-green-500/20 text-green-400" : "bg-red-500/20 text-red-400"
                        )}>
                            <Shield size={14} />
                            {vehicleContext.speed <= 40 ? 'Safe for Nudge' : 'Speed Too High'}
                        </div>
                        <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-gray-800 text-xs text-gray-400">
                            <Users size={14} />
                            {vehicleContext.passengerCount}/{vehicleContext.capacity} passengers
                        </div>
                    </div>

                    {/* Navigation */}
                    <div className="flex flex-col items-center justify-center h-full">
                        <Navigation size={64} className="text-civil-500 animate-pulse mb-4" />
                        <p className="text-gray-400 text-lg">Next: {vehicleContext.nextStop}</p>
                        <p className="text-gray-500 text-sm">{Math.round(vehicleContext.distanceToStop)}m away</p>
                    </div>

                    {/* Demo Trigger Buttons */}
                    <div className="absolute bottom-4 left-4 right-4">
                        <p className="text-xs text-gray-500 mb-2">Demo Triggers:</p>
                        <div className="flex gap-2 flex-wrap">
                            {Object.entries(NUDGE_TYPE_CONFIG).slice(0, 4).map(([type, cfg]) => (
                                <button
                                    key={type}
                                    onClick={() => triggerDemoNudge(type === 'accessibility' ? 'wheelchair_prediction' :
                                        type === 'crowding' ? 'crowding' :
                                            type === 'de_escalation' ? 'complaint_density' : 'hotspot_entry')}
                                    className="px-3 py-1.5 bg-gray-800 hover:bg-gray-700 rounded-lg text-xs flex items-center gap-1 transition-colors"
                                >
                                    <span>{cfg.icon}</span>
                                    {cfg.label}
                                </button>
                            ))}
                        </div>
                    </div>
                </div>

                {/* Right Panel */}
                <div className="flex flex-col gap-4">
                    {/* Active Nudge Card */}
                    <div className={clsx(
                        "p-5 rounded-2xl border-l-4 transition-all duration-500 transform min-h-[180px]",
                        activeNudge ? "opacity-100 translate-y-0" : "opacity-60",
                        config ? `border-[${config.color}]` : "border-gray-600",
                        activeNudge?.priority === 'high' ? "bg-red-500/10 border-red-500" :
                            activeNudge ? "bg-blue-500/10 border-blue-500" : "bg-gray-800/50 border-gray-600"
                    )}>
                        {activeNudge ? (
                            <>
                                <div className="flex items-center justify-between mb-3">
                                    <div className="flex items-center gap-2">
                                        <span className="text-2xl">{config?.icon}</span>
                                        <span className="font-bold uppercase tracking-wider text-sm" style={{ color: config?.color }}>
                                            {config?.label} Nudge
                                        </span>
                                    </div>
                                    {activeNudge.priority === 'high' && (
                                        <span className="px-2 py-0.5 bg-red-500 text-white text-xs rounded font-bold animate-pulse">
                                            HIGH PRIORITY
                                        </span>
                                    )}
                                </div>

                                <p className="text-xl font-bold text-white mb-3">{activeNudge.visual_message}</p>

                                {activeNudge.coaching_tip && (
                                    <p className="text-sm text-gray-400 mb-3">{activeNudge.coaching_tip}</p>
                                )}

                                <button
                                    onClick={acknowledgeNudge}
                                    className="w-full py-3 bg-green-600 hover:bg-green-500 text-white rounded-xl font-bold flex items-center justify-center gap-2 transition-colors"
                                >
                                    <Check size={20} />
                                    Acknowledge
                                </button>
                            </>
                        ) : (
                            <div className="flex flex-col items-center justify-center h-full text-gray-500">
                                <Bell size={32} className="mb-2 opacity-50" />
                                <p>No Active Nudges</p>
                                <p className="text-xs">Beacon Engine is monitoring...</p>
                            </div>
                        )}
                    </div>

                    {/* Cognitive Load Monitor */}
                    <div className="glass-panel p-4 rounded-2xl flex-1">
                        <h4 className="text-gray-400 text-sm mb-3 flex items-center gap-2">
                            <Zap size={14} />
                            COGNITIVE LOAD
                        </h4>
                        <div className="flex items-end gap-2 h-20 justify-center mb-2">
                            {[40, 60, 30, 50, 70].map((h, i) => (
                                <div
                                    key={i}
                                    className={clsx(
                                        "w-4 rounded-t transition-all duration-500",
                                        h > 60 ? "bg-yellow-500/70" : "bg-green-500/50",
                                        i === 4 && "animate-pulse bg-civil-500"
                                    )}
                                    style={{ height: `${h}%` }}
                                />
                            ))}
                        </div>
                        <p className="text-center text-sm text-green-400 font-medium">Load: LOW</p>
                    </div>

                    {/* Recent Nudges */}
                    <div className="glass-panel p-4 rounded-2xl">
                        <h4 className="text-gray-400 text-sm mb-3">RECENT NUDGES</h4>
                        {nudgeHistory.length === 0 ? (
                            <p className="text-xs text-gray-600">No nudges yet</p>
                        ) : (
                            <div className="space-y-2 max-h-32 overflow-y-auto">
                                {nudgeHistory.slice(0, 4).map((nudge, i) => {
                                    const cfg = NUDGE_TYPE_CONFIG[nudge.nudge_type];
                                    return (
                                        <div key={i} className="flex items-center gap-2 text-xs text-gray-400">
                                            <span>{cfg?.icon}</span>
                                            <span className="truncate flex-1">{nudge.trigger_reason}</span>
                                            <Check size={12} className="text-green-400" />
                                        </div>
                                    );
                                })}
                            </div>
                        )}
                    </div>
                </div>
            </div>

            {/* Voice CoPilot Panel */}
            {copilotOpen && (
                <div className="absolute bottom-0 right-0 w-96 h-[500px] bg-gray-900 border border-gray-700 rounded-2xl shadow-2xl flex flex-col overflow-hidden z-50">
                    <div className="flex items-center justify-between p-4 border-b border-gray-700 bg-gray-800">
                        <div className="flex items-center gap-2">
                            <Bot className="text-blue-400" size={24} />
                            <span className="font-semibold">Voice CoPilot</span>
                        </div>
                        <button onClick={() => setCopilotOpen(false)} className="text-gray-400 hover:text-white">
                            <X size={20} />
                        </button>
                    </div>

                    <div className="flex-1 overflow-y-auto p-4 space-y-4">
                        {messages.map((msg, idx) => (
                            <div key={idx} className={clsx("flex", msg.role === 'driver' ? "justify-end" : "justify-start")}>
                                <div className={clsx(
                                    "max-w-[80%] p-3 rounded-xl",
                                    msg.role === 'driver' ? "bg-blue-600" : "bg-gray-700"
                                )}>
                                    <p>{msg.text}</p>
                                    {msg.suggestions?.length > 0 && (
                                        <div className="mt-2 flex flex-wrap gap-1">
                                            {msg.suggestions.map((sug, i) => (
                                                <span key={i} className="text-xs px-2 py-1 bg-blue-500/20 rounded">{sug}</span>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            </div>
                        ))}
                        {isProcessing && (
                            <div className="flex justify-start">
                                <div className="bg-gray-700 p-3 rounded-xl flex gap-1">
                                    {[0, 150, 300].map(delay => (
                                        <span key={delay} className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: `${delay}ms` }} />
                                    ))}
                                </div>
                            </div>
                        )}
                        <div ref={messagesEndRef} />
                    </div>

                    {(isListening || transcript) && (
                        <div className="px-4 py-2 bg-blue-500/10 border-t border-blue-500/20">
                            <p className="text-sm text-blue-400"><Mic size={14} className="inline mr-1" />{transcript || "Listening..."}</p>
                        </div>
                    )}

                    <div className="p-4 border-t border-gray-700 bg-gray-800">
                        <form onSubmit={handleTextSubmit} className="flex gap-2">
                            <button
                                type="button"
                                onClick={toggleListening}
                                className={clsx(
                                    "p-3 rounded-xl transition-all",
                                    isListening ? "bg-red-500 text-white animate-pulse" : "bg-gray-700 text-gray-300 hover:bg-gray-600"
                                )}
                            >
                                {isListening ? <MicOff size={20} /> : <Mic size={20} />}
                            </button>
                            <input
                                type="text"
                                value={inputText}
                                onChange={(e) => setInputText(e.target.value)}
                                placeholder="Type or speak..."
                                className="flex-1 bg-gray-700 rounded-xl px-4 py-2 text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500"
                            />
                            <button
                                type="submit"
                                disabled={!inputText.trim()}
                                className="p-3 bg-blue-600 text-white rounded-xl hover:bg-blue-500 disabled:opacity-50"
                            >
                                <Send size={20} />
                            </button>
                        </form>
                        <p className="text-xs text-gray-500 mt-2 text-center">
                            Try: "Deploy ramp" • "What's my next stop?" • "Am I on schedule?"
                        </p>
                    </div>
                </div>
            )}
        </div>
    );
}
