import React, { useState, useEffect, useCallback } from 'react';
import { AlertTriangle, Truck, Bus, Clock, MapPin, CheckCircle, XCircle, Volume2, Activity, Shield } from 'lucide-react';

const V2X_URL = 'http://localhost:8013';

const EMERGENCY_COLORS = {
    ambulance: '#ef4444',
    fire_truck: '#f97316',
    police: '#3b82f6',
    vip_convoy: '#8b5cf6'
};

const EMERGENCY_ICONS = {
    ambulance: '🚑',
    fire_truck: '🚒',
    police: '🚔',
    vip_convoy: '🚗'
};

export default function V2XEmergency() {
    const [activeEmergencies, setActiveEmergencies] = useState([]);
    const [history, setHistory] = useState([]);
    const [stats, setStats] = useState(null);
    const [selectedEmergency, setSelectedEmergency] = useState(null);
    const [ws, setWs] = useState(null);
    const [connected, setConnected] = useState(false);

    // Fetch data
    const fetchData = useCallback(async () => {
        try {
            const [emergenciesRes, historyRes, statsRes] = await Promise.all([
                fetch(`${V2X_URL}/v2x/emergency/active`),
                fetch(`${V2X_URL}/v2x/history?limit=10`),
                fetch(`${V2X_URL}/v2x/stats`)
            ]);

            setActiveEmergencies((await emergenciesRes.json()).emergencies || []);
            setHistory((await historyRes.json()).incidents || []);
            setStats(await statsRes.json());
        } catch (err) {
            console.error('Failed to fetch V2X data:', err);
        }
    }, []);

    useEffect(() => {
        fetchData();
        const interval = setInterval(fetchData, 5000);
        return () => clearInterval(interval);
    }, [fetchData]);

    // WebSocket connection
    useEffect(() => {
        const websocket = new WebSocket(`ws://localhost:8013/ws/v2x/live`);

        websocket.onopen = () => {
            setConnected(true);
            console.log('V2X WebSocket connected');
        };

        websocket.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.type === 'emergency_detected') {
                fetchData();
            } else if (data.type === 'emergency_resolved') {
                fetchData();
            } else if (data.type === 'bus_acknowledged') {
                fetchData();
            }
        };

        websocket.onclose = () => {
            setConnected(false);
        };

        setWs(websocket);

        return () => websocket.close();
    }, [fetchData]);

    // Simulate emergency (for demo)
    const simulateEmergency = async () => {
        const types = ['ambulance', 'fire_truck', 'police'];
        const destinations = ['Victoria Hospital', 'Bowring Hospital', 'NIMHANS'];

        try {
            await fetch(`${V2X_URL}/v2x/emergency/broadcast`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    vehicle_type: types[Math.floor(Math.random() * types.length)],
                    vehicle_id: `EMR-${Math.floor(Math.random() * 9000) + 1000}`,
                    lat: 12.9 + Math.random() * 0.1,
                    lon: 77.55 + Math.random() * 0.1,
                    heading: Math.random() * 360,
                    speed: 50 + Math.random() * 30,
                    destination: destinations[Math.floor(Math.random() * destinations.length)],
                    eta_minutes: 5 + Math.random() * 10,
                    priority_level: 'critical'
                })
            });
            fetchData();
        } catch (err) {
            console.error('Failed to simulate emergency:', err);
        }
    };

    return (
        <div style={styles.container}>
            <div style={styles.header}>
                <div>
                    <h1 style={styles.title}>
                        <Truck size={28} />
                        V2X Emergency Corridors
                    </h1>
                    <p style={styles.subtitle}>Real-time green corridor coordination for emergency vehicles</p>
                </div>
                <div style={styles.headerActions}>
                    <div style={{
                        ...styles.connectionIndicator,
                        backgroundColor: connected ? '#10b98120' : '#ef444420',
                        color: connected ? '#10b981' : '#ef4444'
                    }}>
                        <span style={{
                            width: '8px',
                            height: '8px',
                            borderRadius: '50%',
                            backgroundColor: connected ? '#10b981' : '#ef4444'
                        }} />
                        {connected ? 'Live' : 'Offline'}
                    </div>
                    <button style={styles.demoBtn} onClick={simulateEmergency}>
                        <AlertTriangle size={16} />
                        Simulate Emergency
                    </button>
                </div>
            </div>

            {/* Stats Banner */}
            {stats && (
                <div style={styles.statsBanner}>
                    <div style={styles.statItem}>
                        <span style={styles.statValue}>{stats.total_emergencies}</span>
                        <span style={styles.statLabel}>Total Emergencies</span>
                    </div>
                    <div style={styles.statItem}>
                        <span style={styles.statValue}>{stats.total_time_saved_formatted}</span>
                        <span style={styles.statLabel}>Time Saved</span>
                    </div>
                    <div style={styles.statItem}>
                        <span style={styles.statValue}>{stats.buses_yielded}</span>
                        <span style={styles.statLabel}>Buses Yielded</span>
                    </div>
                    <div style={styles.statItem}>
                        <span style={styles.statValue}>{stats.active_incidents}</span>
                        <span style={styles.statLabel}>Active Now</span>
                    </div>
                </div>
            )}

            <div style={styles.grid}>
                {/* Active Emergencies */}
                <div style={styles.card}>
                    <h2 style={styles.cardTitle}>
                        <Activity size={18} />
                        Active Emergencies
                    </h2>

                    {activeEmergencies.length === 0 ? (
                        <div style={styles.empty}>
                            <Shield size={48} color="#10b981" />
                            <p>No active emergencies</p>
                            <span style={styles.emptyHint}>All clear - corridors are available</span>
                        </div>
                    ) : (
                        <div style={styles.emergencyList}>
                            {activeEmergencies.map(emergency => (
                                <div
                                    key={emergency.incident_id}
                                    style={{
                                        ...styles.emergencyCard,
                                        borderColor: EMERGENCY_COLORS[emergency.emergency_vehicle.vehicle_type]
                                    }}
                                    onClick={() => setSelectedEmergency(emergency)}
                                >
                                    <div style={styles.emergencyHeader}>
                                        <span style={styles.emergencyIcon}>
                                            {EMERGENCY_ICONS[emergency.emergency_vehicle.vehicle_type]}
                                        </span>
                                        <div style={styles.emergencyInfo}>
                                            <span style={styles.emergencyType}>
                                                {emergency.emergency_vehicle.vehicle_type.replace('_', ' ').toUpperCase()}
                                            </span>
                                            <span style={styles.emergencyId}>
                                                {emergency.emergency_vehicle.vehicle_id}
                                            </span>
                                        </div>
                                        <div style={{
                                            ...styles.priorityBadge,
                                            backgroundColor: `${EMERGENCY_COLORS[emergency.emergency_vehicle.vehicle_type]}20`,
                                            color: EMERGENCY_COLORS[emergency.emergency_vehicle.vehicle_type]
                                        }}>
                                            {emergency.emergency_vehicle.priority_level}
                                        </div>
                                    </div>

                                    <div style={styles.emergencyDetails}>
                                        <div style={styles.detailRow}>
                                            <MapPin size={14} />
                                            <span>{emergency.emergency_vehicle.destination}</span>
                                        </div>
                                        <div style={styles.detailRow}>
                                            <Clock size={14} />
                                            <span>ETA: {emergency.emergency_vehicle.eta_minutes.toFixed(0)} min</span>
                                        </div>
                                    </div>

                                    <div style={styles.busStatus}>
                                        <span style={styles.busCount}>
                                            <Bus size={14} />
                                            {emergency.affected_buses.length} buses affected
                                        </span>
                                        <span style={styles.ackCount}>
                                            <CheckCircle size={14} color="#10b981" />
                                            {emergency.affected_buses.filter(b => b.acknowledged).length} acknowledged
                                        </span>
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                </div>

                {/* Affected Buses Panel */}
                <div style={styles.card}>
                    <h2 style={styles.cardTitle}>
                        <Bus size={18} />
                        Affected Buses
                    </h2>

                    {selectedEmergency ? (
                        <div style={styles.busList}>
                            {selectedEmergency.affected_buses.map(bus => (
                                <div key={bus.bus_id} style={styles.busCard}>
                                    <div style={styles.busHeader}>
                                        <span style={styles.busId}>{bus.bus_id}</span>
                                        {bus.acknowledged ? (
                                            <CheckCircle size={16} color="#10b981" />
                                        ) : (
                                            <XCircle size={16} color="#f59e0b" />
                                        )}
                                    </div>

                                    <div style={styles.busInfo}>
                                        <span>Route: {bus.route_id}</span>
                                        <span>Distance: {bus.distance_to_emergency.toFixed(0)}m</span>
                                    </div>

                                    <div style={{
                                        ...styles.actionRequired,
                                        backgroundColor: bus.action_required.includes('IMMEDIATELY') ? '#ef444420' : '#f59e0b20',
                                        color: bus.action_required.includes('IMMEDIATELY') ? '#ef4444' : '#f59e0b'
                                    }}>
                                        <Volume2 size={14} />
                                        {bus.action_required}
                                    </div>

                                    <div style={styles.busTime}>
                                        <Clock size={12} />
                                        <span>Collision in: {bus.estimated_time_to_collision.toFixed(0)}s</span>
                                    </div>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <div style={styles.empty}>
                            <Bus size={48} style={{ opacity: 0.3 }} />
                            <p>Select an emergency to view affected buses</p>
                        </div>
                    )}
                </div>

                {/* History */}
                <div style={{ ...styles.card, gridColumn: 'span 2' }}>
                    <h2 style={styles.cardTitle}>Recent Incidents</h2>

                    {history.length === 0 ? (
                        <div style={styles.emptyInline}>No history yet</div>
                    ) : (
                        <div style={styles.historyList}>
                            {history.map(incident => (
                                <div key={incident.incident_id} style={styles.historyItem}>
                                    <span style={styles.historyIcon}>
                                        {EMERGENCY_ICONS[incident.emergency_vehicle?.vehicle_type] || '🚨'}
                                    </span>
                                    <div style={styles.historyInfo}>
                                        <span style={styles.historyType}>
                                            {incident.emergency_vehicle?.vehicle_type?.replace('_', ' ') || 'Emergency'}
                                        </span>
                                        <span style={styles.historyDest}>
                                            → {incident.emergency_vehicle?.destination || 'Unknown'}
                                        </span>
                                    </div>
                                    <div style={styles.historyStats}>
                                        <span>
                                            <Bus size={12} /> {incident.affected_buses?.length || 0}
                                        </span>
                                        <span>
                                            <Clock size={12} /> {Math.floor((incident.time_saved_seconds || 0) / 60)}m saved
                                        </span>
                                    </div>
                                    <span style={styles.historyTime}>
                                        {new Date(incident.resolved_at || incident.created_at).toLocaleTimeString()}
                                    </span>
                                </div>
                            ))}
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}

const styles = {
    container: {
        minHeight: '100vh',
        backgroundColor: '#0a0a0a',
        color: '#fff',
        padding: '24px'
    },
    header: {
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'flex-start',
        marginBottom: '24px'
    },
    title: {
        display: 'flex',
        alignItems: 'center',
        gap: '12px',
        fontSize: '28px',
        fontWeight: 'bold',
        margin: 0
    },
    subtitle: {
        color: '#888',
        marginTop: '8px'
    },
    headerActions: {
        display: 'flex',
        alignItems: 'center',
        gap: '16px'
    },
    connectionIndicator: {
        display: 'flex',
        alignItems: 'center',
        gap: '8px',
        padding: '8px 16px',
        borderRadius: '20px',
        fontSize: '13px',
        fontWeight: '500'
    },
    demoBtn: {
        display: 'flex',
        alignItems: 'center',
        gap: '8px',
        padding: '10px 20px',
        borderRadius: '8px',
        border: 'none',
        backgroundColor: '#ef4444',
        color: '#fff',
        cursor: 'pointer',
        fontWeight: '600'
    },
    statsBanner: {
        display: 'flex',
        justifyContent: 'space-around',
        padding: '20px',
        backgroundColor: '#111',
        borderRadius: '12px',
        marginBottom: '24px',
        border: '1px solid #222'
    },
    statItem: {
        textAlign: 'center'
    },
    statValue: {
        display: 'block',
        fontSize: '28px',
        fontWeight: 'bold',
        color: '#10b981'
    },
    statLabel: {
        fontSize: '12px',
        color: '#888'
    },
    grid: {
        display: 'grid',
        gridTemplateColumns: 'repeat(2, 1fr)',
        gap: '24px'
    },
    card: {
        backgroundColor: '#111',
        borderRadius: '12px',
        padding: '24px',
        border: '1px solid #222'
    },
    cardTitle: {
        display: 'flex',
        alignItems: 'center',
        gap: '8px',
        fontSize: '18px',
        fontWeight: '600',
        margin: 0,
        marginBottom: '20px'
    },
    empty: {
        textAlign: 'center',
        padding: '48px',
        color: '#888'
    },
    emptyHint: {
        fontSize: '12px',
        color: '#666'
    },
    emergencyList: {
        display: 'flex',
        flexDirection: 'column',
        gap: '16px'
    },
    emergencyCard: {
        padding: '16px',
        backgroundColor: '#0a0a0a',
        borderRadius: '12px',
        border: '2px solid',
        cursor: 'pointer',
        transition: 'transform 0.2s'
    },
    emergencyHeader: {
        display: 'flex',
        alignItems: 'center',
        gap: '12px',
        marginBottom: '12px'
    },
    emergencyIcon: {
        fontSize: '32px'
    },
    emergencyInfo: {
        flex: 1
    },
    emergencyType: {
        display: 'block',
        fontSize: '14px',
        fontWeight: '600'
    },
    emergencyId: {
        fontSize: '12px',
        color: '#888'
    },
    priorityBadge: {
        padding: '4px 12px',
        borderRadius: '12px',
        fontSize: '11px',
        fontWeight: '600',
        textTransform: 'uppercase'
    },
    emergencyDetails: {
        display: 'flex',
        gap: '20px',
        marginBottom: '12px'
    },
    detailRow: {
        display: 'flex',
        alignItems: 'center',
        gap: '6px',
        fontSize: '13px',
        color: '#888'
    },
    busStatus: {
        display: 'flex',
        gap: '16px',
        paddingTop: '12px',
        borderTop: '1px solid #222'
    },
    busCount: {
        display: 'flex',
        alignItems: 'center',
        gap: '6px',
        fontSize: '13px'
    },
    ackCount: {
        display: 'flex',
        alignItems: 'center',
        gap: '6px',
        fontSize: '13px',
        color: '#10b981'
    },
    busList: {
        display: 'flex',
        flexDirection: 'column',
        gap: '12px',
        maxHeight: '500px',
        overflowY: 'auto'
    },
    busCard: {
        padding: '12px',
        backgroundColor: '#0a0a0a',
        borderRadius: '8px',
        border: '1px solid #222'
    },
    busHeader: {
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '8px'
    },
    busId: {
        fontWeight: '600'
    },
    busInfo: {
        display: 'flex',
        gap: '16px',
        fontSize: '12px',
        color: '#888',
        marginBottom: '8px'
    },
    actionRequired: {
        display: 'flex',
        alignItems: 'center',
        gap: '8px',
        padding: '8px 12px',
        borderRadius: '6px',
        fontSize: '12px',
        fontWeight: '600',
        marginBottom: '8px'
    },
    busTime: {
        display: 'flex',
        alignItems: 'center',
        gap: '6px',
        fontSize: '11px',
        color: '#666'
    },
    historyList: {
        display: 'flex',
        flexDirection: 'column',
        gap: '8px'
    },
    historyItem: {
        display: 'flex',
        alignItems: 'center',
        gap: '16px',
        padding: '12px',
        backgroundColor: '#0a0a0a',
        borderRadius: '8px'
    },
    historyIcon: {
        fontSize: '24px'
    },
    historyInfo: {
        flex: 1
    },
    historyType: {
        fontWeight: '500'
    },
    historyDest: {
        fontSize: '12px',
        color: '#888'
    },
    historyStats: {
        display: 'flex',
        gap: '16px',
        fontSize: '12px',
        color: '#888'
    },
    historyTime: {
        fontSize: '12px',
        color: '#666'
    },
    emptyInline: {
        padding: '20px',
        textAlign: 'center',
        color: '#666'
    }
};
