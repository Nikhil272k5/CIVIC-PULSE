-- Sentinel AI Database Migrations
-- Version: 001
-- Description: Create tables for Sentinel NLP engine

-- ============================================
-- Table: sentinel_messages
-- Stores raw and processed messages
-- ============================================
CREATE TABLE IF NOT EXISTS sentinel_messages (
    message_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    text TEXT NOT NULL,
    source VARCHAR(50) NOT NULL DEFAULT 'api',  -- twitter, grievance, feedback, api
    vehicle_id VARCHAR(50),
    route_id VARCHAR(50),
    trip_id VARCHAR(100),
    lat DOUBLE PRECISION,
    lng DOUBLE PRECISION,
    place_id VARCHAR(100),  -- map-matched place
    stop_id VARCHAR(100),   -- map-matched BMTC stop
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    language_hint VARCHAR(20),  -- hi, en, kn, ta, hi+en
    detected_language VARCHAR(20),
    media_refs JSONB DEFAULT '[]',
    
    -- Processed fields
    processed JSONB,  -- Full analysis result
    severity VARCHAR(20),  -- low, medium, high
    confidence FLOAT,
    
    -- Status tracking
    status VARCHAR(20) DEFAULT 'pending',  -- pending, processing, processed, failed
    error_message TEXT,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    processed_at TIMESTAMPTZ,
    
    -- Indexes
    CONSTRAINT valid_severity CHECK (severity IN ('low', 'medium', 'high') OR severity IS NULL),
    CONSTRAINT valid_status CHECK (status IN ('pending', 'processing', 'processed', 'failed'))
);

-- ============================================
-- Table: sentinel_aspects
-- Stores aspect-level analysis
-- ============================================
CREATE TABLE IF NOT EXISTS sentinel_aspects (
    aspect_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id UUID NOT NULL REFERENCES sentinel_messages(message_id) ON DELETE CASCADE,
    
    -- Span information
    span TEXT NOT NULL,
    start_idx INTEGER NOT NULL,
    end_idx INTEGER NOT NULL,
    
    -- Classification
    aspect_type VARCHAR(50) NOT NULL,  -- ramp_deployment, driver_attitude, announcement, crowding, accessibility
    
    -- Sentiment analysis
    sentiment JSONB NOT NULL,  -- {polarity, intensity, prob}
    
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    CONSTRAINT valid_aspect_type CHECK (aspect_type IN (
        'ramp_deployment', 'driver_attitude', 'announcement', 
        'crowding', 'accessibility', 'safety', 'punctuality', 
        'cleanliness', 'fare', 'route', 'other'
    ))
);

-- ============================================
-- Table: sentinel_config
-- Runtime configuration (thresholds)
-- ============================================
CREATE TABLE IF NOT EXISTS sentinel_config (
    config_key VARCHAR(100) PRIMARY KEY,
    config_value JSONB NOT NULL,
    description TEXT,
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    updated_by VARCHAR(100)
);

-- Insert default thresholds
INSERT INTO sentinel_config (config_key, config_value, description) VALUES
('auto_alert_threshold', '{"confidence": 0.85, "severity": ["high"]}', 'Threshold for automatic alerts'),
('human_verify_threshold', '{"confidence_min": 0.6, "confidence_max": 0.85, "severity": ["medium", "high"]}', 'Threshold for human verification queue'),
('no_action_threshold', '{"confidence_max": 0.6}', 'Threshold for no action (training only)'),
('heatmap_decay', '{"decay_factor": 0.95, "window_hours": 24}', 'Time decay settings for heatmap'),
('anomaly_detection', '{"ewma_alpha": 0.3, "threshold_sigma": 2.5}', 'Anomaly detection parameters')
ON CONFLICT (config_key) DO NOTHING;

-- ============================================
-- Table: sentinel_labels
-- Active learning label queue
-- ============================================
CREATE TABLE IF NOT EXISTS sentinel_labels (
    label_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id UUID NOT NULL REFERENCES sentinel_messages(message_id) ON DELETE CASCADE,
    
    -- Original prediction
    predicted_aspects JSONB,
    predicted_severity VARCHAR(20),
    predicted_confidence FLOAT,
    
    -- Human corrections
    corrected_aspects JSONB,
    corrected_severity VARCHAR(20),
    is_verified BOOLEAN DEFAULT FALSE,
    
    -- Queue management
    priority INTEGER DEFAULT 0,  -- Higher = more urgent
    assigned_to VARCHAR(100),
    
    -- Status
    status VARCHAR(20) DEFAULT 'pending',  -- pending, in_progress, completed, skipped
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    
    CONSTRAINT valid_label_status CHECK (status IN ('pending', 'in_progress', 'completed', 'skipped'))
);

