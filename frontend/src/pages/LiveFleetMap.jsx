import React, { useState, useEffect, useRef } from 'react';
import { AlertTriangle, Navigation, Wifi, MapPin, Bus, Users, Gauge, Activity } from 'lucide-react';
import { bmtcStops, bmtcRoutes, generateVehicles } from '../data/bmtcData';

export default function LiveFleetMap() {
    const [vehicles, setVehicles] = useState([]);
    const [selectedVehicle, setSelectedVehicle] = useState(null);
    const [isConnected, setIsConnected] = useState(false);
    const [showStops, setShowStops] = useState(true);
    const mapRef = useRef(null);
    const mapInstanceRef = useRef(null);
    const markersRef = useRef({});
    const stopMarkersRef = useRef([]);

    // Initialize map
    useEffect(() => {
        // Dynamically load Leaflet
        const link = document.createElement('link');
        link.rel = 'stylesheet';
        link.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';
        document.head.appendChild(link);

        const script = document.createElement('script');
        script.src = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';
        script.onload = initializeMap;
        document.head.appendChild(script);

        return () => {
            if (mapInstanceRef.current) {
                mapInstanceRef.current.remove();
                mapInstanceRef.current = null;
            }
        };
    }, []);

    const initializeMap = () => {
        if (!mapRef.current || mapInstanceRef.current) return;

        const L = window.L;

        // Create map centered on Bangalore
        const map = L.map(mapRef.current).setView([12.9716, 77.5946], 12);

        // Add dark theme tiles
        L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
            subdomains: 'abcd',
            maxZoom: 20
        }).addTo(map);

        mapInstanceRef.current = map;

        // Add bus stop markers
        bmtcStops.forEach(stop => {
            const marker = L.circleMarker([stop.lat, stop.lng], {
                radius: 4,
                fillColor: '#60a5fa',
                color: '#1e40af',
                weight: 1,
                opacity: 0.7,
                fillOpacity: 0.5
            }).addTo(map);

            marker.bindPopup(`
                <div style="min-width: 150px; font-family: system-ui;">
                    <h3 style="font-weight: bold; font-size: 14px; margin: 0 0 8px 0; color: #1f2937;">🚏 ${stop.name}</h3>
                    <div style="font-size: 12px;">
                        <div><strong>${stop.trips}</strong> daily trips</div>
                        <div><strong>${stop.routes}</strong> routes</div>
                    </div>
                </div>
            `);

            stopMarkersRef.current.push(marker);
        });

        // Generate and add vehicle markers
        const initialVehicles = generateVehicles(25);
        setVehicles(initialVehicles);

        initialVehicles.forEach(v => addVehicleMarker(v, L, map));

        setIsConnected(true);
    };

    const addVehicleMarker = (v, L, map) => {
        const marker = L.circleMarker([v.lat, v.lng], {
            radius: 14,
            fillColor: v.empathy > 800 ? '#22c55e' : v.empathy > 700 ? '#eab308' : '#ef4444',
            color: '#fff',
            weight: 3,
            opacity: 1,
            fillOpacity: 0.9
        }).addTo(map);

        marker.bindPopup(`
            <div style="min-width: 200px; font-family: system-ui;">
                <h3 style="font-weight: bold; font-size: 16px; margin: 0 0 4px 0; color: #1f2937;">🚌 ${v.id}</h3>
                <div style="font-size: 11px; color: #6b7280; margin-bottom: 8px;">${v.routeName}</div>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 4px; font-size: 12px;">
                    <span style="color: #6b7280;">Driver:</span>
                    <span style="font-weight: 500;">${v.driver}</span>
                    <span style="color: #6b7280;">Empathy:</span>
                    <span style="font-weight: bold; color: ${v.empathy > 800 ? '#16a34a' : '#ea580c'};">${v.empathy}</span>
                    <span style="color: #6b7280;">Ramp:</span>
                    <span style="font-weight: bold; color: ${v.ramp === 'DEPLOYED' ? '#dc2626' : '#2563eb'};">${v.ramp}</span>
                    <span style="color: #6b7280;">Speed:</span>
                    <span>${v.speed} km/h</span>
                    <span style="color: #6b7280;">Near:</span>
                    <span style="font-size: 11px;">${v.nearStop?.substring(0, 20)}...</span>
                    <span style="color: #6b7280;">Passengers:</span>
                    <span>${v.passengers}</span>
                </div>
            </div>
        `);

        markersRef.current[v.id] = marker;
    };

    // Simulate vehicle movement using real BMTC stops
    useEffect(() => {
        if (!isConnected) return;

        const interval = setInterval(() => {
            setVehicles(prev => prev.map(v => {
                // Move towards a random nearby stop
                const targetStop = bmtcStops[Math.floor(Math.random() * bmtcStops.length)];
                const newLat = v.lat + (targetStop.lat - v.lat) * 0.01 + (Math.random() - 0.5) * 0.001;
                const newLng = v.lng + (targetStop.lng - v.lng) * 0.01 + (Math.random() - 0.5) * 0.001;
                const newEmpathy = Math.max(600, Math.min(1000, v.empathy + (Math.random() - 0.5) * 5));
                const newSpeed = Math.max(0, Math.min(60, v.speed + (Math.random() - 0.5) * 15));

                // Update marker position
                if (markersRef.current[v.id] && window.L) {
                    markersRef.current[v.id].setLatLng([newLat, newLng]);
                    markersRef.current[v.id].setStyle({
                        fillColor: newEmpathy > 800 ? '#22c55e' : newEmpathy > 700 ? '#eab308' : '#ef4444'
                    });
                }

                return {
                    ...v,
                    lat: newLat,
                    lng: newLng,
                    empathy: Math.round(newEmpathy),
                    speed: Math.round(newSpeed),
                    passengers: Math.max(0, Math.min(50, v.passengers + Math.floor((Math.random() - 0.5) * 5)))
                };
            }));
        }, 2000);

        return () => clearInterval(interval);
    }, [isConnected]);

    // Toggle bus stop visibility
    const toggleStops = () => {
        setShowStops(!showStops);
        stopMarkersRef.current.forEach(marker => {
            if (showStops) {
                marker.setStyle({ opacity: 0, fillOpacity: 0 });
            } else {
                marker.setStyle({ opacity: 0.7, fillOpacity: 0.5 });
            }
        });
    };

    const avgEmpathy = vehicles.length > 0 ? Math.round(vehicles.reduce((acc, v) => acc + v.empathy, 0) / vehicles.length) : 0;
    const avgSpeed = vehicles.length > 0 ? Math.round(vehicles.reduce((acc, v) => acc + v.speed, 0) / vehicles.length) : 0;
    const totalPassengers = vehicles.reduce((acc, v) => acc + v.passengers, 0);
    const deployedRamps = vehicles.filter(v => v.ramp === 'DEPLOYED').length;

    return (
        <div className="space-y-6">
            <header className="flex justify-between items-end">
                <div>
                    <h2 className="text-3xl font-bold text-white mb-2">Live Fleet Map</h2>
                    <p className="text-gray-400">BMTC Real-time V2X Telemetry • {bmtcStops.length} Bus Stops</p>
                </div>
                <div className="flex items-center gap-4">
                    <button
                        onClick={toggleStops}
                        className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${showStops ? 'bg-blue-500/20 text-blue-400' : 'bg-gray-500/20 text-gray-400'}`}
                    >
                        {showStops ? '🚏 Stops ON' : '🚏 Stops OFF'}
                    </button>
                    <div className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-mono ${isConnected ? 'bg-green-500/20 text-green-400' : 'bg-yellow-500/20 text-yellow-400'}`}>
                        <Wifi size={14} />
                        {isConnected ? 'Live Stream' : 'Connecting...'}
                    </div>
                    <div className="bg-gray-800 px-4 py-2 rounded-lg border border-gray-700 text-xs font-mono text-white flex items-center gap-2">
                        <span className="w-2 h-2 inline-block bg-green-500 rounded-full animate-pulse"></span>
                        {vehicles.length} Active Vehicles
                    </div>
                </div>
            </header>

            {/* Map Container */}
            <div className="bg-gray-800/50 backdrop-blur border border-gray-700 rounded-xl overflow-hidden shadow-2xl" style={{ height: '55vh' }}>
                <div ref={mapRef} style={{ height: '100%', width: '100%' }} />
            </div>

            {/* Stats Cards */}
            <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
                <div className="bg-gray-800/50 backdrop-blur p-4 flex items-center gap-4 border border-gray-700 rounded-xl">
                    <div className="w-12 h-12 rounded-full bg-green-500/20 flex items-center justify-center">
                        <Bus className="text-green-400" size={24} />
                    </div>
                    <div>
                        <div className="text-2xl font-bold text-white">{vehicles.length}</div>
                        <div className="text-xs text-gray-400">Active Buses</div>
                    </div>
                </div>
                <div className="bg-gray-800/50 backdrop-blur p-4 flex items-center gap-4 border border-gray-700 rounded-xl">
                    <div className="w-12 h-12 rounded-full bg-blue-500/20 flex items-center justify-center">
                        <Gauge className="text-blue-400" size={24} />
                    </div>
                    <div>
                        <div className="text-2xl font-bold text-white">{avgSpeed}</div>
                        <div className="text-xs text-gray-400">Avg Speed km/h</div>
                    </div>
                </div>
                <div className="bg-gray-800/50 backdrop-blur p-4 flex items-center gap-4 border border-gray-700 rounded-xl">
                    <div className="w-12 h-12 rounded-full bg-purple-500/20 flex items-center justify-center">
                        <Activity className="text-purple-400" size={24} />
                    </div>
                    <div>
                        <div className="text-2xl font-bold text-white">{avgEmpathy}</div>
                        <div className="text-xs text-gray-400">Avg Empathy</div>
                    </div>
                </div>
                <div className="bg-gray-800/50 backdrop-blur p-4 flex items-center gap-4 border border-gray-700 rounded-xl">
                    <div className="w-12 h-12 rounded-full bg-yellow-500/20 flex items-center justify-center">
                        <Users className="text-yellow-400" size={24} />
                    </div>
                    <div>
                        <div className="text-2xl font-bold text-white">{totalPassengers}</div>
                        <div className="text-xs text-gray-400">Total Passengers</div>
                    </div>
                </div>
                <div className="bg-gray-800/50 backdrop-blur p-4 flex items-center gap-4 border border-gray-700 rounded-xl">
                    <div className="w-12 h-12 rounded-full bg-red-500/20 flex items-center justify-center">
                        <AlertTriangle className="text-red-400" size={24} />
                    </div>
                    <div>
                        <div className="text-2xl font-bold text-white">{deployedRamps}</div>
                        <div className="text-xs text-gray-400">Ramps Deployed</div>
                    </div>
                </div>
            </div>

            {/* Vehicle List */}
            <div className="bg-gray-800/50 backdrop-blur border border-gray-700 rounded-xl overflow-hidden">
                <div className="p-4 border-b border-gray-700 flex justify-between items-center">
                    <h3 className="font-bold text-white">Fleet Status - BMTC Bangalore</h3>
                    <span className="text-xs text-gray-400">{bmtcRoutes.length} routes active</span>
                </div>
                <div className="divide-y divide-gray-700/50 max-h-64 overflow-y-auto">
                    {vehicles.map(v => (
                        <div key={v.id} className="p-4 flex items-center justify-between hover:bg-gray-700/30 transition-colors">
                            <div className="flex items-center gap-4">
                                <div
                                    className={`w-4 h-4 rounded-full`}
                                    style={{ backgroundColor: v.routeColor }}
                                />
                                <div>
                                    <div className="font-medium text-white">{v.id}</div>
                                    <div className="text-xs text-gray-400">{v.driver} • {v.routeName}</div>
                                </div>
                            </div>
                            <div className="flex items-center gap-6 text-sm">
                                <div className="text-center">
                                    <div className={`font-bold ${v.empathy > 800 ? 'text-green-400' : v.empathy > 700 ? 'text-yellow-400' : 'text-red-400'}`}>{v.empathy}</div>
                                    <div className="text-xs text-gray-400">Empathy</div>
                                </div>
                                <div className="text-center">
                                    <div className="font-bold text-white">{v.speed} km/h</div>
                                    <div className="text-xs text-gray-400">Speed</div>
                                </div>
                                <div className="text-center">
                                    <div className="font-bold text-white">{v.passengers}</div>
                                    <div className="text-xs text-gray-400">Passengers</div>
                                </div>
                                <div className={`px-2 py-1 rounded text-xs font-bold ${v.ramp === 'DEPLOYED' ? 'bg-red-500/20 text-red-400' : 'bg-blue-500/20 text-blue-400'}`}>
                                    {v.ramp}
                                </div>
                            </div>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}
