-- Trips, observed route points, hidden ground truth, threat events and incident reports (plan item D24).
-- Additive only: no original table is changed. Trip data is SYNTHETIC (synthetic/generator.py); see docs/enhancement/02_synthetic_data_method.md.
-- Observed data and ground truth are kept apart so that detection code reads only Trip_Route_Point.
CREATE TABLE IF NOT EXISTS Trip (
    trip_id VARCHAR(20) NOT NULL,
    shipment_id VARCHAR(100) NOT NULL,
    data_source VARCHAR(40) NOT NULL DEFAULT 'SYNTHETIC_V1',
    generator_version VARCHAR(20) NOT NULL,
    seed INT NOT NULL,
    scenario VARCHAR(30) NOT NULL COMMENT 'injected scenario = ground-truth label, not a detector output',
    departed_at DATETIME NOT NULL,
    sample_interval_min INT NOT NULL,
    sample_count INT NOT NULL,
    road_km DOUBLE NOT NULL,
    avg_speed_kmh DOUBLE NOT NULL,
    onset_step INT NULL,
    end_step INT NULL,
    first_true_breach_step INT NULL,
    PRIMARY KEY (trip_id),
    UNIQUE KEY uq_trip_shipment (shipment_id),
    FOREIGN KEY (shipment_id) REFERENCES Shipment (shipment_id)
);
CREATE TABLE IF NOT EXISTS Trip_Route_Point (
    trip_id VARCHAR(20) NOT NULL,
    step INT NOT NULL,
    recorded_at DATETIME NOT NULL,
    lat_obs DOUBLE NULL,
    lng_obs DOUBLE NULL,
    temp_obs_c DOUBLE NULL,
    humidity_obs_pct DOUBLE NULL,
    light_obs_lux DOUBLE NULL,
    shock_obs_g DOUBLE NULL,
    moving TINYINT(1) NOT NULL,
    PRIMARY KEY (trip_id, step),
    FOREIGN KEY (trip_id) REFERENCES Trip (trip_id)
);
CREATE TABLE IF NOT EXISTS Trip_Ground_Truth (
    trip_id VARCHAR(20) NOT NULL,
    step INT NOT NULL,
    lat_true DOUBLE NOT NULL,
    lng_true DOUBLE NOT NULL,
    temp_true_c DOUBLE NOT NULL,
    door_open_true TINYINT(1) NOT NULL,
    cooling_on_true TINYINT(1) NOT NULL,
    label VARCHAR(30) NOT NULL,
    attack_active TINYINT(1) NOT NULL,
    true_breach TINYINT(1) NOT NULL,
    PRIMARY KEY (trip_id, step),
    FOREIGN KEY (trip_id) REFERENCES Trip (trip_id)
);
CREATE TABLE IF NOT EXISTS Incident_Report (
    incident_id INT NOT NULL AUTO_INCREMENT,
    trip_id VARCHAR(20) NOT NULL,
    batch_id VARCHAR(100) NOT NULL,
    opened_at DATETIME NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    summary TEXT NOT NULL,
    PRIMARY KEY (incident_id),
    FOREIGN KEY (trip_id) REFERENCES Trip (trip_id),
    FOREIGN KEY (batch_id) REFERENCES Batch (batch_id)
);
CREATE TABLE IF NOT EXISTS Threat_Event (
    threat_event_id INT NOT NULL AUTO_INCREMENT,
    trip_id VARCHAR(20) NOT NULL,
    batch_id VARCHAR(100) NOT NULL,
    incident_id INT NULL,
    event_type VARCHAR(40) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    detected_step INT NOT NULL,
    detected_at DATETIME NOT NULL,
    score DOUBLE NULL,
    reason TEXT NOT NULL COMMENT 'plain-language reason shown with every alert',
    detector VARCHAR(40) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    PRIMARY KEY (threat_event_id),
    KEY ix_threat_trip (trip_id, detected_step),
    FOREIGN KEY (trip_id) REFERENCES Trip (trip_id),
    FOREIGN KEY (batch_id) REFERENCES Batch (batch_id),
    FOREIGN KEY (incident_id) REFERENCES Incident_Report (incident_id)
);
