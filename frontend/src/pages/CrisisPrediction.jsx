import React, { useState, useEffect, useCallback } from 'react';
import { AlertTriangle, TrendingUp, TrendingDown, Eye, Shield, ChevronRight, RefreshCw, MapPin, Clock, Activity } from 'lucide-react';

const PREDICTION_URL = 'http://localhost:8012';

const RISK_COLORS = {
    low: '#10b981',
    medium: '#f59e0b',
    high: '#ef4444',
    critical: '#dc2626'
};

export default function CrisisPrediction() {
    const [heatmap, setHeatmap] = useState([]);
    const [alerts, setAlerts] = useState([]);
    const [selectedRoute, setSelectedRoute] = useState(null);
    const [routePrediction, setRoutePrediction] = useState(null);
    const [metrics, setMetrics] = useState(null);
    const [loading, setLoading] = useState(true);

    // Fetch data
    const fetchData = useCallback(async () => {
        try {
            const [heatmapRes, alertsRes, metricsRes] = await Promise.all([
                fetch(`${PREDICTION_URL}/predict/heatmap`),
                fetch(`${PREDICTION_URL}/predict/alerts?threshold=0.6`),
                fetch(`${PREDICTION_URL}/predict/metrics`)
            ]);

            setHeatmap((await heatmapRes.json()).heatmap || []);
            setAlerts((await alertsRes.json()).alerts || []);
            setMetrics(await metricsRes.json());
            setLoading(false);
        } catch (err) {
            console.error('Failed to fetch predictions:', err);
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        fetchData();
        const interval = setInterval(fetchData, 30000);
        return () => clearInterval(interval);
    }, [fetchData]);

    // Fetch route-specific prediction
    const fetchRoutePrediction = async (routeId) => {
        setSelectedRoute(routeId);
        try {
            const res = await fetch(`${PREDICTION_URL}/predict/route/${routeId}?days=5`);
            setRoutePrediction(await res.json());
        } catch (err) {
            console.error('Failed to fetch route prediction:', err);
        }
    };

    const triggerRetrain = async () => {
        try {
            await fetch(`${PREDICTION_URL}/predict/retrain`, { method: 'POST' });
            alert('Model retraining initiated');
        } catch (err) {
            console.error('Retrain failed:', err);
        }
    };

    if (loading) {
        return (
            <div style={styles.loading}>
                <Activity size={40} style={{ animation: 'spin 1s linear infinite' }} />
                <p>Loading predictions...</p>
            </div>
        );
    }

    return (
        <div style={styles.container}>
            <div style={styles.header}>
                <div>
                    <h1 style={styles.title}>
                        <AlertTriangle size={28} />
                        Crisis Prediction Dashboard
                    </h1>
                    <p style={styles.subtitle}>ML-powered 5-day behavioral crisis forecasting</p>
                </div>
                <div style={styles.headerActions}>
                    {metrics && (
                        <div style={styles.modelInfo}>
                            <span style={styles.modelVersion}>{metrics.model_version}</span>
                            <span style={styles.modelAccuracy}>F1: {(metrics.f1_score * 100).toFixed(0)}%</span>
                        </div>
                    )}
                    <button style={styles.retrainBtn} onClick={triggerRetrain}>
                        <RefreshCw size={16} />
                        Retrain Model
                    </button>
                </div>
            </div>

            {/* Alerts Banner */}
            {alerts.filter(a => a.probability >= 0.85).length > 0 && (
                <div style={styles.alertBanner}>
                    <AlertTriangle size={20} />
                    <span>
                        {alerts.filter(a => a.probability >= 0.85).length} critical alerts requiring immediate attention
                    </span>
                </div>
            )}

            <div style={styles.grid}>
                {/* Risk Heatmap */}
                <div style={styles.card}>
                    <h2 style={styles.cardTitle}>Route Risk Heatmap</h2>
                    <div style={styles.heatmapList}>
                        {heatmap.map(route => (
                            <div
                                key={route.route_id}
                                style={{
                                    ...styles.heatmapItem,
                                    borderLeftColor: RISK_COLORS[route.risk_level]
                                }}
                                onClick={() => fetchRoutePrediction(route.route_id)}
                            >
                                <div style={styles.routeInfo}>
                                    <span style={styles.routeId}>{route.route_id}</span>
                                    <span style={styles.routeName}>{route.route_name}</span>
                                </div>
                                <div style={styles.routeRisk}>
                                    <div style={styles.probability}>
                                        {(route.probability * 100).toFixed(0)}%
                                    </div>
                                    <span style={{
                                        ...styles.riskBadge,
                                        backgroundColor: `${RISK_COLORS[route.risk_level]}20`,
                                        color: RISK_COLORS[route.risk_level]
                                    }}>
                                        {route.risk_level}
                                    </span>
                                    {route.sentiment_trend === 'declining' ? (
                                        <TrendingDown size={16} color="#ef4444" />
                                    ) : route.sentiment_trend === 'improving' ? (
                                        <TrendingUp size={16} color="#10b981" />
                                    ) : (
                                        <Activity size={16} color="#888" />
                                    )}
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Active Alerts */}
                <div style={styles.card}>
                    <h2 style={styles.cardTitle}>Active Alerts</h2>
                    <div style={styles.alertsList}>
                        {alerts.length === 0 ? (
                            <div style={styles.empty}>
                                <Shield size={40} color="#10b981" />
                                <p>No high-risk alerts</p>
                            </div>
                        ) : (
                            alerts.slice(0, 8).map(alert => (
                                <div key={alert.alert_id} style={{
                                    ...styles.alertItem,
                                    borderLeftColor: RISK_COLORS[alert.severity]
                                }}>
                                    <div style={styles.alertHeader}>
                                        <span style={styles.alertRoute}>{alert.route_id}</span>
                                        <span style={{
                                            ...styles.alertProbability,
                                            color: RISK_COLORS[alert.severity]
                                        }}>
                                            {(alert.probability * 100).toFixed(0)}%
                                        </span>
                                    </div>
                                    <div style={styles.alertMeta}>
                                        <Clock size={12} />
                                        <span>{new Date(alert.predicted_date).toLocaleDateString()}</span>
                                    </div>
                                    <div style={styles.alertFactors}>
                                        {alert.factors.slice(0, 2).map((f, i) => (
                                            <span key={i} style={styles.factorChip}>{f}</span>
                                        ))}
                                    </div>
                                </div>
                            ))
                        )}
                    </div>
                </div>

                {/* Route Detail Panel */}
                <div style={{ ...styles.card, gridColumn: 'span 2' }}>
                    <h2 style={styles.cardTitle}>
                        {selectedRoute ? `Route ${selectedRoute} - 5 Day Forecast` : 'Select a route to view forecast'}
                    </h2>

                    {routePrediction ? (
                        <div style={styles.forecastContainer}>
                            {/* Summary */}
                            <div style={styles.forecastSummary}>
                                <div style={styles.summaryItem}>
                                    <span style={styles.summaryLabel}>Max Risk</span>
                                    <span style={{
                                        ...styles.summaryValue,
                                        color: routePrediction.summary.max_risk >= 0.65 ? '#ef4444' : '#10b981'
                                    }}>
                                        {(routePrediction.summary.max_risk * 100).toFixed(0)}%
                                    </span>
                                </div>
                                <div style={styles.summaryItem}>
                                    <span style={styles.summaryLabel}>Avg Risk</span>
                                    <span style={styles.summaryValue}>
                                        {(routePrediction.summary.avg_risk * 100).toFixed(0)}%
                                    </span>
                                </div>
                                <div style={styles.summaryItem}>
                                    <span style={styles.summaryLabel}>High Risk Days</span>
                                    <span style={{
                                        ...styles.summaryValue,
                                        color: routePrediction.summary.high_risk_days > 0 ? '#ef4444' : '#10b981'
                                    }}>
                                        {routePrediction.summary.high_risk_days}
                                    </span>
                                </div>
                            </div>

                            {/* Daily Predictions */}
                            <div style={styles.forecastDays}>
                                {routePrediction.predictions.map((pred, idx) => (
                                    <div key={idx} style={styles.dayCard}>
                                        <div style={styles.dayHeader}>
                                            <span style={styles.dayLabel}>Day {idx + 1}</span>
                                            <span style={{
                                                ...styles.dayRisk,
                                                color: RISK_COLORS[pred.risk_level]
                                            }}>
                                                {(pred.crisis_probability * 100).toFixed(0)}%
                                            </span>
                                        </div>
                                        <div style={{
                                            ...styles.riskBar,
                                            backgroundColor: `${RISK_COLORS[pred.risk_level]}20`
                                        }}>
                                            <div style={{
                                                ...styles.riskBarFill,
                                                width: `${pred.crisis_probability * 100}%`,
                                                backgroundColor: RISK_COLORS[pred.risk_level]
                                            }} />
                                        </div>
                                        <div style={styles.dayFactors}>
                                            {pred.contributing_factors.slice(0, 2).map((f, i) => (
                                                <span key={i} style={styles.smallChip}>{f}</span>
                                            ))}
                                        </div>
                                        {pred.crisis_probability >= 0.65 && (
                                            <div style={styles.interventions}>
                                                <span style={styles.interventionLabel}>Recommended:</span>
                                                {pred.recommended_interventions.slice(0, 2).map((int, i) => (
                                                    <span key={i} style={styles.interventionChip}>{int}</span>
                                                ))}
                                            </div>
                                        )}
                                    </div>
                                ))}
                            </div>
                        </div>
                    ) : (
                        <div style={styles.emptyForecast}>
                            <MapPin size={48} style={{ opacity: 0.3 }} />
                            <p>Click on a route in the heatmap to view detailed predictions</p>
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
    loading: {
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        height: '100vh',
        gap: '16px',
        color: '#888'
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
    modelInfo: {
        display: 'flex',
        gap: '12px',
        fontSize: '12px'
    },
    modelVersion: {
        padding: '4px 8px',
        backgroundColor: '#222',
        borderRadius: '4px',
        color: '#888'
    },
    modelAccuracy: {
        padding: '4px 8px',
        backgroundColor: '#10b98120',
        borderRadius: '4px',
        color: '#10b981'
    },
    retrainBtn: {
        display: 'flex',
        alignItems: 'center',
        gap: '8px',
        padding: '8px 16px',
        borderRadius: '6px',
        border: 'none',
        backgroundColor: '#333',
        color: '#fff',
        cursor: 'pointer'
    },
    alertBanner: {
        display: 'flex',
        alignItems: 'center',
        gap: '12px',
        padding: '16px',
        backgroundColor: '#ef444420',
        border: '1px solid #ef4444',
        borderRadius: '8px',
        marginBottom: '24px',
        color: '#ef4444'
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
        fontSize: '18px',
        fontWeight: '600',
        margin: 0,
        marginBottom: '20px'
    },
    heatmapList: {
        display: 'flex',
        flexDirection: 'column',
        gap: '8px',
        maxHeight: '400px',
        overflowY: 'auto'
    },
    heatmapItem: {
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        padding: '12px',
        backgroundColor: '#0a0a0a',
        borderRadius: '8px',
        borderLeft: '4px solid',
        cursor: 'pointer',
        transition: 'background-color 0.2s'
    },
    routeInfo: {
        display: 'flex',
        flexDirection: 'column',
        gap: '4px'
    },
    routeId: {
        fontSize: '14px',
        fontWeight: '600'
    },
    routeName: {
        fontSize: '12px',
        color: '#888'
    },
    routeRisk: {
        display: 'flex',
        alignItems: 'center',
        gap: '12px'
    },
    probability: {
        fontSize: '18px',
        fontWeight: 'bold'
    },
    riskBadge: {
        padding: '4px 8px',
        borderRadius: '4px',
        fontSize: '11px',
        fontWeight: '600',
        textTransform: 'uppercase'
    },
    alertsList: {
        display: 'flex',
        flexDirection: 'column',
        gap: '12px',
        maxHeight: '400px',
        overflowY: 'auto'
    },
    alertItem: {
        padding: '12px',
        backgroundColor: '#0a0a0a',
        borderRadius: '8px',
        borderLeft: '4px solid'
    },
    alertHeader: {
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '8px'
    },
    alertRoute: {
        fontWeight: '600'
    },
    alertProbability: {
        fontSize: '16px',
        fontWeight: 'bold'
    },
    alertMeta: {
        display: 'flex',
        alignItems: 'center',
        gap: '6px',
        fontSize: '12px',
        color: '#888',
        marginBottom: '8px'
    },
    alertFactors: {
        display: 'flex',
        flexWrap: 'wrap',
        gap: '6px'
    },
    factorChip: {
        padding: '4px 8px',
        backgroundColor: '#222',
        borderRadius: '4px',
        fontSize: '11px',
        color: '#888'
    },
    empty: {
        textAlign: 'center',
        padding: '48px',
        color: '#888'
    },
    forecastContainer: {},
    forecastSummary: {
        display: 'flex',
        gap: '24px',
        marginBottom: '24px',
        padding: '16px',
        backgroundColor: '#0a0a0a',
        borderRadius: '8px'
    },
    summaryItem: {
        display: 'flex',
        flexDirection: 'column',
        gap: '4px'
    },
    summaryLabel: {
        fontSize: '12px',
        color: '#888'
    },
    summaryValue: {
        fontSize: '24px',
        fontWeight: 'bold'
    },
    forecastDays: {
        display: 'grid',
        gridTemplateColumns: 'repeat(5, 1fr)',
        gap: '12px'
    },
    dayCard: {
        padding: '16px',
        backgroundColor: '#0a0a0a',
        borderRadius: '8px',
        border: '1px solid #222'
    },
    dayHeader: {
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '12px'
    },
    dayLabel: {
        fontSize: '14px',
        fontWeight: '600'
    },
    dayRisk: {
        fontSize: '18px',
        fontWeight: 'bold'
    },
    riskBar: {
        height: '8px',
        borderRadius: '4px',
        marginBottom: '12px',
        overflow: 'hidden'
    },
    riskBarFill: {
        height: '100%',
        borderRadius: '4px',
        transition: 'width 0.3s'
    },
    dayFactors: {
        display: 'flex',
        flexDirection: 'column',
        gap: '4px'
    },
    smallChip: {
        padding: '4px 6px',
        backgroundColor: '#222',
        borderRadius: '4px',
        fontSize: '10px',
        color: '#888'
    },
    interventions: {
        marginTop: '12px',
        paddingTop: '12px',
        borderTop: '1px solid #222'
    },
    interventionLabel: {
        display: 'block',
        fontSize: '11px',
        color: '#888',
        marginBottom: '6px'
    },
    interventionChip: {
        display: 'block',
        padding: '4px 6px',
        backgroundColor: '#10b98120',
        borderRadius: '4px',
        fontSize: '10px',
        color: '#10b981',
        marginBottom: '4px'
    },
    emptyForecast: {
        textAlign: 'center',
        padding: '60px',
        color: '#666'
    }
};
