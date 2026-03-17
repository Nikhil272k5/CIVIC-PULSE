import React, { useEffect, useState } from 'react';
import { Award, Star, User, RefreshCw, CheckCircle, QrCode, Scan, Clock, MapPin, Shield } from 'lucide-react';

// Animation phases
const STAGES = [
    { id: 1, label: "Good Deed", icon: User },
    { id: 2, label: "QR Validation", icon: QrCode },
    { id: 3, label: "Score Update", icon: ActivityIcon },
    { id: 4, label: "Reward", icon: Award }
];

function ActivityIcon(props) {
    return <RefreshCw {...props} className={props.className + " animate-spin"} />
}

// API URLs
const QR_SERVICE_URL = 'http://localhost:8002';
const DRIVER_SCORE_URL = 'http://localhost:8003';

export default function FlywheelPage() {
    const [stage, setStage] = useState(1);
    const [showQRGenerator, setShowQRGenerator] = useState(false);
    const [showScanModal, setShowScanModal] = useState(false);
    const [generatedQR, setGeneratedQR] = useState(null);
    const [recentValidations, setRecentValidations] = useState([]);
    const [leaderboard, setLeaderboard] = useState([]);
    const [generating, setGenerating] = useState(false);
    const [scanning, setScanning] = useState(false);

    // Animation loop
    useEffect(() => {
        const interval = setInterval(() => {
            setStage(s => s >= 4 ? 1 : s + 1);
        }, 2000);
        return () => clearInterval(interval);
    }, []);

    // Fetch data on mount
    useEffect(() => {
        fetchLeaderboard();
        fetchRecentValidations();

        // Refresh every 10 seconds
        const interval = setInterval(() => {
            fetchLeaderboard();
            fetchRecentValidations();
        }, 10000);

        return () => clearInterval(interval);
    }, []);

    const fetchLeaderboard = async () => {
        try {
            const res = await fetch(`${DRIVER_SCORE_URL}/leaderboard?limit=5`);
            const data = await res.json();
            setLeaderboard(data.leaderboard || []);
        } catch (e) {
            // Use mock data if service unavailable
            setLeaderboard([
                { rank: 1, driver_id: 'DRV001', total_score: 782, qr_validations_count: 45 },
                { rank: 2, driver_id: 'DRV002', total_score: 745, qr_validations_count: 38 },
                { rank: 3, driver_id: 'DRV003', total_score: 698, qr_validations_count: 32 },
            ]);
        }
    };

    const fetchRecentValidations = async () => {
        try {
            const res = await fetch(`${QR_SERVICE_URL}/qr/validations?limit=10`);
            const data = await res.json();
            setRecentValidations(data.validations || []);
        } catch (e) {
            // Mock data
            setRecentValidations([]);
        }
    };

    const generateQR = async () => {
        setGenerating(true);
        try {
            const vehicleId = `VEH-${Math.floor(Math.random() * 1000)}`;
            const tripId = `TRIP-${Date.now()}`;

            const res = await fetch(`${QR_SERVICE_URL}/admin/qr/generate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    vehicle_id: vehicleId,
                    trip_id: tripId,
                    driver_id: 'DRV001'
                })
            });

            const data = await res.json();
            setGeneratedQR(data);
            setShowQRGenerator(true);
        } catch (e) {
            // Mock QR
            setGeneratedQR({
                qr_id: 'mock-qr-' + Date.now(),
                qr_payload: 'MOCK_PAYLOAD_' + Math.random().toString(36).substring(7),
                url: 'https://civicpulse.app/scan?q=mock',
                valid_from: new Date().toISOString(),
                valid_until: new Date(Date.now() + 12 * 60 * 60 * 1000).toISOString()
            });
            setShowQRGenerator(true);
        }
        setGenerating(false);
    };

    const simulateScan = async () => {
        if (!generatedQR) return;

        setScanning(true);
        try {
            const res = await fetch(`${QR_SERVICE_URL}/qr/scan`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    qr_payload: generatedQR.qr_payload,
                    passenger_hash: 'sim_' + Math.random().toString(36).substring(7),
                    location: { lat: 12.9716, lng: 77.5946 },
                    method: 'app'
                })
            });

            const data = await res.json();

            if (data.validated) {
                // Trigger score update
                await fetch(`${DRIVER_SCORE_URL}/driver-score/DRV001/qr-validation`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        validation_id: data.validation_id,
                        driver_id: 'DRV001',
                        vehicle_id: data.vehicle_id,
                        trip_id: data.trip_id,
                        passenger_hash: 'simulated',
                        verified: true,
                        timestamp: new Date().toISOString()
                    })
                });

                // Refresh data
                fetchLeaderboard();
                fetchRecentValidations();
                setShowScanModal(true);
            }
        } catch (e) {
            console.log('Scan simulation (mock mode)');
            setShowScanModal(true);
        }
        setScanning(false);
    };

    return (
        <div className="space-y-8 animate-in slide-in-from-right-8 duration-500">
            <header className="flex justify-between items-center">
                <div>
                    <h2 className="text-3xl font-display font-bold text-white mb-2">Behavioral Flywheel</h2>
                    <p className="text-gray-400">Gamifying civic empathy. The 'Empathy Loop' in action.</p>
                </div>
                <div className="flex gap-3">
                    <button
                        onClick={generateQR}
                        disabled={generating}
                        className="px-4 py-2 bg-civil-600 hover:bg-civil-500 rounded-lg flex items-center gap-2 transition"
                    >
                        <QrCode size={18} />
                        {generating ? 'Generating...' : 'Generate QR'}
                    </button>
                </div>
            </header>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">

                {/* The Flywheel Animation */}
                <div className="lg:col-span-3 glass-panel p-12 flex flex-col items-center justify-center bg-gradient-to-r from-civil-900 via-civil-900 to-civil-800">
                    <h3 className="mb-12 font-bold text-2xl tracking-widest uppercase text-civil-500">Live Empathy Loop</h3>
                    <div className="flex items-center gap-8 w-full justify-center relative">
                        {STAGES.map((s, i) => {
                            const Icon = s.icon;
                            const isActive = stage === s.id;
                            const isPast = stage > s.id;

                            return (
                                <div key={s.id} className="relative z-10 flex flex-col items-center gap-4 transition-all duration-500">
                                    <div className={`w-20 h-20 rounded-full border-4 flex items-center justify-center transition-all duration-500 
                                ${isActive ? "border-civil-500 bg-civil-500 text-white scale-110 shadow-[0_0_30px_rgba(59,130,246,0.5)]" :
                                            isPast ? "border-green-500 bg-green-500 text-white" : "border-white/10 text-gray-600"}`}>
                                        <Icon size={32} />
                                    </div>
                                    <span className={`font-mono text-sm font-bold ${isActive ? "text-civil-400" : "text-gray-600"}`}>{s.label}</span>

                                    {/* Connector Line */}
                                    {i < STAGES.length - 1 && (
                                        <div className={`absolute top-10 left-full w-24 h-1 -mx-4 -z-10 transition-colors duration-1000 ${isPast ? "bg-green-500" : "bg-white/10"}`}></div>
                                    )}
                                </div>
                            )
                        })}
                    </div>
                </div>

                {/* QR Generator Panel */}
                {showQRGenerator && generatedQR && (
                    <div className="lg:col-span-2 glass-panel p-6 border border-civil-500/30">
                        <div className="flex justify-between items-start mb-4">
                            <h3 className="font-bold text-lg flex items-center gap-2">
                                <QrCode className="text-civil-400" />
                                Generated QR Code
                            </h3>
                            <button
                                onClick={() => setShowQRGenerator(false)}
                                className="text-gray-400 hover:text-white"
                            >
                                ✕
                            </button>
                        </div>

                        <div className="grid grid-cols-2 gap-6">
                            {/* QR Display */}
                            <div className="bg-white p-4 rounded-xl flex items-center justify-center">
                                <div className="text-center">
                                    <div className="w-40 h-40 bg-gray-100 rounded-lg flex items-center justify-center mb-2">
                                        <QrCode size={100} className="text-gray-800" />
                                    </div>
                                    <p className="text-gray-600 text-xs font-mono">{generatedQR.qr_id?.substring(0, 12)}...</p>
                                </div>
                            </div>

                            {/* QR Details */}
                            <div className="space-y-3">
                                <div className="p-3 bg-white/5 rounded-lg">
                                    <p className="text-gray-400 text-xs">QR ID</p>
                                    <p className="font-mono text-sm">{generatedQR.qr_id}</p>
                                </div>
                                <div className="p-3 bg-white/5 rounded-lg">
                                    <p className="text-gray-400 text-xs flex items-center gap-1">
                                        <Clock size={12} /> Valid Until
                                    </p>
                                    <p className="font-mono text-sm">
                                        {new Date(generatedQR.valid_until).toLocaleString()}
                                    </p>
                                </div>
                                <button
                                    onClick={simulateScan}
                                    disabled={scanning}
                                    className="w-full py-3 bg-green-600 hover:bg-green-500 rounded-lg flex items-center justify-center gap-2 transition"
                                >
                                    <Scan size={18} />
                                    {scanning ? 'Scanning...' : 'Simulate Passenger Scan'}
                                </button>
                            </div>
                        </div>
                    </div>
                )}

                {/* Recent Validations */}
                <div className={`glass-panel p-6 ${showQRGenerator ? '' : 'lg:col-span-2'}`}>
                    <h3 className="font-bold mb-4 flex items-center gap-2">
                        <CheckCircle className="text-green-400" />
                        Recent QR Validations
                    </h3>
                    <div className="space-y-3 max-h-64 overflow-y-auto">
                        {recentValidations.length === 0 ? (
                            <p className="text-gray-500 text-center py-8">No validations yet. Generate and scan a QR!</p>
                        ) : (
                            recentValidations.map((v, i) => (
                                <div key={v.id || i} className="flex justify-between items-center p-3 bg-white/5 rounded-lg">
                                    <div className="flex items-center gap-3">
                                        <div className={`w-2 h-2 rounded-full ${v.verified ? 'bg-green-400' : 'bg-yellow-400'}`} />
                                        <div>
                                            <p className="text-sm font-mono">{v.trip_id || 'TRIP-XXX'}</p>
                                            <p className="text-xs text-gray-400">{v.vehicle_id}</p>
                                        </div>
                                    </div>
                                    <div className="text-right">
                                        <span className={`text-xs px-2 py-1 rounded ${v.verified ? 'bg-green-500/20 text-green-400' : 'bg-yellow-500/20 text-yellow-400'}`}>
                                            {v.verified ? 'Verified' : 'Pending'}
                                        </span>
                                    </div>
                                </div>
                            ))
                        )}
                    </div>
                </div>

                {/* Leaderboard */}
                <div className="glass-panel p-6">
                    <h3 className="font-bold mb-4 flex items-center gap-2">
                        <Award className="text-yellow-400" />
                        Top Empathy Drivers
                    </h3>
                    <div className="space-y-4">
                        {leaderboard.map((d, i) => (
                            <div key={d.driver_id} className="flex justify-between items-center p-3 bg-white/5 rounded-lg hover:bg-white/10 transition cursor-pointer">
                                <div className="flex items-center gap-3">
                                    <span className={`font-bold w-6 ${i === 0 ? 'text-yellow-400' : i === 1 ? 'text-gray-300' : i === 2 ? 'text-orange-400' : 'text-gray-500'}`}>
                                        #{d.rank}
                                    </span>
                                    <div>
                                        <span className="font-medium">{d.driver_id}</span>
                                        <p className="text-xs text-gray-400">{d.qr_validations_count} validations</p>
                                    </div>
                                </div>
                                <span className="font-bold text-green-400">{Math.round(d.total_score)} pts</span>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Rewards Card */}
                <div className="glass-panel p-6">
                    <h3 className="font-bold mb-4">Rewards Unlocked</h3>
                    <div className="grid grid-cols-2 gap-4">
                        <div className="bg-civil-500/20 p-4 rounded-xl border border-civil-500/30 text-center">
                            <Star className="mx-auto mb-2 text-yellow-400" />
                            <div className="font-bold">Bonus</div>
                            <div className="text-xs text-gray-400">₹500 Credit</div>
                        </div>
                        <div className="bg-purple-500/20 p-4 rounded-xl border border-purple-500/30 text-center">
                            <Award className="mx-auto mb-2 text-purple-400" />
                            <div className="font-bold">Badge</div>
                            <div className="text-xs text-gray-400">Gold Tier</div>
                        </div>
                        <div className="bg-green-500/20 p-4 rounded-xl border border-green-500/30 text-center col-span-2">
                            <Shield className="mx-auto mb-2 text-green-400" />
                            <div className="font-bold">Insurance Discount</div>
                            <div className="text-xs text-gray-400">15% off premium</div>
                        </div>
                    </div>
                </div>

            </div>

            {/* Scan Success Modal */}
            {showScanModal && (
                <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50" onClick={() => setShowScanModal(false)}>
                    <div className="bg-civil-900 p-8 rounded-2xl border border-green-500/30 text-center max-w-md" onClick={e => e.stopPropagation()}>
                        <div className="w-20 h-20 bg-green-500 rounded-full flex items-center justify-center mx-auto mb-4">
                            <CheckCircle size={40} className="text-white" />
                        </div>
                        <h3 className="text-2xl font-bold mb-2">QR Scan Validated!</h3>
                        <p className="text-gray-400 mb-4">
                            Driver score has been updated. Accessibility points added!
                        </p>
                        <div className="bg-green-500/20 p-4 rounded-lg mb-4">
                            <p className="text-green-400 font-bold text-lg">+2.0 Empathy Points</p>
                            <p className="text-gray-400 text-sm">Added to accessibility score</p>
                        </div>
                        <button
                            onClick={() => setShowScanModal(false)}
                            className="px-6 py-2 bg-civil-600 hover:bg-civil-500 rounded-lg transition"
                        >
                            Close
                        </button>
                    </div>
                </div>
            )}
        </div>
    );
}
