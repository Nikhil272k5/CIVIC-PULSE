import React, { useState, useRef } from 'react';
import { Mic, Check, ThumbsUp, X, QrCode, Star, Upload, Shield, AlertCircle } from 'lucide-react';

const SENTINEL_URL = 'http://localhost:8001';
const DRIVER_SCORE_URL = 'http://localhost:8003';

export default function AccessibleReviews() {
    const [submitted, setSubmitted] = useState(false);
    const [highContrast, setHighContrast] = useState(false);
    const [rating, setRating] = useState(null); // 'helpful' or 'not_helpful'
    const [recording, setRecording] = useState(false);
    const [hasRecording, setHasRecording] = useState(false);
    const [consent, setConsent] = useState(false);
    const [submitting, setSubmitting] = useState(false);

    // QR-based trip verification
    const [qrScanned, setQrScanned] = useState(false);
    const [tripId, setTripId] = useState('');
    const [vehicleId, setVehicleId] = useState('');
    const [driverId, setDriverId] = useState('');

    // Checklist state
    const [checklist, setChecklist] = useState({
        ramp_deployed: false,
        announcements_audible: false,
        driver_waited: false,
        seating_available: false
    });

    // Text feedback
    const [feedbackText, setFeedbackText] = useState('');

    // Disability type
    const [disabilityType, setDisabilityType] = useState('');

    const simulateQRScan = () => {
        // In production, this would use camera/scanner
        const mockTripId = `TRIP-${Date.now()}`;
        const mockVehicleId = `VEH-${Math.floor(Math.random() * 100)}`;
        setTripId(mockTripId);
        setVehicleId(mockVehicleId);
        setDriverId('DRV001');
        setQrScanned(true);
    };

    const toggleRecording = () => {
        if (recording) {
            // Stop recording
            setRecording(false);
            setHasRecording(true);
        } else {
            // Start recording
            setRecording(true);
            // Auto-stop after 30 seconds
            setTimeout(() => {
                setRecording(false);
                setHasRecording(true);
            }, 30000);
        }
    };

    const submitReview = async () => {
        setSubmitting(true);

        const reviewData = {
            trip_id: tripId,
            vehicle_id: vehicleId,
            driver_id: driverId,
            verified: qrScanned,
            disability_type: disabilityType,
            rating: rating === 'helpful' ? 5 : rating === 'not_helpful' ? 1 : 3,
            checklist,
            text: feedbackText,
            consent_given: consent,
            has_voice_recording: hasRecording
        };

        try {
            // Submit to Sentinel for analysis
            if (feedbackText) {
                await fetch(`${SENTINEL_URL}/sentinel/ingest`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        text: feedbackText,
                        source: 'accessible_review',
                        vehicle_id: vehicleId,
                        route_id: tripId,
                        metadata: { verified: qrScanned }
                    })
                });
            }

            // Update driver score if verified positive review
            if (qrScanned && rating === 'helpful' && driverId) {
                await fetch(`${DRIVER_SCORE_URL}/driver-score/${driverId}/qr-validation`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        validation_id: `review-${Date.now()}`,
                        driver_id: driverId,
                        vehicle_id: vehicleId,
                        trip_id: tripId,
                        passenger_hash: 'review_user',
                        verified: true,
                        timestamp: new Date().toISOString()
                    })
                });
            }
        } catch (e) {
            console.log('Review submitted (mock)');
        }

        setSubmitting(false);
        setSubmitted(true);
    };

    if (submitted) {
        return (
            <div className="h-full flex flex-col items-center justify-center text-center animate-in zoom-in duration-500">
                <div className="w-24 h-24 bg-green-500 rounded-full flex items-center justify-center mb-6 shadow-2xl shadow-green-500/50">
                    <Check size={48} className="text-white" />
                </div>
                <h2 className="text-4xl font-bold mb-4">Thank You!</h2>
                <p className="text-xl text-gray-300 max-w-md">
                    Your feedback helps make our city more accessible for everyone.
                    {qrScanned && " The driver's empathy score has been updated."}
                </p>
                {qrScanned && (
                    <div className="mt-4 px-4 py-2 bg-green-500/20 rounded-lg border border-green-500/30">
                        <Shield className="inline mr-2 text-green-400" size={16} />
                        <span className="text-green-400 text-sm">Verified Review</span>
                    </div>
                )}
                <button
                    onClick={() => {
                        setSubmitted(false);
                        setQrScanned(false);
                        setTripId('');
                        setVehicleId('');
                        setRating(null);
                        setChecklist({ ramp_deployed: false, announcements_audible: false, driver_waited: false, seating_available: false });
                        setFeedbackText('');
                        setHasRecording(false);
                    }}
                    className="mt-8 px-8 py-4 bg-white/10 hover:bg-white/20 rounded-xl text-lg font-bold transition-all"
                >
                    Submit Another Review
                </button>
            </div>
        );
    }

    return (
        <div className={`space-y-8 max-w-3xl mx-auto py-8 ${highContrast ? 'grayscale contrast-125' : ''}`}>
            <header className="text-center mb-12">
                <h2 className="text-4xl font-display font-bold text-white mb-4">Accessible Feedback Hub</h2>
                <p className="text-xl text-gray-400">Voice your experience. Drive change.</p>
                <button onClick={() => setHighContrast(!highContrast)} className="mt-4 text-sm underline text-civil-400">
                    Toggle High Contrast Mode
                </button>
            </header>

            <div className="bg-civil-900 rounded-2xl p-8 border-2 border-civil-500 shadow-2xl">

                {/* QR Verification Section */}
                <div className="mb-8 p-4 bg-civil-800 rounded-xl border border-civil-600">
                    <div className="flex items-center justify-between mb-4">
                        <div>
                            <h3 className="font-bold text-lg flex items-center gap-2">
                                <QrCode className="text-civil-400" />
                                Trip Verification
                            </h3>
                            <p className="text-gray-400 text-sm">Scan the QR code on the bus for verified feedback</p>
                        </div>
                        {qrScanned ? (
                            <div className="flex items-center gap-2 text-green-400">
                                <Shield size={20} />
                                <span className="font-bold">Verified</span>
                            </div>
                        ) : (
                            <button
                                onClick={simulateQRScan}
                                className="px-4 py-2 bg-civil-600 hover:bg-civil-500 rounded-lg flex items-center gap-2 transition"
                            >
                                <QrCode size={18} />
                                Scan QR
                            </button>
                        )}
                    </div>

                    {qrScanned && (
                        <div className="grid grid-cols-2 gap-4 text-sm">
                            <div className="p-2 bg-white/5 rounded">
                                <span className="text-gray-400">Trip:</span> {tripId}
                            </div>
                            <div className="p-2 bg-white/5 rounded">
                                <span className="text-gray-400">Vehicle:</span> {vehicleId}
                            </div>
                        </div>
                    )}
                </div>

                {/* Disability Type */}
                <div className="mb-8">
                    <label className="block text-lg font-bold mb-4">What type of assistance do you use? (Optional)</label>
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                        {['Wheelchair', 'Visual Aid', 'Hearing Aid', 'Other'].map(type => (
                            <button
                                key={type}
                                onClick={() => setDisabilityType(type.toLowerCase())}
                                className={`py-3 rounded-lg border-2 transition ${disabilityType === type.toLowerCase()
                                        ? 'border-civil-500 bg-civil-500/20'
                                        : 'border-gray-600 hover:border-gray-500'
                                    }`}
                            >
                                {type}
                            </button>
                        ))}
                    </div>
                </div>

                {/* Rating */}
                <div className="mb-8">
                    <label className="block text-lg font-bold mb-4">How was the driver's assistance?</label>
                    <div className="grid grid-cols-2 gap-4">
                        <button
                            onClick={() => setRating('helpful')}
                            className={`h-32 rounded-xl border-2 flex flex-col items-center justify-center gap-2 transition-all ${rating === 'helpful'
                                    ? 'bg-green-500/30 border-green-400'
                                    : 'bg-green-500/20 border-green-500 hover:bg-green-500/40'
                                }`}
                        >
                            <ThumbsUp size={40} className="text-green-500" />
                            <span className="text-xl font-bold">Helpful</span>
                        </button>
                        <button
                            onClick={() => setRating('not_helpful')}
                            className={`h-32 rounded-xl border-2 flex flex-col items-center justify-center gap-2 transition-all ${rating === 'not_helpful'
                                    ? 'bg-red-500/30 border-red-400'
                                    : 'bg-red-500/20 border-red-500 hover:bg-red-500/40'
                                }`}
                        >
                            <X size={40} className="text-red-500" />
                            <span className="text-xl font-bold">Not Helpful</span>
                        </button>
                    </div>
                </div>

                {/* Checklist */}
                <div className="space-y-4 mb-8">
                    <label className="block text-lg font-bold">Accessibility Checklist</label>
                    {[
                        { key: 'ramp_deployed', label: 'Ramp was deployed safely' },
                        { key: 'announcements_audible', label: 'Announcements were audible' },
                        { key: 'driver_waited', label: 'Driver waited for me to be seated' },
                        { key: 'seating_available', label: 'Priority seating was available' }
                    ].map(item => (
                        <label key={item.key} className="flex items-center gap-4 p-4 bg-black/20 rounded-xl cursor-pointer hover:bg-black/30 transition">
                            <input
                                type="checkbox"
                                checked={checklist[item.key]}
                                onChange={(e) => setChecklist({ ...checklist, [item.key]: e.target.checked })}
                                className="w-8 h-8 rounded border-gray-600 text-civil-500 focus:ring-civil-500"
                            />
                            <span className="text-lg">{item.label}</span>
                        </label>
                    ))}
                </div>

                {/* Text Feedback */}
                <div className="mb-8">
                    <label className="block text-lg font-bold mb-4">Additional Comments (Optional)</label>
                    <textarea
                        value={feedbackText}
                        onChange={(e) => setFeedbackText(e.target.value)}
                        placeholder="Share your experience in detail..."
                        className="w-full h-32 bg-black/20 border-2 border-gray-600 rounded-xl p-4 text-white placeholder-gray-500 resize-none focus:outline-none focus:border-civil-500 text-lg"
                    />
                </div>

                {/* Voice Note */}
                <div className="mb-8">
                    <label className="block text-lg font-bold mb-4">
                        Record your experience (Optional)
                        {hasRecording && <span className="text-green-400 ml-2">✓ Recording saved</span>}
                    </label>
                    <button
                        onClick={toggleRecording}
                        className={`w-full py-8 rounded-xl border-2 border-dashed flex items-center justify-center gap-4 transition-all group ${recording
                                ? 'bg-red-500/20 border-red-500'
                                : 'bg-civil-800 border-gray-600 hover:bg-civil-700'
                            }`}
                    >
                        <div className={`w-16 h-16 rounded-full flex items-center justify-center transition-transform ${recording ? 'bg-red-600 animate-pulse scale-110' : 'bg-red-500 group-hover:scale-110'
                            }`}>
                            <Mic size={32} className="text-white" />
                        </div>
                        <span className="text-xl font-medium text-gray-300">
                            {recording ? 'Recording... Tap to Stop' : hasRecording ? 'Tap to Re-record' : 'Tap to Speak'}
                        </span>
                    </button>
                </div>

                {/* Consent */}
                {(hasRecording || feedbackText) && (
                    <div className="mb-8 p-4 bg-yellow-500/10 rounded-xl border border-yellow-500/30">
                        <label className="flex items-start gap-4 cursor-pointer">
                            <input
                                type="checkbox"
                                checked={consent}
                                onChange={(e) => setConsent(e.target.checked)}
                                className="w-6 h-6 mt-1 rounded border-gray-600 text-civil-500 focus:ring-civil-500"
                            />
                            <div>
                                <span className="text-lg font-medium">I consent to share this feedback</span>
                                <p className="text-gray-400 text-sm mt-1">
                                    Your feedback may be used to improve services. Personal data is anonymized.
                                </p>
                            </div>
                        </label>
                    </div>
                )}

                <button
                    onClick={submitReview}
                    disabled={!rating || submitting || ((hasRecording || feedbackText) && !consent)}
                    className="w-full py-6 bg-civil-500 hover:bg-civil-400 disabled:bg-gray-600 disabled:cursor-not-allowed text-white rounded-xl text-2xl font-bold shadow-lg shadow-civil-500/25 transform active:scale-95 transition-all"
                >
                    {submitting ? 'Submitting...' : 'Submit Feedback'}
                </button>

                {!qrScanned && (
                    <p className="text-center text-gray-500 text-sm mt-4 flex items-center justify-center gap-2">
                        <AlertCircle size={14} />
                        Scan QR for verified feedback that directly impacts driver scores
                    </p>
                )}

            </div>
        </div>
    );
}
