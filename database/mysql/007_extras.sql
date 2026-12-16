-- Phase 5 additions (plan items G2 and G3). Additive only.
-- Scan_Event: result of each barcode check at loading or delivery.
CREATE TABLE IF NOT EXISTS Scan_Event (
    scan_id INT NOT NULL AUTO_INCREMENT,
    stage VARCHAR(20) NOT NULL,
    shipment_ids TEXT NOT NULL,
    ok TINYINT(1) NOT NULL,
    result JSON NOT NULL,
    actor VARCHAR(100) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (scan_id)
);
-- Record_Chain: one SHA-256 hash per sealed record, each covering the one before it (chains: one per trip, one for audit_log).
CREATE TABLE IF NOT EXISTS Record_Chain (
    chain_id VARCHAR(40) NOT NULL,
    seq INT NOT NULL,
    record_key VARCHAR(100) NOT NULL,
    entry_hash CHAR(64) NOT NULL,
    PRIMARY KEY (chain_id, seq)
);