-- ============================================
-- Table: sentinel_alerts
-- Alert history and acknowledgements
-- ============================================
CREATE TABLE IF NOT EXISTS sentinel_alerts (
    alert_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id UUID NOT NULL REFERENCES sentinel_messages(message_id) ON DELETE CASCADE,
    
    -- Alert details
    alert_type VARCHAR(50) NOT NULL,  -- auto, manual
    severity VARCHAR(20) NOT NULL,
    confidence FLOAT NOT NULL,
    
    -- Location
    lat DOUBLE PRECISION,
    lng DOUBLE PRECISION,
    route_id VARCHAR(50),
    
    -- Status
    status VARCHAR(20) DEFAULT 'active',  -- active, acknowledged, resolved
    acknowledged_by VARCHAR(100),
    acknowledged_at TIMESTAMPTZ,
    resolution_notes TEXT,
    
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================
-- Indexes for performance
-- ============================================
CREATE INDEX IF NOT EXISTS idx_sentinel_messages_status ON sentinel_messages(status);
CREATE INDEX IF NOT EXISTS idx_sentinel_messages_severity ON sentinel_messages(severity);
CREATE INDEX IF NOT EXISTS idx_sentinel_messages_timestamp ON sentinel_messages(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_sentinel_messages_route ON sentinel_messages(route_id);
CREATE INDEX IF NOT EXISTS idx_sentinel_messages_location ON sentinel_messages(lat, lng);
CREATE INDEX IF NOT EXISTS idx_sentinel_messages_processed_at ON sentinel_messages(processed_at DESC);

CREATE INDEX IF NOT EXISTS idx_sentinel_aspects_message ON sentinel_aspects(message_id);
CREATE INDEX IF NOT EXISTS idx_sentinel_aspects_type ON sentinel_aspects(aspect_type);

CREATE INDEX IF NOT EXISTS idx_sentinel_labels_status ON sentinel_labels(status);
CREATE INDEX IF NOT EXISTS idx_sentinel_labels_priority ON sentinel_labels(priority DESC);

CREATE INDEX IF NOT EXISTS idx_sentinel_alerts_status ON sentinel_alerts(status);
CREATE INDEX IF NOT EXISTS idx_sentinel_alerts_created ON sentinel_alerts(created_at DESC);

-- ============================================
-- Model registry table
-- ============================================
CREATE TABLE IF NOT EXISTS sentinel_models (
    model_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    version VARCHAR(50) NOT NULL UNIQUE,
    model_path TEXT NOT NULL,
    
    -- Metrics
    aspect_f1 FLOAT,
    sentiment_f1 FLOAT,
    severity_precision FLOAT,
    calibration_temperature FLOAT,
    
    -- Status
    is_active BOOLEAN DEFAULT FALSE,
    
    -- Metadata
    trained_on_samples INTEGER,
    training_config JSONB,
    
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================
-- Daily metrics table for monitoring
-- ============================================
CREATE TABLE IF NOT EXISTS sentinel_metrics (
    date DATE PRIMARY KEY,
    
    -- Volume metrics
    total_messages INTEGER DEFAULT 0,
    processed_messages INTEGER DEFAULT 0,
    failed_messages INTEGER DEFAULT 0,
    
    -- Alert metrics
    auto_alerts INTEGER DEFAULT 0,
    human_verified INTEGER DEFAULT 0,
    
    -- Latency metrics (in milliseconds)
    avg_latency_ms FLOAT,
    p50_latency_ms FLOAT,
    p95_latency_ms FLOAT,
    
    -- Model metrics
    model_version VARCHAR(50),
    estimated_f1 FLOAT,
    
    -- Label queue
    label_backlog INTEGER DEFAULT 0,
    labels_completed INTEGER DEFAULT 0
);
