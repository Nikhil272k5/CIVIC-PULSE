import React, { useState, useEffect, useCallback } from 'react';
import { Play, Settings, Loader, BarChart2, Users, DollarSign, TrendingUp, RefreshCw, ChevronRight } from 'lucide-react';

const DIGITAL_TWIN_URL = 'http://localhost:8011';

const INTERVENTION_COLORS = {
    driver_training: '#3b82f6',
    qr_incentive: '#10b981',
    route_optimization: '#8b5cf6',
    budget_allocation: '#f59e0b',
    awareness_campaign: '#ec4899'
};

export default function DigitalTwin() {
    const [scenarios, setScenarios] = useState([]);
    const [selectedScenario, setSelectedScenario] = useState(null);
    const [simulations, setSimulations] = useState([]);
    const [activeSimulation, setActiveSimulation] = useState(null);
    const [isRunning, setIsRunning] = useState(false);
    const [params, setParams] = useState({
        scenario_name: 'My Simulation',
        duration_days: 30,
        intervention_type: 'driver_training',
        affected_buses: 50,
        intervention_quality: 0.75,
        budget: 500000,
        passenger_count: 10000
    });

    // Fetch available scenarios
    useEffect(() => {
        fetch(`${DIGITAL_TWIN_URL}/twin/scenarios`)
            .then(res => res.json())
            .then(data => setScenarios(data.scenarios || []))
            .catch(err => console.error('Failed to load scenarios:', err));
    }, []);

    // Fetch simulation history
    const fetchHistory = useCallback(() => {
        fetch(`${DIGITAL_TWIN_URL}/twin/history?limit=10`)
            .then(res => res.json())
            .then(data => setSimulations(data.simulations || []))
            .catch(err => console.error('Failed to load history:', err));
    }, []);

    useEffect(() => {
        fetchHistory();
        const interval = setInterval(fetchHistory, 5000);
        return () => clearInterval(interval);
    }, [fetchHistory]);

    // Poll active simulation
    useEffect(() => {
        if (!activeSimulation) return;

        const poll = setInterval(() => {
            fetch(`${DIGITAL_TWIN_URL}/twin/results/${activeSimulation}`)
                .then(res => res.json())
                .then(data => {
                    if (data.status === 'completed') {
                        setIsRunning(false);
                        setActiveSimulation(null);
                        fetchHistory();
                    }
                })
                .catch(err => console.error('Poll error:', err));
        }, 1000);

        return () => clearInterval(poll);
    }, [activeSimulation, fetchHistory]);

    const runSimulation = async () => {
        setIsRunning(true);
        try {
            const res = await fetch(`${DIGITAL_TWIN_URL}/twin/simulate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(params)
            });
            const data = await res.json();
            setActiveSimulation(data.simulation_id);
        } catch (err) {
            console.error('Simulation failed:', err);
            setIsRunning(false);
        }
    };

    const selectScenarioTemplate = (scenario) => {
        setSelectedScenario(scenario);
        setParams(prev => ({
            ...prev,
            scenario_name: scenario.name,
            intervention_type: scenario.intervention_type,
            budget: scenario.recommended_budget,
            duration_days: scenario.expected_duration_days
        }));
    };

    return (
        <div style={styles.container}>
            <div style={styles.header}>
                <h1 style={styles.title}>
                    <Settings size={28} />
                    Digital Twin Simulator
                </h1>
                <p style={styles.subtitle}>Run "what-if" scenarios before real deployment</p>
            </div>

            <div style={styles.grid}>
                {/* Scenario Templates */}
                <div style={styles.card}>
                    <h2 style={styles.cardTitle}>Scenario Templates</h2>
                    <div style={styles.scenarioList}>
                        {scenarios.map(scenario => (
                            <div
                                key={scenario.id}
                                style={{
                                    ...styles.scenarioItem,
                                    borderColor: selectedScenario?.id === scenario.id ? '#10b981' : '#333',
                                    backgroundColor: selectedScenario?.id === scenario.id ? '#10b98110' : 'transparent'
                                }}
                                onClick={() => selectScenarioTemplate(scenario)}
                            >
                                <div style={styles.scenarioHeader}>
                                    <span style={{
                                        ...styles.badge,
                                        backgroundColor: INTERVENTION_COLORS[scenario.intervention_type]
                                    }}>
                                        {scenario.intervention_type.replace('_', ' ')}
                                    </span>
                                </div>
                                <h3 style={styles.scenarioName}>{scenario.name}</h3>
                                <p style={styles.scenarioDesc}>{scenario.description}</p>
                                <div style={styles.scenarioMeta}>
                                    <span>₹{(scenario.recommended_budget / 100000).toFixed(1)}L</span>
                                    <span>{scenario.expected_duration_days} days</span>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Configuration Panel */}
                <div style={styles.card}>
                    <h2 style={styles.cardTitle}>Simulation Parameters</h2>

                    <div style={styles.formGroup}>
                        <label style={styles.label}>Scenario Name</label>
                        <input
                            type="text"
                            value={params.scenario_name}
                            onChange={e => setParams(p => ({ ...p, scenario_name: e.target.value }))}
                            style={styles.input}
                        />
                    </div>

                    <div style={styles.formGroup}>
                        <label style={styles.label}>Duration (Days)</label>
                        <input
                            type="range"
                            min="7"
                            max="90"
                            value={params.duration_days}
                            onChange={e => setParams(p => ({ ...p, duration_days: parseInt(e.target.value) }))}
                            style={styles.slider}
                        />
                        <span style={styles.sliderValue}>{params.duration_days} days</span>
                    </div>

                    <div style={styles.formGroup}>
                        <label style={styles.label}>Intervention Quality</label>
                        <input
                            type="range"
                            min="0.1"
                            max="1"
                            step="0.05"
                            value={params.intervention_quality}
                            onChange={e => setParams(p => ({ ...p, intervention_quality: parseFloat(e.target.value) }))}
                            style={styles.slider}
                        />
                        <span style={styles.sliderValue}>{(params.intervention_quality * 100).toFixed(0)}%</span>
                    </div>

                    <div style={styles.formGroup}>
                        <label style={styles.label}>Budget (₹)</label>
                        <input
                            type="number"
                            value={params.budget}
                            onChange={e => setParams(p => ({ ...p, budget: parseInt(e.target.value) }))}
                            style={styles.input}
                            step="50000"
                        />
                    </div>

                    <div style={styles.formGroup}>
                        <label style={styles.label}>Affected Buses</label>
                        <input
                            type="number"
                            value={params.affected_buses}
                            onChange={e => setParams(p => ({ ...p, affected_buses: parseInt(e.target.value) }))}
                            style={styles.input}
                            min="1"
                            max="100"
                        />
                    </div>

                    <button
                        style={{
                            ...styles.runButton,
                            opacity: isRunning ? 0.7 : 1
                        }}
                        onClick={runSimulation}
                        disabled={isRunning}
                    >
                        {isRunning ? (
                            <>
                                <Loader size={20} className="animate-spin" />
                                Running Simulation...
                            </>
                        ) : (
                            <>
                                <Play size={20} />
                                Run Simulation
                            </>
                        )}
                    </button>
                </div>

                {/* Results Panel */}
                <div style={{ ...styles.card, gridColumn: 'span 2' }}>
                    <div style={styles.cardHeader}>
                        <h2 style={styles.cardTitle}>Simulation Results</h2>
                        <button style={styles.refreshBtn} onClick={fetchHistory}>
                            <RefreshCw size={16} />
                        </button>
                    </div>

                    {simulations.length === 0 ? (
                        <div style={styles.empty}>
                            <BarChart2 size={48} style={{ opacity: 0.3 }} />
                            <p>No simulations yet. Run one above!</p>
                        </div>
                    ) : (
                        <div style={styles.resultsList}>
                            {simulations.map(sim => (
                                <div key={sim.simulation_id} style={styles.resultCard}>
                                    <div style={styles.resultHeader}>
                                        <h3 style={styles.resultName}>{sim.scenario_name}</h3>
                                        <span style={{
                                            ...styles.statusBadge,
                                            backgroundColor: sim.status === 'completed' ? '#10b98120' : '#f59e0b20',
                                            color: sim.status === 'completed' ? '#10b981' : '#f59e0b'
                                        }}>
                                            {sim.status}
                                        </span>
                                    </div>

                                    {sim.status === 'completed' && (
                                        <div style={styles.metricsGrid}>
                                            <div style={styles.metric}>
                                                <TrendingUp size={16} color="#10b981" />
                                                <div>
                                                    <span style={styles.metricValue}>+{sim.accessibility_score_change}%</span>
                                                    <span style={styles.metricLabel}>Accessibility</span>
                                                </div>
                                            </div>
                                            <div style={styles.metric}>
                                                <BarChart2 size={16} color="#3b82f6" />
                                                <div>
                                                    <span style={styles.metricValue}>+{sim.sentiment_improvement}%</span>
                                                    <span style={styles.metricLabel}>Sentiment</span>
                                                </div>
                                            </div>
                                            <div style={styles.metric}>
                                                <DollarSign size={16} color="#f59e0b" />
                                                <div>
                                                    <span style={styles.metricValue}>₹{(sim.friction_cost_reduction / 1000).toFixed(0)}K</span>
                                                    <span style={styles.metricLabel}>Savings</span>
                                                </div>
                                            </div>
                                            <div style={styles.metric}>
                                                <Users size={16} color="#8b5cf6" />
                                                <div>
                                                    <span style={styles.metricValue}>+{sim.positive_qr_validations}</span>
                                                    <span style={styles.metricLabel}>QR Validations</span>
                                                </div>
                                            </div>
                                        </div>
                                    )}

                                    {sim.status === 'running' && (
                                        <div style={styles.progressBar}>
                                            <div style={{
                                                ...styles.progressFill,
                                                width: `${(sim.progress || 0) * 100}%`
                                            }} />
                                        </div>
                                    )}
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
        marginBottom: '32px'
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
    cardHeader: {
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '20px'
    },
    cardTitle: {
        fontSize: '18px',
        fontWeight: '600',
        margin: 0,
        marginBottom: '20px'
    },
    scenarioList: {
        display: 'flex',
        flexDirection: 'column',
        gap: '12px'
    },
    scenarioItem: {
        padding: '16px',
        borderRadius: '8px',
        border: '2px solid #333',
        cursor: 'pointer',
        transition: 'all 0.2s'
    },
    scenarioHeader: {
        marginBottom: '8px'
    },
    badge: {
        padding: '4px 8px',
        borderRadius: '4px',
        fontSize: '11px',
        fontWeight: '600',
        textTransform: 'uppercase'
    },
    scenarioName: {
        fontSize: '16px',
        fontWeight: '600',
        margin: '8px 0'
    },
    scenarioDesc: {
        fontSize: '13px',
        color: '#888',
        margin: 0
    },
    scenarioMeta: {
        display: 'flex',
        gap: '16px',
        marginTop: '12px',
        fontSize: '12px',
        color: '#666'
    },
    formGroup: {
        marginBottom: '20px'
    },
    label: {
        display: 'block',
        fontSize: '13px',
        color: '#888',
        marginBottom: '8px'
    },
    input: {
        width: '100%',
        padding: '12px',
        borderRadius: '8px',
        border: '1px solid #333',
        backgroundColor: '#0a0a0a',
        color: '#fff',
        fontSize: '14px'
    },
    slider: {
        width: '100%',
        marginBottom: '4px'
    },
    sliderValue: {
        fontSize: '13px',
        color: '#10b981'
    },
    runButton: {
        width: '100%',
        padding: '14px',
        borderRadius: '8px',
        border: 'none',
        backgroundColor: '#10b981',
        color: '#fff',
        fontSize: '16px',
        fontWeight: '600',
        cursor: 'pointer',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: '8px'
    },
    refreshBtn: {
        padding: '8px',
        borderRadius: '6px',
        border: 'none',
        backgroundColor: '#222',
        color: '#888',
        cursor: 'pointer'
    },
    empty: {
        textAlign: 'center',
        padding: '48px',
        color: '#666'
    },
    resultsList: {
        display: 'flex',
        flexDirection: 'column',
        gap: '16px'
    },
    resultCard: {
        padding: '20px',
        borderRadius: '8px',
        backgroundColor: '#0a0a0a',
        border: '1px solid #222'
    },
    resultHeader: {
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '16px'
    },
    resultName: {
        fontSize: '16px',
        fontWeight: '600',
        margin: 0
    },
    statusBadge: {
        padding: '4px 12px',
        borderRadius: '12px',
        fontSize: '12px',
        fontWeight: '500'
    },
    metricsGrid: {
        display: 'grid',
        gridTemplateColumns: 'repeat(4, 1fr)',
        gap: '16px'
    },
    metric: {
        display: 'flex',
        alignItems: 'center',
        gap: '12px'
    },
    metricValue: {
        display: 'block',
        fontSize: '18px',
        fontWeight: 'bold'
    },
    metricLabel: {
        display: 'block',
        fontSize: '11px',
        color: '#888'
    },
    progressBar: {
        height: '6px',
        borderRadius: '3px',
        backgroundColor: '#222',
        overflow: 'hidden'
    },
    progressFill: {
        height: '100%',
        backgroundColor: '#10b981',
        transition: 'width 0.3s ease'
    }
};
