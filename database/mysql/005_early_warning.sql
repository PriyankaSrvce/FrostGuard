-- Early-warning support (plan items B8 and D25). Additive: no original table is changed.
-- High-value products are watched with the strict profile. The list is editable; the dataset holds no prices, so the seed rows are a demo default.
CREATE TABLE IF NOT EXISTS High_Value_Product (
    product_id VARCHAR(100) NOT NULL,
    reason VARCHAR(255) NOT NULL,
    set_by VARCHAR(100) NOT NULL,
    set_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (product_id),
    FOREIGN KEY (product_id) REFERENCES Product (product_id)
);
-- Dispatch guard (D25): a batch under quarantine review cannot be put on a new shipment.
-- Created by scripts/install_early_warning.py (a trigger cannot use IF NOT EXISTS here, so the script checks first):
--   CREATE TRIGGER shipment_quarantine_guard BEFORE INSERT ON Shipment ...
