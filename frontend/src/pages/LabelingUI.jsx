import React, { useState, useEffect } from 'react';

const LabelingUI = () => {
    const [samples, setSamples] = useState([]);
    const [currentIndex, setCurrentIndex] = useState(0);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [stats, setStats] = useState({ total: 0, completed: 0 });

    // Aspect types
    const ASPECT_TYPES = [
        'ramp_deployment', 'driver_attitude', 'announcement', 'crowding',
        'accessibility', 'safety', 'punctuality', 'cleanliness', 'fare', 'route', 'other'
    ];

    const POLARITIES = ['positive', 'neutral', 'negative'];
    const INTENSITIES = ['mild', 'moderate', 'severe'];
    const SEVERITIES = ['low', 'medium', 'high'];

    // Current sample being labeled
    const currentSample = samples[currentIndex];

    // Corrections state
    const [corrections, setCorrections] = useState({
        aspects: [],
        severity: 'low',
        addedAspects: [],
        isVerified: false
    });

    // Fetch samples from API
    useEffect(() => {
        fetchSamples();
    }, []);

    const fetchSamples = async () => {
        setLoading(true);
        try {
            const response = await fetch('/sentinel/labels/queue?page=1&page_size=20');
            const data = await response.json();
            setSamples(data.items || []);
            setStats({ total: data.total_pending || 0, completed: 0 });
        } catch (error) {
            console.error('Failed to fetch samples:', error);
            // Load mock data for development
            setSamples(getMockSamples());
        }
        setLoading(false);
    };

    const getMockSamples = () => [
        {
            label_id: '1',
            message_id: 'msg-001',
            text: 'Bus driver bahut rude tha, wheelchair ramp deploy nahi kiya',
            predicted_aspects: [
                { span: 'bahut rude', aspect_type: 'driver_attitude', sentiment: { polarity: 'negative', intensity: 'severe', prob: 0.85 } },
                { span: 'wheelchair ramp deploy nahi', aspect_type: 'ramp_deployment', sentiment: { polarity: 'negative', intensity: 'severe', prob: 0.72 } }
            ],
            predicted_severity: 'high',
            predicted_confidence: 0.72,
            priority: 1,
            created_at: new Date().toISOString()
        },
        {
            label_id: '2',
            message_id: 'msg-002',
            text: 'No announcement at stops, missed my destination',
            predicted_aspects: [
                { span: 'No announcement', aspect_type: 'announcement', sentiment: { polarity: 'negative', intensity: 'moderate', prob: 0.68 } }
            ],
            predicted_severity: 'medium',
            predicted_confidence: 0.65,
            priority: 0,
            created_at: new Date().toISOString()
        },
        {
            label_id: '3',
            message_id: 'msg-003',
            text: 'Driver helped elderly passenger, very polite service',
            predicted_aspects: [
                { span: 'helped elderly passenger', aspect_type: 'accessibility', sentiment: { polarity: 'positive', intensity: 'moderate', prob: 0.78 } },
                { span: 'very polite', aspect_type: 'driver_attitude', sentiment: { polarity: 'positive', intensity: 'moderate', prob: 0.82 } }
            ],
            predicted_severity: 'low',
            predicted_confidence: 0.68,
            priority: 0,
            created_at: new Date().toISOString()
        }
    ];

    // Initialize corrections when sample changes
    useEffect(() => {
        if (currentSample) {
            setCorrections({
                aspects: currentSample.predicted_aspects.map(a => ({
                    ...a,
                    corrected: false,
                    deleted: false
                })),
                severity: currentSample.predicted_severity,
                addedAspects: [],
                isVerified: false
            });
        }
    }, [currentIndex, samples]);

    // Update aspect
    const updateAspect = (index, field, value) => {
        const newAspects = [...corrections.aspects];
        if (field.includes('.')) {
            const [parent, child] = field.split('.');
            newAspects[index] = {
                ...newAspects[index],
                [parent]: { ...newAspects[index][parent], [child]: value },
                corrected: true
            };
        } else {
            newAspects[index] = { ...newAspects[index], [field]: value, corrected: true };
        }
        setCorrections({ ...corrections, aspects: newAspects });
    };

    // Toggle delete aspect
    const toggleDeleteAspect = (index) => {
        const newAspects = [...corrections.aspects];
        newAspects[index] = { ...newAspects[index], deleted: !newAspects[index].deleted };
        setCorrections({ ...corrections, aspects: newAspects });
    };

    // Add new aspect
    const addNewAspect = () => {
        setCorrections({
            ...corrections,
            addedAspects: [
                ...corrections.addedAspects,
                {
                    span: '',
                    aspect_type: 'other',
                    sentiment: { polarity: 'neutral', intensity: 'mild', prob: 1.0 },
                    isNew: true
                }
            ]
        });
    };

    // Update added aspect
    const updateAddedAspect = (index, field, value) => {
        const newAspects = [...corrections.addedAspects];
        if (field.includes('.')) {
            const [parent, child] = field.split('.');
            newAspects[index] = {
                ...newAspects[index],
                [parent]: { ...newAspects[index][parent], [child]: value }
            };
        } else {
            newAspects[index] = { ...newAspects[index], [field]: value };
        }
        setCorrections({ ...corrections, addedAspects: newAspects });
    };

    // Remove added aspect
    const removeAddedAspect = (index) => {
        setCorrections({
            ...corrections,
            addedAspects: corrections.addedAspects.filter((_, i) => i !== index)
        });
    };

    // Submit corrections
    const submitLabel = async (verified) => {
        setSaving(true);

        // Collect all aspects (excluding deleted)
        const finalAspects = [
            ...corrections.aspects.filter(a => !a.deleted).map(({ corrected, deleted, ...rest }) => rest),
            ...corrections.addedAspects.map(({ isNew, ...rest }) => rest)
        ];

        const submission = {
            message_id: currentSample.message_id,
            corrected_aspects: finalAspects,
            corrected_severity: corrections.severity,
            is_verified: verified
        };

        try {
            await fetch('/sentinel/labels/submit', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(submission)
            });

            setStats(prev => ({ ...prev, completed: prev.completed + 1 }));

            // Move to next sample
            if (currentIndex < samples.length - 1) {
                setCurrentIndex(currentIndex + 1);
            } else {
                // Fetch more samples
                fetchSamples();
                setCurrentIndex(0);
            }
        } catch (error) {
            console.error('Failed to submit label:', error);
            alert('Failed to save. Please try again.');
        }

        setSaving(false);
    };

    // Skip current sample
    const skipSample = () => {
        if (currentIndex < samples.length - 1) {
            setCurrentIndex(currentIndex + 1);
        }
    };

    if (loading) {
        return (
            <div style={styles.container}>
                <div style={styles.loading}>Loading samples...</div>
            </div>
        );
    }

    if (!currentSample) {
        return (
            <div style={styles.container}>
                <div style={styles.empty}>
                    <h2>🎉 No samples to label!</h2>
                    <p>All items have been reviewed. Check back later.</p>
                    <button style={styles.button} onClick={fetchSamples}>Refresh</button>
                </div>
            </div>
        );
    }

    return (
        <div style={styles.container}>
            {/* Header */}
            <div style={styles.header}>
                <h1 style={styles.title}>🏷️ Sentinel Labeling UI</h1>
                <div style={styles.stats}>
                    <span>Progress: {stats.completed} / {stats.total}</span>
                    <span>Sample {currentIndex + 1} of {samples.length}</span>
                </div>
            </div>

            {/* Main Content */}
            <div style={styles.mainContent}>
                {/* Text Section */}
                <div style={styles.section}>
                    <h3 style={styles.sectionTitle}>📝 Message Text</h3>
                    <div style={styles.textBox}>{currentSample.text}</div>
                    <div style={styles.metadata}>
                        <span>Confidence: {(currentSample.predicted_confidence * 100).toFixed(0)}%</span>
                        <span>Priority: {currentSample.priority === 1 ? '🔴 High' : '🟡 Normal'}</span>
                    </div>
                </div>

                {/* Aspects Section */}
                <div style={styles.section}>
                    <h3 style={styles.sectionTitle}>🎯 Predicted Aspects</h3>

                    {corrections.aspects.map((aspect, index) => (
                        <div
                            key={index}
                            style={{
                                ...styles.aspectCard,
                                opacity: aspect.deleted ? 0.5 : 1,
                                borderColor: aspect.corrected ? '#10b981' : '#333'
                            }}
                        >
                            <div style={styles.aspectHeader}>
                                <span style={styles.spanHighlight}>"{aspect.span}"</span>
                                <button
                                    style={styles.deleteBtn}
                                    onClick={() => toggleDeleteAspect(index)}
                                >
                                    {aspect.deleted ? '↩️ Restore' : '🗑️'}
                                </button>
                            </div>

                            <div style={styles.aspectFields}>
                                <div style={styles.field}>
                                    <label>Type:</label>
                                    <select
                                        value={aspect.aspect_type}
                                        onChange={(e) => updateAspect(index, 'aspect_type', e.target.value)}
                                        style={styles.select}
                                        disabled={aspect.deleted}
                                    >
                                        {ASPECT_TYPES.map(t => (
                                            <option key={t} value={t}>{t.replace('_', ' ')}</option>
                                        ))}
                                    </select>
                                </div>

                                <div style={styles.field}>
                                    <label>Polarity:</label>
                                    <select
                                        value={aspect.sentiment.polarity}
                                        onChange={(e) => updateAspect(index, 'sentiment.polarity', e.target.value)}
                                        style={styles.select}
                                        disabled={aspect.deleted}
                                    >
                                        {POLARITIES.map(p => (
                                            <option key={p} value={p}>{p}</option>
                                        ))}
                                    </select>
                                </div>

                                <div style={styles.field}>
                                    <label>Intensity:</label>
                                    <select
                                        value={aspect.sentiment.intensity}
                                        onChange={(e) => updateAspect(index, 'sentiment.intensity', e.target.value)}
                                        style={styles.select}
                                        disabled={aspect.deleted}
                                    >
                                        {INTENSITIES.map(i => (
                                            <option key={i} value={i}>{i}</option>
                                        ))}
                                    </select>
                                </div>

                                <div style={styles.field}>
                                    <span style={styles.prob}>
                                        Prob: {(aspect.sentiment.prob * 100).toFixed(0)}%
                                    </span>
                                </div>
                            </div>
                        </div>
                    ))}

                    {/* Added Aspects */}
                    {corrections.addedAspects.map((aspect, index) => (
                        <div key={`new-${index}`} style={{ ...styles.aspectCard, borderColor: '#10b981' }}>
                            <div style={styles.aspectHeader}>
                                <input
                                    type="text"
                                    placeholder="Enter span text..."
                                    value={aspect.span}
                                    onChange={(e) => updateAddedAspect(index, 'span', e.target.value)}
                                    style={styles.input}
                                />
                                <button
                                    style={styles.deleteBtn}
                                    onClick={() => removeAddedAspect(index)}
                                >
                                    🗑️
                                </button>
                            </div>

                            <div style={styles.aspectFields}>
                                <div style={styles.field}>
                                    <label>Type:</label>
                                    <select
                                        value={aspect.aspect_type}
                                        onChange={(e) => updateAddedAspect(index, 'aspect_type', e.target.value)}
                                        style={styles.select}
                                    >
                                        {ASPECT_TYPES.map(t => (
                                            <option key={t} value={t}>{t.replace('_', ' ')}</option>
                                        ))}
                                    </select>
                                </div>

                                <div style={styles.field}>
                                    <label>Polarity:</label>
                                    <select
                                        value={aspect.sentiment.polarity}
                                        onChange={(e) => updateAddedAspect(index, 'sentiment.polarity', e.target.value)}
                                        style={styles.select}
                                    >
                                        {POLARITIES.map(p => (
                                            <option key={p} value={p}>{p}</option>
                                        ))}
                                    </select>
                                </div>

                                <div style={styles.field}>
                                    <label>Intensity:</label>
                                    <select
                                        value={aspect.sentiment.intensity}
                                        onChange={(e) => updateAddedAspect(index, 'sentiment.intensity', e.target.value)}
                                        style={styles.select}
                                    >
                                        {INTENSITIES.map(i => (
                                            <option key={i} value={i}>{i}</option>
                                        ))}
                                    </select>
                                </div>
                            </div>
                        </div>
                    ))}

                    <button style={styles.addBtn} onClick={addNewAspect}>
                        ➕ Add Missing Aspect
                    </button>
                </div>

                {/* Severity Section */}
                <div style={styles.section}>
                    <h3 style={styles.sectionTitle}>⚠️ Severity Level</h3>
                    <div style={styles.severityButtons}>
                        {SEVERITIES.map(s => (
                            <button
                                key={s}
                                style={{
                                    ...styles.severityBtn,
                                    backgroundColor: corrections.severity === s ?
                                        (s === 'high' ? '#ef4444' : s === 'medium' ? '#f59e0b' : '#10b981') : '#333'
                                }}
                                onClick={() => setCorrections({ ...corrections, severity: s })}
                            >
                                {s.toUpperCase()}
                            </button>
                        ))}
                    </div>
                </div>

                {/* Actions */}
                <div style={styles.actions}>
                    <button
                        style={{ ...styles.button, backgroundColor: '#6b7280' }}
                        onClick={skipSample}
                    >
                        ⏭️ Skip
                    </button>
                    <button
                        style={{ ...styles.button, backgroundColor: '#f59e0b' }}
                        onClick={() => submitLabel(false)}
                        disabled={saving}
                    >
                        💾 Save & Next
                    </button>
                    <button
                        style={{ ...styles.button, backgroundColor: '#10b981' }}
                        onClick={() => submitLabel(true)}
                        disabled={saving}
                    >
                        ✅ Verify & Save
                    </button>
                </div>
            </div>
        </div>
    );
};

