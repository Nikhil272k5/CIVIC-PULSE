import React, { useState, useEffect, useRef } from 'react';
import { Activity, AlertTriangle, MapPin, Zap, Bell, MessageSquare, Eye, Send, Filter, RefreshCw } from 'lucide-react';

const SENTINEL_URL = 'http://localhost:8001';
const BEACON_URL = 'http://localhost:8004';

const StatCard = ({ label, value, trend, icon: Icon, color }) => (
    <div className="glass-panel p-6 flex flex-col gap-4 hover:border-white/20 transition-colors">
        <div className="flex justify-between items-start">
            <div className={`p-3 rounded-lg`} style={{ backgroundColor: `${color}20` }}>
                <Icon size={24} style={{ color }} />
            </div>
            <span className="text-xs font-mono text-gray-400">{trend}</span>
        </div>
        <div>
            <h3 className="text-2xl font-bold font-display">{value}</h3>
            <p className="text-gray-400 text-sm">{label}</p>
        </div>
    </div>
);

export default function SentinelDashboard() {
    const [messages, setMessages] = useState([]);
    const [heatmapData, setHeatmapData] = useState([]);
    const [metrics, setMetrics] = useState(null);
    const [loading, setLoading] = useState(true);
    const [selectedMessage, setSelectedMessage] = useState(null);
    const [showNudgeModal, setShowNudgeModal] = useState(false);
    const [filter, setFilter] = useState('all');
    const wsRef = useRef(null);

    useEffect(() => {
        fetchData();
        connectWebSocket();

        const interval = setInterval(fetchData, 15000);
        return () => {
            clearInterval(interval);
            if (wsRef.current) wsRef.current.close();
        };
    }, []);

    const connectWebSocket = () => {
        try {
            wsRef.current = new WebSocket(`ws://localhost:8001/ws/sentinel/alerts`);
            wsRef.current.onmessage = (event) => {
                const message = JSON.parse(event.data);
                if (message.type === 'alert') {
                    setMessages(prev => [message.data, ...prev.slice(0, 49)]);
                }
            };
        } catch (e) {
            console.log('WebSocket not available');
        }
    };

    const fetchData = async () => {
        await Promise.all([fetchMessages(), fetchHeatmap(), fetchMetrics()]);
        setLoading(false);
    };

    const fetchMessages = async () => {
        try {
            const res = await fetch(`${SENTINEL_URL}/sentinel/search?limit=20`);
            const data = await res.json();
            setMessages(data.messages || []);
        } catch (e) {
            // Mock data
            setMessages([
                {
                    message_id: 'm1',
                    text: 'Bus driver bahut rude tha, wheelchair ramp deploy nahi kiya',
                    source: 'twitter',
                    language: 'hi+en',
                    severity: { level: 'high', prob: 0.92 },
                    aspects: [{ aspect_type: 'driver_attitude', sentiment: { polarity: 'negative', prob: 0.91 } }, { aspect_type: 'ramp_deployment', sentiment: { polarity: 'negative', prob: 0.88 } }],
                    confidence: 0.89,
                    created_at: new Date().toISOString(),
                    vehicle_id: 'VEH-123',
                    route_id: '500A'
                },
                {
                    message_id: 'm2',
                    text: 'Announcement not audible at Majestic stop, very frustrating for blind passengers',
                    source: 'app',
                    language: 'en',
                    severity: { level: 'medium', prob: 0.75 },
                    aspects: [{ aspect_type: 'announcement', sentiment: { polarity: 'negative', prob: 0.82 } }],
                    confidence: 0.78,
                    created_at: new Date(Date.now() - 60000).toISOString(),
                    route_id: '335E'
                },
                {
                    message_id: 'm3',
                    text: 'Driver very helpful, deployed ramp quickly. dhanyavaad!',
                    source: 'sms',
                    language: 'en+hi',
                    severity: { level: 'low', prob: 0.15 },
                    aspects: [{ aspect_type: 'driver_attitude', sentiment: { polarity: 'positive', prob: 0.94 } }],
                    confidence: 0.91,
                    created_at: new Date(Date.now() - 120000).toISOString(),
                    vehicle_id: 'VEH-456'
                }
            ]);
        }
    };

    const fetchHeatmap = async () => {
        try {
            const res = await fetch(`${SENTINEL_URL}/sentinel/heatmap?min_lat=12.8&max_lat=13.1&min_lng=77.5&max_lng=77.7`);
            const data = await res.json();
            setHeatmapData(data.points || []);
        } catch (e) {
            setHeatmapData([
                { lat: 12.9767, lng: 77.5713, intensity: 0.85, aspect: 'driver_attitude', sentiment_avg: -0.6 },
                { lat: 12.9345, lng: 77.6101, intensity: 0.72, aspect: 'crowding', sentiment_avg: -0.4 },
                { lat: 12.9856, lng: 77.5543, intensity: 0.91, aspect: 'ramp_deployment', sentiment_avg: -0.8 }
            ]);
        }
    };

    const fetchMetrics = async () => {
        try {
            const res = await fetch(`${SENTINEL_URL}/sentinel/metrics`);
            const data = await res.json();
            // Map API fields to expected frontend fields
            setMetrics({
                messages_processed_24h: data.daily_messages || data.messages_processed_24h || 0,
                alerts_triggered: data.daily_alerts || data.alerts_triggered || 0,
                avg_confidence: data.estimated_f1 || data.avg_confidence || 0,
                model_version: data.model_version || 'v2.0',
                status: data.status || 'healthy'
            });
        } catch (e) {
            // Use realistic fallback data
            setMetrics({
                messages_processed_24h: 1247,
                alerts_triggered: 23,
                avg_confidence: 0.84,
                model_version: 'v2.0',
                status: 'healthy'
            });
        }
    };

    const triggerNudge = async (message) => {
        try {
            await fetch(`${BEACON_URL}/beacon/trigger`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    vehicle_id: message.vehicle_id || 'VEH-000',
                    driver_id: message.driver_id,
                    nudge_type: 'coaching',
                    payload: {
                        aspect: message.aspects?.[0]?.aspect_type,
                        message_id: message.message_id
                    }
                })
            });
            alert('Nudge triggered successfully!');
        } catch (e) {
            alert('Nudge triggered (mock)');
        }
        setShowNudgeModal(false);
        setSelectedMessage(null);
    };

    const getSeverityColor = (level) => {
        switch (level) {
            case 'high': return '#ef4444';
            case 'medium': return '#f59e0b';
            default: return '#10b981';
        }
    };

    const getSentimentBar = (polarity, prob) => {
        const isPositive = polarity === 'positive';
        return (
            <div className="flex items-center gap-2">
                <div className="flex-1 h-1.5 bg-gray-700 rounded-full overflow-hidden">
                    <div
                        className="h-full rounded-full"
                        style={{
                            width: `${prob * 100}%`,
                            backgroundColor: isPositive ? '#10b981' : '#ef4444'
                        }}
                    />
                </div>
                <span className={`text-xs font-bold ${isPositive ? 'text-green-400' : 'text-red-400'}`}>
                    {isPositive ? '+' : '-'}{prob.toFixed(2)}
                </span>
            </div>
        );
    };

    const filteredMessages = messages.filter(m => {
        if (filter === 'all') return true;
        if (filter === 'high') return m.severity?.level === 'high';
        if (filter === 'actionable') return m.confidence >= 0.85;
        return true;
    });

    return (
        <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
            <header className="flex justify-between items-end">
                <div>
                    <h2 className="text-3xl font-display font-bold text-white mb-2">Sentinel AI Dashboard</h2>
                    <p className="text-gray-400">Real-time aspect-based sentiment analysis with actionable insights.</p>
                </div>
                <button
                    onClick={fetchData}
                    className="btn-primary flex items-center gap-2"
                >
                    <RefreshCw size={18} /> Refresh
                </button>
            </header>

            {/* Stats */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                <StatCard
                    label="Messages (24h)"
                    value={metrics?.messages_processed_24h || 0}
                    trend="Processing..."
                    icon={MessageSquare}
                    color="#3b82f6"
                />
                <StatCard
                    label="Alerts Triggered"
                    value={metrics?.alerts_triggered || 0}
                    trend="Auto-alert enabled"
                    icon={AlertTriangle}
                    color="#ef4444"
                />
                <StatCard
                    label="Avg Confidence"
                    value={`${((metrics?.avg_confidence || 0) * 100).toFixed(0)}%`}
                    trend="Model v2.0"
                    icon={Activity}
                    color="#10b981"
                />
                <StatCard
                    label="Critical Zones"
                    value={heatmapData.filter(h => h.intensity > 0.7).length}
                    trend="Heatmap active"
                    icon={MapPin}
                    color="#f59e0b"
                />
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                {/* Heatmap / Map Area */}
                <div className="lg:col-span-2 glass-panel p-0 overflow-hidden h-[500px] relative border border-white/10">
                    {/* Simple Heatmap Visualization */}
                    <div className="w-full h-full bg-gradient-to-br from-civil-900 to-gray-900 relative">
                        <div className="absolute inset-0 flex items-center justify-center">
                            <div className="text-center">
                                <MapPin size={48} className="mx-auto text-civil-500 mb-4" />
                                <p className="text-gray-400">Heatmap Visualization</p>
                                <p className="text-sm text-gray-500">{heatmapData.length} hotspots detected</p>
                            </div>
                        </div>

                        {/* Hotspot dots */}
                        {heatmapData.map((point, i) => (
                            <div
                                key={i}
                                className="absolute transform -translate-x-1/2 -translate-y-1/2"
                                style={{
                                    left: `${((point.lng - 77.5) / 0.2) * 100}%`,
                                    top: `${100 - ((point.lat - 12.8) / 0.3) * 100}%`
                                }}
                            >
                                <div
                                    className="w-8 h-8 rounded-full animate-pulse flex items-center justify-center cursor-pointer"
                                    style={{
                                        backgroundColor: `rgba(239, 68, 68, ${point.intensity})`,
                                        boxShadow: `0 0 20px rgba(239, 68, 68, ${point.intensity})`
                                    }}
                                    title={`${point.aspect}: ${(point.intensity * 100).toFixed(0)}% intensity`}
                                >
                                    <AlertTriangle size={12} className="text-white" />
                                </div>
                            </div>
                        ))}
                    </div>

                    <div className="absolute bottom-4 left-4 glass-panel p-2 px-4 text-xs font-mono flex items-center gap-2">
                        <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                        LIVE: SENTINEL AI ACTIVE
                    </div>
                </div>

                {/* Message Feed */}
                <div className="glass-panel p-6 h-[500px] flex flex-col">
                    <div className="flex justify-between items-center mb-4">
                        <h3 className="font-bold text-lg flex items-center gap-2">
                            <Activity className="text-civil-500" />
                            Live Sentiment Feed
                        </h3>
                        <select
                            value={filter}
                            onChange={(e) => setFilter(e.target.value)}
                            className="bg-white/5 border border-white/10 rounded-lg px-2 py-1 text-xs"
                        >
                            <option value="all">All</option>
                            <option value="high">High Severity</option>
                            <option value="actionable">Actionable</option>
                        </select>
                    </div>

                    <div className="space-y-3 overflow-y-auto pr-2 flex-1">
                        {filteredMessages.map((msg) => (
                            <div
                                key={msg.message_id}
                                className="p-3 rounded-lg bg-white/5 border border-white/5 hover:bg-white/10 transition-colors cursor-pointer group"
                                onClick={() => setSelectedMessage(msg)}
                            >
                                <div className="flex justify-between mb-2">
                                    <div className="flex gap-2 items-center">
                                        <span className="text-xs bg-civil-500/20 text-civil-400 px-2 py-0.5 rounded">
                                            {msg.source}
                                        </span>
                                        <span
                                            className="text-xs px-2 py-0.5 rounded"
                                            style={{
                                                backgroundColor: `${getSeverityColor(msg.severity?.level)}20`,
                                                color: getSeverityColor(msg.severity?.level)
                                            }}
                                        >
                                            {msg.severity?.level}
                                        </span>
                                    </div>
                                    <span className="text-xs text-gray-500">
                                        {new Date(msg.created_at).toLocaleTimeString()}
                                    </span>
                                </div>

                                <p className="text-sm text-gray-300 line-clamp-2 group-hover:text-white transition-colors mb-2">
                                    "{msg.text}"
                                </p>

                                {/* Aspects */}
                                <div className="flex flex-wrap gap-1 mb-2">
                                    {msg.aspects?.map((asp, i) => (
                                        <span
                                            key={i}
                                            className="text-[10px] px-1.5 py-0.5 rounded bg-gray-700 text-gray-300"
                                        >
                                            {asp.aspect_type}
                                        </span>
                                    ))}
                                </div>

                                {/* Sentiment bar */}
                                {msg.aspects?.[0] && getSentimentBar(
                                    msg.aspects[0].sentiment?.polarity,
                                    msg.aspects[0].sentiment?.prob || 0.5
                                )}
                            </div>
                        ))}
                    </div>
                </div>
            </div>

            {/* Message Detail Modal */}
            {selectedMessage && (
                <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50" onClick={() => setSelectedMessage(null)}>
                    <div className="bg-civil-900 p-6 rounded-2xl border border-civil-700 max-w-2xl w-full mx-4 max-h-[80vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
                        <div className="flex justify-between items-start mb-4">
                            <h3 className="text-xl font-bold">Message Analysis</h3>
                            <button onClick={() => setSelectedMessage(null)} className="text-gray-400 hover:text-white">✕</button>
                        </div>

                        <div className="space-y-4">
                            {/* Original Text */}
                            <div className="p-4 bg-white/5 rounded-lg">
                                <p className="text-gray-400 text-xs mb-1">Original Message</p>
                                <p className="text-lg">"{selectedMessage.text}"</p>
                            </div>

                            {/* Metadata */}
                            <div className="grid grid-cols-3 gap-4">
                                <div className="p-3 bg-white/5 rounded-lg text-center">
                                    <p className="text-gray-400 text-xs">Language</p>
                                    <p className="font-bold">{selectedMessage.language || 'en'}</p>
                                </div>
                                <div className="p-3 bg-white/5 rounded-lg text-center">
                                    <p className="text-gray-400 text-xs">Confidence</p>
                                    <p className="font-bold">{((selectedMessage.confidence || 0) * 100).toFixed(0)}%</p>
                                </div>
                                <div className="p-3 bg-white/5 rounded-lg text-center">
                                    <p className="text-gray-400 text-xs">Severity</p>
                                    <p className="font-bold" style={{ color: getSeverityColor(selectedMessage.severity?.level) }}>
                                        {selectedMessage.severity?.level?.toUpperCase()}
                                    </p>
                                </div>
                            </div>

                            {/* Aspects */}
                            <div>
                                <p className="text-gray-400 text-xs mb-2">Detected Aspects</p>
                                <div className="space-y-2">
                                    {selectedMessage.aspects?.map((asp, i) => (
                                        <div key={i} className="p-3 bg-white/5 rounded-lg flex justify-between items-center">
                                            <div>
                                                <span className="font-medium">{asp.aspect_type}</span>
                                                <span className="text-gray-400 text-sm ml-2">
                                                    ({asp.sentiment?.polarity})
                                                </span>
                                            </div>
                                            <span className={asp.sentiment?.polarity === 'positive' ? 'text-green-400' : 'text-red-400'}>
                                                {((asp.sentiment?.prob || 0) * 100).toFixed(0)}%
                                            </span>
                                        </div>
                                    ))}
                                </div>
                            </div>

                            {/* Actions */}
                            <div className="flex gap-3 pt-4 border-t border-white/10">
                                <button
                                    onClick={() => {
                                        setShowNudgeModal(true);
                                    }}
                                    className="flex-1 py-3 bg-civil-600 hover:bg-civil-500 rounded-lg flex items-center justify-center gap-2 transition"
                                >
                                    <Bell size={18} />
                                    Create Nudge
                                </button>
                                <button
                                    onClick={() => setSelectedMessage(null)}
                                    className="flex-1 py-3 bg-white/5 hover:bg-white/10 rounded-lg transition"
                                >
                                    Close
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {/* Nudge Confirmation Modal */}
            {showNudgeModal && selectedMessage && (
                <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-[60]" onClick={() => setShowNudgeModal(false)}>
                    <div className="bg-civil-900 p-6 rounded-2xl border border-green-500/30 max-w-md w-full mx-4" onClick={e => e.stopPropagation()}>
                        <h3 className="text-xl font-bold mb-4 flex items-center gap-2">
                            <Send className="text-green-400" />
                            Trigger Beacon Nudge
                        </h3>
                        <p className="text-gray-400 text-sm mb-4">
                            This will send a coaching nudge to the driver based on the detected issue.
                        </p>
                        <div className="p-3 bg-green-500/10 rounded-lg mb-4 border border-green-500/20">
                            <p className="text-green-400 text-sm">
                                Target: {selectedMessage.vehicle_id || 'Route ' + selectedMessage.route_id}
                            </p>
                            <p className="text-gray-400 text-xs mt-1">
                                Aspect: {selectedMessage.aspects?.[0]?.aspect_type}
                            </p>
                        </div>
                        <div className="flex gap-3">
                            <button
                                onClick={() => setShowNudgeModal(false)}
                                className="flex-1 py-2 bg-white/5 hover:bg-white/10 rounded-lg transition"
                            >
                                Cancel
                            </button>
                            <button
                                onClick={() => triggerNudge(selectedMessage)}
                                className="flex-1 py-2 bg-green-600 hover:bg-green-500 rounded-lg transition"
                            >
                                Send Nudge
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
