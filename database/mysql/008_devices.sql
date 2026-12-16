-- Device registry (plan item B13b). Additive: the source Equipment table lists devices but not who owns them or whether they are in use.
-- Owners of the 12 telemetry gateways and 183 incident loggers come from the source data (each appears at exactly one facility).
-- The source data has no vehicle devices: one logger per vehicle is created (ASSUMPTION, see synthetic/devices.py and experiment E15).
CREATE TABLE IF NOT EXISTS Device_Registry (
    device_id VARCHAR(100) NOT NULL,
    owner_kind ENUM('facility','vehicle') NOT NULL,
    location_id VARCHAR(100) NULL,
    vehicle_id VARCHAR(100) NULL,
    status ENUM('active','retired','lost') NOT NULL DEFAULT 'active' COMMENT 'only active devices are trusted',
    basis VARCHAR(255) NOT NULL COMMENT 'where the owner was taken from',
    registered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status_changed_at DATETIME NULL,
    PRIMARY KEY (device_id),
    KEY ix_device_vehicle (vehicle_id),
    KEY ix_device_location (location_id),
    CONSTRAINT fk_device_equipment FOREIGN KEY (device_id) REFERENCES Equipment (device_id),
    CONSTRAINT fk_device_location FOREIGN KEY (location_id) REFERENCES Facility (location_id),
    CONSTRAINT fk_device_vehicle FOREIGN KEY (vehicle_id) REFERENCES Vehicle (vehicle_id),
    CONSTRAINT ck_device_owner CHECK ((owner_kind = 'facility' AND location_id IS NOT NULL AND vehicle_id IS NULL)
                                   OR (owner_kind = 'vehicle' AND vehicle_id IS NOT NULL AND location_id IS NULL))
);
INSERT IGNORE INTO Equipment (device_id, device_type)
    SELECT CONCAT('DEV-VLOG-', LPAD(vehicle_id, 3, '0')), 'vehicle_logger' FROM Vehicle;
INSERT IGNORE INTO Device_Registry (device_id, owner_kind, vehicle_id, basis)
    SELECT CONCAT('DEV-VLOG-', LPAD(vehicle_id, 3, '0')), 'vehicle', vehicle_id, 'assumption: one logger per vehicle (source data has no vehicle devices)' FROM Vehicle;
INSERT IGNORE INTO Device_Registry (device_id, owner_kind, location_id, basis)
    SELECT device_id, 'facility', MIN(location_id), 'source data: Master_Telemetry_Observation' FROM Master_Telemetry_Observation
    GROUP BY device_id HAVING COUNT(DISTINCT location_id) = 1;
INSERT IGNORE INTO Device_Registry (device_id, owner_kind, location_id, basis)
    SELECT device_id, 'facility', MIN(location_id), 'source data: Sensor_Breach_Event' FROM Sensor_Breach_Event
    GROUP BY device_id HAVING COUNT(DISTINCT location_id) = 1;
-- Readings from a device that is unknown, inactive or owned by someone else (kept as evidence; never used for scores).
CREATE TABLE IF NOT EXISTS Untrusted_Reading (
    id BIGINT NOT NULL AUTO_INCREMENT,
    received_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    device_id VARCHAR(100) NOT NULL,
    reason ENUM('unregistered','inactive','other_vehicle','other_facility') NOT NULL,
    batch_id VARCHAR(100) NULL,
    vehicle_id VARCHAR(100) NULL,
    actor VARCHAR(100) NOT NULL,
    payload JSON NOT NULL,
    PRIMARY KEY (id),
    KEY ix_untrusted_device (device_id, received_at)
);
CREATE OR REPLACE VIEW v_device_registry AS
    SELECT d.device_id, e.device_type, d.owner_kind, d.location_id, f.name AS facility_name, d.vehicle_id, v.registration, d.status, d.basis, d.registered_at, d.status_changed_at
    FROM Device_Registry d JOIN Equipment e ON e.device_id = d.device_id
    LEFT JOIN Facility f ON f.location_id = d.location_id LEFT JOIN Vehicle v ON v.vehicle_id = d.vehicle_id;
