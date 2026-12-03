CREATE OR REPLACE VIEW vw_cpis AS
SELECT c.*, CASE WHEN cpis_value >= 0.75 THEN 'intact' WHEN cpis_value >= 0.5 THEN 'monitor' WHEN cpis_value >= 0.25 THEN 'assess' ELSE 'compromised' END AS risk_tier FROM CPIS_Result c;
CREATE OR REPLACE VIEW vw_batch_dashboard AS
SELECT b.*, p.name AS product_name, f.name AS facility_name, c.cpis_value, c.risk_tier,
 e.ersl_days AS effective_remaining_days, m.mkt_celsius AS measured_mkt, m.mkt_status
FROM Batch b JOIN Product p ON p.product_id=b.product_id
JOIN Facility f ON f.location_id=b.current_location
LEFT JOIN vw_cpis c ON c.batch_id=b.batch_id
LEFT JOIN ERSL_Result e ON e.batch_id=b.batch_id
LEFT JOIN MKT_Result m ON m.batch_id=b.batch_id;
CREATE TABLE IF NOT EXISTS app_users (
 username VARCHAR(100) PRIMARY KEY, password_hash VARCHAR(255) NOT NULL,
 role ENUM('admin','quality_manager','warehouse_officer','viewer') NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_log (
 id BIGINT AUTO_INCREMENT PRIMARY KEY, actor VARCHAR(100) NOT NULL,
 action VARCHAR(100) NOT NULL, batch_id VARCHAR(100), detail TEXT,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS quarantine_orders (
 id BIGINT AUTO_INCREMENT PRIMARY KEY, batch_id VARCHAR(100) NOT NULL UNIQUE,
 status ENUM('pending','acknowledged','released','discarded') NOT NULL DEFAULT 'pending',
 reason VARCHAR(255) NOT NULL, version INT NOT NULL DEFAULT 1,
 updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 FOREIGN KEY (batch_id) REFERENCES Batch(batch_id)
);
CREATE TABLE IF NOT EXISTS ingestion_outbox (
 id VARCHAR(100) PRIMARY KEY, payload JSON NOT NULL, delivered BOOLEAN NOT NULL DEFAULT FALSE,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS live_assessments (
 reading_id VARCHAR(100) PRIMARY KEY, batch_id VARCHAR(100) NOT NULL,
 recorded_at DATETIME(6) NOT NULL, duration_minutes DOUBLE NOT NULL,
 stresses JSON NOT NULL, cpis_value DOUBLE NOT NULL, risk_tier VARCHAR(30) NOT NULL,
 ersl_days DOUBLE NOT NULL, mkt_celsius DOUBLE NOT NULL, excursion_flags JSON NOT NULL,
 formula_version VARCHAR(100) NOT NULL, weight_config_id VARCHAR(100) NOT NULL,
 FOREIGN KEY(batch_id) REFERENCES Batch(batch_id),
 FOREIGN KEY(weight_config_id) REFERENCES CPIS_Weight_Configuration(weight_config_id),
 INDEX live_batch_time(batch_id,recorded_at), CHECK(cpis_value BETWEEN 0 AND 1)
);
CREATE TABLE IF NOT EXISTS live_risk_assessments (
 reading_id VARCHAR(100) NOT NULL, batch_id VARCHAR(100) NOT NULL,
 propagation_depth INT NOT NULL, relationship_type VARCHAR(30) NOT NULL,
 PRIMARY KEY(reading_id,batch_id), FOREIGN KEY(reading_id) REFERENCES live_assessments(reading_id),
 FOREIGN KEY(batch_id) REFERENCES Batch(batch_id)
);
