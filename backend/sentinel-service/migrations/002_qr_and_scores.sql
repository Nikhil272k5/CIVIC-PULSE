-- migrations/002_qr_and_scores.sql
-- QR Validation and Driver Score tables

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- =============================================
-- QR Catalog (generated QR codes)
-- =============================================
CREATE TABLE IF NOT EXISTS qr_catalog (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    vehicle_id TEXT NOT NULL,
    trip_id TEXT NOT NULL,
    driver_id TEXT,
    route_id TEXT,
    issued_by TEXT,
    issued_at TIMESTAMPTZ DEFAULT now(),
    valid_from TIMESTAMPTZ NOT NULL,
    valid_until TIMESTAMPTZ NOT NULL,
    active BOOLEAN DEFAULT TRUE,
    signature TEXT NOT NULL,
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_qr_catalog_vehicle ON qr_catalog(vehicle_id);
CREATE INDEX IF NOT EXISTS idx_qr_catalog_trip ON qr_catalog(trip_id);
CREATE INDEX IF NOT EXISTS idx_qr_catalog_active ON qr_catalog(active, valid_until);

-- =============================================
-- QR Validations (passenger scans)
-- =============================================
CREATE TABLE IF NOT EXISTS qr_validations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    qr_id UUID REFERENCES qr_catalog(id) ON DELETE SET NULL,
    trip_id TEXT,
    vehicle_id TEXT,
    driver_id TEXT,
    route_id TEXT,
    passenger_hash TEXT NOT NULL,
    verified BOOLEAN DEFAULT FALSE,
    method TEXT CHECK (method IN ('onboard_qr', 'app', 'web')),
    location_lat DOUBLE PRECISION,
    location_lng DOUBLE PRECISION,
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_qr_validations_vehicle ON qr_validations(vehicle_id);
CREATE INDEX IF NOT EXISTS idx_qr_validations_driver ON qr_validations(driver_id);
CREATE INDEX IF NOT EXISTS idx_qr_validations_verified ON qr_validations(verified, created_at);
CREATE INDEX IF NOT EXISTS idx_qr_validations_time ON qr_validations(created_at DESC);

-- =============================================
-- Driver Credit Score (extended)
-- =============================================
CREATE TABLE IF NOT EXISTS driver_credit_score (
    driver_id TEXT PRIMARY KEY,
    total_score FLOAT DEFAULT 0,
    earnings_score FLOAT DEFAULT 0,
    savings_score FLOAT DEFAULT 0,
    behavior_score FLOAT DEFAULT 0,
    reliability_score FLOAT DEFAULT 0,
    accessibility_score FLOAT DEFAULT 0,
    qr_validations_count INT DEFAULT 0,
    positive_reviews_count INT DEFAULT 0,
    rank INT,
    monthly_target FLOAT DEFAULT 800,
    last_updated TIMESTAMPTZ DEFAULT now()
);

-- =============================================
-- Score Audit Log
-- =============================================
CREATE TABLE IF NOT EXISTS score_audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    driver_id TEXT NOT NULL,
    change_source TEXT NOT NULL,
    previous_score FLOAT,
    new_score FLOAT,
    delta FLOAT,
    component_affected TEXT,
    details JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_score_audit_driver ON score_audit_log(driver_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_score_audit_source ON score_audit_log(change_source);

-- =============================================
-- Driver Score History (timeseries)
-- =============================================
CREATE TABLE IF NOT EXISTS driver_score_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    driver_id TEXT NOT NULL,
    total_score FLOAT,
    breakdown JSONB,
    computed_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_score_history_driver ON driver_score_history(driver_id, computed_at DESC);

-- =============================================
-- Accessible Reviews (extended)
-- =============================================
CREATE TABLE IF NOT EXISTS accessible_reviews (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    driver_id TEXT,
    trip_id TEXT,
    vehicle_id TEXT,
    route_id TEXT,
    passenger_hash TEXT,
    verified BOOLEAN DEFAULT FALSE,
    qr_validation_id UUID REFERENCES qr_validations(id),
    disability_type TEXT,
    rating INT CHECK (rating >= 1 AND rating <= 5),
    checklist JSONB,
    text TEXT,
    sentiment_score FLOAT,
    aspects JSONB,
    media_refs JSONB,
    consent_given BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_reviews_driver ON accessible_reviews(driver_id);
CREATE INDEX IF NOT EXISTS idx_reviews_verified ON accessible_reviews(verified);

-- =============================================
-- Nudges (Beacon)
-- =============================================
CREATE TABLE IF NOT EXISTS nudges (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    vehicle_id TEXT,
    driver_id TEXT,
    trip_id TEXT,
    nudge_type TEXT NOT NULL,
    trigger_source TEXT,
    message TEXT,
    coaching_tip TEXT,
    priority TEXT DEFAULT 'normal',
    delivered BOOLEAN DEFAULT FALSE,
    delivered_at TIMESTAMPTZ,
    acknowledged BOOLEAN DEFAULT FALSE,
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_nudges_vehicle ON nudges(vehicle_id);
CREATE INDEX IF NOT EXISTS idx_nudges_driver ON nudges(driver_id);

-- =============================================
-- Driver Appeals
-- =============================================
CREATE TABLE IF NOT EXISTS driver_appeals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    driver_id TEXT NOT NULL,
    audit_log_id UUID REFERENCES score_audit_log(id),
    reason TEXT NOT NULL,
    status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    reviewed_by TEXT,
    reviewed_at TIMESTAMPTZ,
    resolution TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- =============================================
-- Score Configuration (admin tunable)
-- =============================================
CREATE TABLE IF NOT EXISTS score_config (
    key TEXT PRIMARY KEY,
    value JSONB NOT NULL,
    description TEXT,
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- Insert default weights
INSERT INTO score_config (key, value, description) VALUES
('weights', '{"earnings": 0.25, "savings": 0.15, "behavior": 0.30, "reliability": 0.15, "accessibility": 0.15}', 'Component weights for score calculation'),
('qr_base_value', '{"value": 2.0, "passenger_weight": 1.0}', 'Points per QR validation'),
('normalization_bounds', '{"earnings": {"min": 0, "max": 1000}, "savings": {"min": 0, "max": 100}, "behavior": {"min": 0, "max": 100}, "reliability": {"min": 0, "max": 100}, "accessibility": {"min": 0, "max": 100}}', 'Normalization bounds for components')
ON CONFLICT (key) DO NOTHING;

-- =============================================
-- Seed sample drivers
-- =============================================
INSERT INTO driver_credit_score (driver_id, total_score, earnings_score, savings_score, behavior_score, reliability_score, accessibility_score, rank)
VALUES
('DRV001', 782, 85, 72, 88, 91, 78, 1),
('DRV002', 745, 78, 68, 82, 85, 72, 2),
('DRV003', 698, 72, 65, 75, 78, 68, 3),
('DRV004', 654, 68, 58, 70, 72, 62, 4),
('DRV005', 612, 62, 52, 65, 68, 55, 5)
ON CONFLICT (driver_id) DO NOTHING;
