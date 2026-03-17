import React, { useState, useEffect, useRef } from 'react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, LineChart, Line, Area, AreaChart } from 'recharts';
import { TrendingUp, DollarSign, Wallet, Star, Award, Target, Clock, QrCode, MessageSquare, AlertTriangle, ChevronRight } from 'lucide-react';

const DRIVER_SCORE_URL = 'http://localhost:8003';
const COLORS = ['#10b981', '#3b82f6', '#f59e0b', '#8b5cf6', '#ec4899'];

export default function DriverCreditScore() {
    const [driverId] = useState('DRV001');
    const [driverData, setDriverData] = useState(null);
    const [scoreHistory, setScoreHistory] = useState([]);
    const [auditLog, setAuditLog] = useState([]);
    const [loading, setLoading] = useState(true);
    const [showAppealModal, setShowAppealModal] = useState(false);
    const [appealText, setAppealText] = useState('');
    const wsRef = useRef(null);

    useEffect(() => {
        fetchDriverData();
        fetchScoreHistory();
        fetchAuditLog();
        connectWebSocket();

        return () => {
            if (wsRef.current) {
                wsRef.current.close();
            }
        };
    }, [driverId]);

    const connectWebSocket = () => {
        try {
            wsRef.current = new WebSocket(`ws://localhost:8003/ws/driver-scores`);

            wsRef.current.onmessage = (event) => {
                const message = JSON.parse(event.data);
                if (message.type === 'score_update' && message.data.driver_id === driverId) {
                    // Refresh data on update
                    fetchDriverData();
                    fetchAuditLog();
                }
            };

            wsRef.current.onerror = () => {
                console.log('WebSocket connection failed');
            };
        } catch (e) {
            console.log('WebSocket not available');
        }
    };

    const fetchDriverData = async () => {
        try {
            const res = await fetch(`${DRIVER_SCORE_URL}/driver-score/${driverId}`);
            const data = await res.json();
            setDriverData(data);
        } catch (e) {
            // Mock data
            setDriverData({
                driver_id: driverId,
                total_score: 782,
                earnings_score: 85,
                savings_score: 72,
                behavior_score: 88,
                reliability_score: 91,
                accessibility_score: 78,
                qr_validations_count: 45,
                positive_reviews_count: 12,
                rank: 1,
                monthly_target: 800
            });
        }
        setLoading(false);
    };

    const fetchScoreHistory = async () => {
        try {
            const res = await fetch(`${DRIVER_SCORE_URL}/driver-score/${driverId}/history?days=30`);
            const data = await res.json();
            setScoreHistory(data.history || []);
        } catch (e) {
            // Generate mock history
            const history = [];
            for (let i = 30; i >= 0; i--) {
                const date = new Date();
                date.setDate(date.getDate() - i);
                history.push({
                    date: date.toISOString().split('T')[0],
                    score: 750 + Math.random() * 50
                });
            }
            setScoreHistory(history);
        }
    };

    const fetchAuditLog = async () => {
        try {
            const res = await fetch(`${DRIVER_SCORE_URL}/driver-score/${driverId}/audit?limit=10`);
            const data = await res.json();
            setAuditLog(data.entries || []);
        } catch (e) {
            // Mock audit
            setAuditLog([
                { id: '1', change_source: 'qr_validation', delta: 2.0, component_affected: 'accessibility', created_at: new Date().toISOString(), details: { trip_id: 'TRIP-001' } },
                { id: '2', change_source: 'positive_review', delta: 3.5, component_affected: 'behavior', created_at: new Date(Date.now() - 3600000).toISOString(), details: {} },
                { id: '3', change_source: 'qr_validation', delta: 2.0, component_affected: 'accessibility', created_at: new Date(Date.now() - 7200000).toISOString(), details: { trip_id: 'TRIP-002' } },
            ]);
        }
    };

    const submitAppeal = async () => {
        try {
            await fetch(`${DRIVER_SCORE_URL}/driver/${driverId}/appeal`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ reason: appealText })
            });
        } catch (e) {
            console.log('Appeal submitted (mock)');
        }
        setShowAppealModal(false);
        setAppealText('');
    };

    const getScoreColor = (score) => {
        if (score >= 800) return '#10b981';
        if (score >= 700) return '#3b82f6';
        if (score >= 600) return '#f59e0b';
        return '#ef4444';
    };

    const getScoreLabel = (score) => {
        if (score >= 800) return 'EXCELLENT';
        if (score >= 700) return 'GOOD';
        if (score >= 600) return 'FAIR';
        return 'NEEDS IMPROVEMENT';
    };

    const getProgressToTarget = () => {
        if (!driverData) return 0;
        return Math.min(100, (driverData.total_score / driverData.monthly_target) * 100);
    };

    if (loading) {
        return (
            <div className="flex items-center justify-center h-64">
                <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-civil-500"></div>
            </div>
        );
    }

    const scoreComponents = [
        { name: 'Earnings', value: driverData?.earnings_score || 0, max: 100, color: COLORS[0], icon: DollarSign },
        { name: 'Savings', value: driverData?.savings_score || 0, max: 100, color: COLORS[1], icon: Wallet },
        { name: 'Behavior', value: driverData?.behavior_score || 0, max: 100, color: COLORS[2], icon: Star },
        { name: 'Reliability', value: driverData?.reliability_score || 0, max: 100, color: COLORS[3], icon: Clock },
        { name: 'Accessibility', value: driverData?.accessibility_score || 0, max: 100, color: COLORS[4], icon: QrCode },
    ];

    return (
        <div className="space-y-8 animate-in slide-in-from-right-8 duration-500">
            <header className="flex justify-between items-center">
                <div>
                    <h2 className="text-3xl font-display font-bold text-white mb-2">Driver Credit Score</h2>
                    <p className="text-gray-400">Financial & Behavioral Health Index for {driverId}</p>
                </div>
                <div className="flex items-center gap-4">
                    <div className="text-right">
                        <p className="text-gray-400 text-xs">Real-time Rank</p>
                        <p className="text-2xl font-bold text-civil-400">#{driverData?.rank || '-'}</p>
                    </div>
                </div>
            </header>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                {/* Main Score Gauge */}
                <div className="glass-panel p-6 flex flex-col items-center justify-center relative">
                    <h3 className="absolute top-6 left-6 font-bold text-gray-400 text-xs uppercase tracking-widest">Unified Score</h3>
                    <div className="relative w-48 h-48 flex items-center justify-center mt-8">
                        <svg className="w-full h-full transform -rotate-90">
                            <circle cx="96" cy="96" r="80" stroke="#1f2937" strokeWidth="16" fill="transparent" />
                            <circle
                                cx="96" cy="96" r="80"
                                stroke={getScoreColor(driverData?.total_score)}
                                strokeWidth="16"
                                fill="transparent"
                                strokeDasharray={502}
                                strokeDashoffset={502 - (502 * (driverData?.total_score / 1000))}
                                strokeLinecap="round"
                                className="transition-all duration-1000 ease-out"
                            />
                        </svg>
                        <div className="absolute inset-0 flex flex-col items-center justify-center">
                            <span className="text-5xl font-display font-bold text-white">{Math.round(driverData?.total_score || 0)}</span>
                            <span style={{ color: getScoreColor(driverData?.total_score) }} className="font-bold text-sm">
                                {getScoreLabel(driverData?.total_score)}
                            </span>
                        </div>
                    </div>

                    {/* Monthly Target Progress */}
                    <div className="w-full mt-6">
                        <div className="flex justify-between text-xs mb-1">
                            <span className="text-gray-400 flex items-center gap-1">
                                <Target size={12} /> Monthly Target
                            </span>
                            <span className="text-civil-400">{Math.round(driverData?.total_score)} / {driverData?.monthly_target}</span>
                        </div>
                        <div className="w-full h-2 bg-gray-700 rounded-full overflow-hidden">
                            <div
                                className="h-full bg-gradient-to-r from-civil-600 to-civil-400 rounded-full transition-all duration-500"
                                style={{ width: `${getProgressToTarget()}%` }}
                            />
                        </div>
                    </div>
                </div>

                {/* Score History Chart */}
                <div className="md:col-span-3 glass-panel p-6">
                    <div className="flex justify-between items-center mb-4">
                        <h3 className="font-bold flex items-center gap-2">
                            <TrendingUp className="text-civil-500" /> Empathy Score Trend (30 Days)
                        </h3>
                    </div>
                    <div className="h-48">
                        <ResponsiveContainer width="100%" height="100%">
                            <AreaChart data={scoreHistory}>
                                <defs>
                                    <linearGradient id="scoreGradient" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                                        <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                                    </linearGradient>
                                </defs>
                                <XAxis dataKey="date" stroke="#6b7280" tick={{ fontSize: 10 }} tickFormatter={(d) => d.slice(5)} />
                                <YAxis domain={[600, 900]} stroke="#6b7280" tick={{ fontSize: 10 }} />
                                <Tooltip
                                    contentStyle={{ backgroundColor: '#111827', border: '1px solid #374151' }}
                                    formatter={(value) => [Math.round(value), 'Score']}
                                />
                                <Area type="monotone" dataKey="score" stroke="#3b82f6" fill="url(#scoreGradient)" strokeWidth={2} />
                            </AreaChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                {/* Score Components */}
                <div className="md:col-span-2 glass-panel p-6">
                    <h3 className="font-bold mb-4">Score Breakdown</h3>
                    <div className="space-y-4">
                        {scoreComponents.map((comp) => {
                            const Icon = comp.icon;
                            const percentage = (comp.value / comp.max) * 100;
                            return (
                                <div key={comp.name} className="space-y-1">
                                    <div className="flex justify-between items-center">
                                        <span className="text-gray-400 text-sm flex items-center gap-2">
                                            <Icon size={14} style={{ color: comp.color }} />
                                            {comp.name}
                                        </span>
                                        <span className="font-bold" style={{ color: comp.color }}>{comp.value}%</span>
                                    </div>
                                    <div className="w-full h-2 bg-gray-700 rounded-full overflow-hidden">
                                        <div
                                            className="h-full rounded-full transition-all duration-500"
                                            style={{ width: `${percentage}%`, backgroundColor: comp.color }}
                                        />
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                </div>

                {/* Quick Stats */}
                <div className="md:col-span-2 grid grid-cols-2 gap-4">
                    <div className="glass-panel p-4 flex items-center gap-4">
                        <div className="w-12 h-12 bg-green-500/20 rounded-xl flex items-center justify-center">
                            <QrCode className="text-green-400" />
                        </div>
                        <div>
                            <p className="text-gray-400 text-xs">QR Validations</p>
                            <p className="text-2xl font-bold">{driverData?.qr_validations_count || 0}</p>
                        </div>
                    </div>
                    <div className="glass-panel p-4 flex items-center gap-4">
                        <div className="w-12 h-12 bg-blue-500/20 rounded-xl flex items-center justify-center">
                            <MessageSquare className="text-blue-400" />
                        </div>
                        <div>
                            <p className="text-gray-400 text-xs">Positive Reviews</p>
                            <p className="text-2xl font-bold">{driverData?.positive_reviews_count || 0}</p>
                        </div>
                    </div>
                    <div className="glass-panel p-4 flex items-center gap-4 col-span-2">
                        <div className="w-12 h-12 bg-yellow-500/20 rounded-xl flex items-center justify-center">
                            <Award className="text-yellow-400" />
                        </div>
                        <div className="flex-1">
                            <p className="text-gray-400 text-xs">Friction Cost Saved</p>
                            <p className="text-2xl font-bold text-green-400">
                                ₹{((driverData?.qr_validations_count || 0) * 15) + ((driverData?.positive_reviews_count || 0) * 25)}
                            </p>
                        </div>
                        <ChevronRight className="text-gray-500" />
                    </div>
                </div>

                {/* Audit Log */}
                <div className="md:col-span-4 glass-panel p-6">
                    <div className="flex justify-between items-center mb-4">
                        <h3 className="font-bold flex items-center gap-2">
                            <Clock className="text-gray-400" /> Recent Score Changes
                        </h3>
                        <button
                            onClick={() => setShowAppealModal(true)}
                            className="px-3 py-1 bg-orange-500/20 text-orange-400 rounded-lg text-sm hover:bg-orange-500/30 transition flex items-center gap-1"
                        >
                            <AlertTriangle size={14} />
                            Appeal
                        </button>
                    </div>
                    <div className="overflow-x-auto">
                        <table className="w-full">
                            <thead>
                                <tr className="text-left text-gray-400 text-xs uppercase">
                                    <th className="pb-3">Source</th>
                                    <th className="pb-3">Component</th>
                                    <th className="pb-3">Change</th>
                                    <th className="pb-3">Details</th>
                                    <th className="pb-3">Time</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-white/5">
                                {auditLog.map((entry) => (
                                    <tr key={entry.id} className="hover:bg-white/5">
                                        <td className="py-3">
                                            <span className={`px-2 py-1 rounded text-xs ${entry.change_source === 'qr_validation' ? 'bg-green-500/20 text-green-400' :
                                                    entry.change_source === 'positive_review' ? 'bg-blue-500/20 text-blue-400' :
                                                        'bg-gray-500/20 text-gray-400'
                                                }`}>
                                                {entry.change_source}
                                            </span>
                                        </td>
                                        <td className="py-3 text-sm">{entry.component_affected}</td>
                                        <td className="py-3">
                                            <span className={entry.delta >= 0 ? 'text-green-400' : 'text-red-400'}>
                                                {entry.delta >= 0 ? '+' : ''}{entry.delta.toFixed(1)}
                                            </span>
                                        </td>
                                        <td className="py-3 text-sm text-gray-400">
                                            {entry.details?.trip_id || entry.details?.review_id || '-'}
                                        </td>
                                        <td className="py-3 text-sm text-gray-400">
                                            {new Date(entry.created_at).toLocaleTimeString()}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>

            {/* Appeal Modal */}
            {showAppealModal && (
                <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50" onClick={() => setShowAppealModal(false)}>
                    <div className="bg-civil-900 p-6 rounded-2xl border border-civil-700 max-w-md w-full mx-4" onClick={e => e.stopPropagation()}>
                        <h3 className="text-xl font-bold mb-4 flex items-center gap-2">
                            <AlertTriangle className="text-orange-400" />
                            Submit Appeal
                        </h3>
                        <p className="text-gray-400 text-sm mb-4">
                            If you believe a score change was incorrect, submit an appeal for review.
                        </p>
                        <textarea
                            value={appealText}
                            onChange={(e) => setAppealText(e.target.value)}
                            placeholder="Describe your concern..."
                            className="w-full h-32 bg-white/5 border border-white/10 rounded-lg p-3 text-white placeholder-gray-500 resize-none focus:outline-none focus:border-civil-500"
                        />
                        <div className="flex gap-3 mt-4">
                            <button
                                onClick={() => setShowAppealModal(false)}
                                className="flex-1 py-2 bg-white/5 hover:bg-white/10 rounded-lg transition"
                            >
                                Cancel
                            </button>
                            <button
                                onClick={submitAppeal}
                                disabled={!appealText.trim()}
                                className="flex-1 py-2 bg-orange-600 hover:bg-orange-500 rounded-lg transition disabled:opacity-50"
                            >
                                Submit Appeal
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