// Styles
const styles = {
    container: {
        minHeight: '100vh',
        backgroundColor: '#0f0f0f',
        color: '#fff',
        padding: '20px',
        fontFamily: 'system-ui, sans-serif'
    },
    header: {
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '20px',
        borderBottom: '1px solid #333',
        paddingBottom: '15px'
    },
    title: {
        margin: 0,
        fontSize: '24px'
    },
    stats: {
        display: 'flex',
        gap: '20px',
        color: '#888'
    },
    mainContent: {
        maxWidth: '900px',
        margin: '0 auto'
    },
    section: {
        backgroundColor: '#1a1a1a',
        borderRadius: '12px',
        padding: '20px',
        marginBottom: '20px'
    },
    sectionTitle: {
        margin: '0 0 15px 0',
        fontSize: '18px',
        color: '#10b981'
    },
    textBox: {
        backgroundColor: '#0f0f0f',
        padding: '15px',
        borderRadius: '8px',
        fontSize: '16px',
        lineHeight: '1.6',
        border: '1px solid #333'
    },
    metadata: {
        display: 'flex',
        gap: '20px',
        marginTop: '10px',
        color: '#888',
        fontSize: '14px'
    },
    aspectCard: {
        backgroundColor: '#0f0f0f',
        borderRadius: '8px',
        padding: '15px',
        marginBottom: '10px',
        border: '2px solid #333'
    },
    aspectHeader: {
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        marginBottom: '10px'
    },
    spanHighlight: {
        backgroundColor: '#10b98130',
        padding: '4px 8px',
        borderRadius: '4px',
        color: '#10b981'
    },
    deleteBtn: {
        background: 'none',
        border: 'none',
        cursor: 'pointer',
        fontSize: '16px'
    },
    aspectFields: {
        display: 'flex',
        gap: '15px',
        flexWrap: 'wrap'
    },
    field: {
        display: 'flex',
        flexDirection: 'column',
        gap: '5px'
    },
    select: {
        backgroundColor: '#1a1a1a',
        color: '#fff',
        border: '1px solid #333',
        borderRadius: '6px',
        padding: '8px 12px',
        cursor: 'pointer'
    },
    input: {
        backgroundColor: '#1a1a1a',
        color: '#fff',
        border: '1px solid #333',
        borderRadius: '6px',
        padding: '8px 12px',
        flex: 1
    },
    prob: {
        color: '#888',
        fontSize: '14px',
        marginTop: '20px'
    },
    addBtn: {
        backgroundColor: '#1a1a1a',
        color: '#10b981',
        border: '2px dashed #333',
        borderRadius: '8px',
        padding: '12px',
        width: '100%',
        cursor: 'pointer',
        fontSize: '14px',
        marginTop: '10px'
    },
    severityButtons: {
        display: 'flex',
        gap: '10px'
    },
    severityBtn: {
        flex: 1,
        padding: '12px',
        border: 'none',
        borderRadius: '8px',
        cursor: 'pointer',
        color: '#fff',
        fontWeight: 'bold',
        fontSize: '14px'
    },
    actions: {
        display: 'flex',
        gap: '10px',
        marginTop: '20px'
    },
    button: {
        flex: 1,
        padding: '15px',
        border: 'none',
        borderRadius: '8px',
        cursor: 'pointer',
        color: '#fff',
        fontWeight: 'bold',
        fontSize: '16px'
    },
    loading: {
        textAlign: 'center',
        padding: '100px',
        fontSize: '18px',
        color: '#888'
    },
    empty: {
        textAlign: 'center',
        padding: '100px'
    }
};

export default LabelingUI;
