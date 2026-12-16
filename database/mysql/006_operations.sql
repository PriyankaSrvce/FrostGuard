-- Phase 4 operations (plan items C19, C20, G6). Additive: original tables are not changed.
-- Incident_Report gains acknowledgement and escalation columns; the installer adds them only if missing
-- (scripts/install_operations.py), because MySQL has no ADD COLUMN IF NOT EXISTS:
--   acknowledged_by VARCHAR(100) NULL, acknowledged_at DATETIME NULL, escalation_level INT NOT NULL DEFAULT 0,
--   escalated_at DATETIME NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP   (real clock time; opened_at is simulated trip time)
CREATE TABLE IF NOT EXISTS Alert_Notification (
    notification_id INT NOT NULL AUTO_INCREMENT,
    incident_id INT NOT NULL,
    channel VARCHAR(10) NOT NULL COMMENT 'email only: the in-app list is read straight from Incident_Report',
    recipient VARCHAR(254) NOT NULL,
    status VARCHAR(20) NOT NULL COMMENT 'queued, sent, failed, skipped',
    detail VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (notification_id),
    UNIQUE KEY uq_incident_recipient (incident_id, channel, recipient),
    FOREIGN KEY (incident_id) REFERENCES Incident_Report (incident_id) ON DELETE CASCADE
);
