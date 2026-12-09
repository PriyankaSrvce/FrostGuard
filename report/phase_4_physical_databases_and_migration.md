# Phase 4: Physical Databases, Migration & MongoDB Telemetry (`TASK-007` – `TASK-009`)

**Status:** `[COMPLETE]`  
**Primary Directories:** `database/mysql/`, `scripts/`, `tasks/task_007_physical_database_design/`, `tasks/task_008_data_migration/`, `tasks/task_009_mongodb_implementation/`

---

## 1. Why Phase 4 Was Done

FROSTGUARD is a **Hybrid SQL–NoSQL** architecture. A single database engine is suboptimal for both workloads:
1. **Relational Integrity (`MySQL 8.4` on port `3307`):** Master data (`Product`, `Facility`, `Manufacturer`, `Batch`), relational lineage (`parent_batch_id`), RBAC users (`app_users`), versioned `quarantine_orders`, and immutable `audit_log` require ACID transactions, foreign keys, `FOR UPDATE` row locks, views, stored procedures, and triggers.
2. **Time-Series Telemetry (`MongoDB 8.0` on port `27018`):** High-frequency sensor readings (`10,000` original observations; `100,000` in the `10×` demo) with variable excursion arrays fit naturally into indexed document collections (`sensor_readings`).

---

## 2. How Phase 4 Was Implemented

### 2.1 Physical MySQL Schema (`database/mysql/001_schema.sql`)
Created **21 normalized relational tables** with primary keys, foreign keys, check/domain constraints, and indexes:
- **Geography & Facilities:** `Postal_Code_Directory`, `Facility`, `Storage_Zone`, `Manufacturer`
- **Products & Batches:** `Product`, `Batch` (self-referencing `parent_batch_id`), `Shipment`, `Vehicle`
- **Telemetry & Events:** `Equipment`, `Telemetry_Gateway`, `Master_Telemetry_Observation`, `Sensor_Breach_Event`, `Incident_Logger`
- **Analytical Results:** `CPIS_Weight_Configuration`, `CPIS_Risk_Tier_Lookup`, `CPIS_Result`, `ERSL_Result`, `MKT_Result`, `BRPE_Propagation_Rule`, `BRPE_Result`, `BRPE_Synthetic_Evidence`

### 2.2 Operational Tables, Triggers & RBAC (`database/mysql/002_operations.sql`)
Added operational tables and database-level enforcement:
- `app_users` — stores `username`, PBKDF2/Werkzeug `password_hash`, and `role` (`viewer`, `warehouse_officer`, `quality_manager`, `admin`).
- `quarantine_orders` — `batch_id`, `status` (`pending` → `acknowledged` → `released` / `discarded`), `reason`, and `version` (for optimistic concurrency control).
- `audit_log` — append-only table protected by `BEFORE UPDATE` and `BEFORE DELETE` triggers that raise SQL errors (`SIGNAL SQLSTATE '45000'`) so audit records cannot be altered or deleted.
- `quarantine_orders` triggers — automatically record `@current_user_id` into `audit_log` whenever a quarantine order is inserted or transitioned.
- `ingestion_outbox` — stores `id` (`Idempotency-Key`), JSON `payload`, and `delivered` boolean flag for reliable SQL-to-MongoDB delivery.
- `live_assessments` & `live_risk_assessments` — persist live prototype calculations separately from imported historical tables.

### 2.3 Analytical Views & Stored Procedures (`database/mysql/003_analytics.sql`)
- `vw_cpis` — derives `risk_tier` dynamically from `CPIS_Result.cpis_value`.
- `vw_batch_dashboard` — joins `Batch`, `Product`, `Facility`, `vw_cpis`, and `ERSL_Result` to power the dashboard overview and batch inventory.
- `sp_compute_cpis(batch_id)` — stored procedure computing CPIS inside MySQL, verified in `tests/test_system.py::test_database_cpis_parity` against `backend.analytics.cpis()` within `1e-6`.

### 2.4 Transactional Data Migration (`scripts/prepare_database.py`, `scripts/load_database.py`)
- `prepare_database.py` builds deterministic normalized JSON exports from the source workbook.
- `load_database.py`:
  1. Acquires a migration lock.
  2. Loads all 21 SQL tables inside a single transaction (rolling back completely on any error).
  3. Verifies exact row counts (`500` batches, `16` products, `50` facilities, etc.) and records the source workbook checksum.
  4. Upserts `10,000` sensor observations into MongoDB (`frostguard.sensor_readings`) using deterministic `_id` keys so repeat runs are idempotent without duplicating records.
- `install_operations.py` applies `002_operations.sql` and `003_analytics.sql` and restricts the runtime MySQL user (`frostguard`) to `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `EXECUTE` (no `DROP`/`ALTER` DDL privileges).

---

## 3. What Was Produced

| Component | File(s) | Details |
|---|---|---|
| Relational DDL | `database/mysql/001_schema.sql` | 21 normalized tables & foreign keys |
| Operational DDL & Triggers | `database/mysql/002_operations.sql` | `app_users`, `quarantine_orders`, immutable `audit_log`, `ingestion_outbox`, `live_assessments` |
| Views & Stored Procedures | `database/mysql/003_analytics.sql` | `vw_cpis`, `vw_batch_dashboard`, `sp_compute_cpis` |
| Export & Loader Scripts | `scripts/prepare_database.py`, `scripts/load_database.py` | Transactional SQL + deterministic MongoDB upsert |
| Operations & Account Scripts | `scripts/install_operations.py`, `scripts/bootstrap_account.py`, `scripts/create_user.py` | Installs triggers/views and manages RBAC accounts |
| Task Summaries | `tasks/task_007_*`, `tasks/task_008_*`, `tasks/task_009_*` (`README.md`) | Phase documentation summaries |

---

## 4. Reproducible Database & Migration Commands

### 4.1 Start Databases & Run Full Load
```sh
# Start MySQL 8.4 (127.0.0.1:3307) and MongoDB 8.0 (127.0.0.1:27018)
docker compose -p frostguard up -d --wait

# Load normalized exports into MySQL & MongoDB (idempotent)
/opt/anaconda3/envs/frostguard/bin/python scripts/load_database.py

# Install views, stored procedures, triggers, and runtime privileges
/opt/anaconda3/envs/frostguard/bin/python scripts/install_operations.py
```

### 4.2 Inspect Loaded Row & Document Counts
```python
from sqlalchemy import text
from backend.config import original_engine, mongo_client

with original_engine.connect() as conn:
    for table in ('Batch', 'Product', 'Facility', 'Shipment', 'CPIS_Result', 'Sensor_Breach_Event'):
        count = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
        print(f"MySQL {table}: {count}")

mongo_count = mongo_client['frostguard'].sensor_readings.count_documents({})
print(f"MongoDB sensor_readings: {mongo_count}")
```

### 4.3 Create or Update an Admin Account (`admin` / `12345`)
```python
from sqlalchemy import text
from werkzeug.security import generate_password_hash
from backend.config import original_engine

with original_engine.begin() as conn:
    conn.execute(
        text("""
            INSERT INTO app_users (username, password_hash, role)
            VALUES (:u, :h, 'admin')
            ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash), role = 'admin'
        """),
        {'u': 'admin', 'h': generate_password_hash('12345')},
    )
```

---

## 5. Completeness & Gap Tags

| Item | Tag | Notes |
|---|---|---|
| Physical MySQL 21-table schema | `[COMPLETE]` | Loaded and verified in Docker MySQL 8.4 |
| Operational triggers & immutable `audit_log` | `[COMPLETE]` | Tested by `tests/test_system.py::test_audit_immutable` |
| MongoDB `sensor_readings` collection | `[COMPLETE]` | 10,000 observations loaded idempotently |
| `task_007`–`task_009` task folders | `[PARTIAL]` | Task folders contain `README.md` only; actual SQL/Python artifacts reside in `database/` and `scripts/` |
| Cloud MongoDB authentication | `[PENDING]` | Local MongoDB binds `127.0.0.1:27018` without auth; production deployment requires `MONGO_URI` with Atlas/auth credentials |

---

## 6. Complete Table Inventory (`database/mysql/`)

### 6.1 Core Normalized Tables (`001_schema.sql` — 21 Tables)
| # | Table | Primary Key | Key Relationships / Purpose |
|---|---|---|---|
| 1 | `Postal_Code_Directory` | `postal_code` | Reference postal geography |
| 2 | `Facility` | `location_id` | Cold-storage warehouses, clinics, hubs (`FK -> Postal_Code_Directory`) |
| 3 | `Storage_Zone` | `zone_id` | Temperature-controlled zones inside a `Facility` |
| 4 | `Manufacturer` | `manufacturer_id` | Vaccine/pharma manufacturers (preserving IDs 7 & 8 facility links) |
| 5 | `Product` | `product_id` | Product tolerances (`temp_min/max`, `humidity_max`, `light_max`, `vibration_max`, `mkt_activation_energy`, `nominal_shelf_days`) |
| 6 | `Vehicle` | `vehicle_id` | Refrigerated transport fleet |
| 7 | `Equipment` | `equipment_id` | Sensor devices derived from observed device IDs |
| 8 | `Telemetry_Gateway` | `gateway_id` | Edge telemetry gateways at facilities |
| 9 | `Batch` | `batch_id` | 500 batches with `product_id`, `current_location`, `manufactured_date`, `expiry_date`, and self-referencing `parent_batch_id` |
| 10 | `Shipment` | `shipment_id` | Origin/destination facility & zone transit intervals (`departed_at`, `arrived_at`) |
| 11 | `Master_Telemetry_Observation` | `observation_id` | Historical environmental readings (`timestamp`, `temperature_c`, `humidity_pct`, etc.) |
| 12 | `Sensor_Breach_Event` | `event_id` | Historical breach events (`event_type`, `severity`, `detected_at`, `resolved_at`) |
| 13 | `Incident_Logger` | `incident_id` | Incident log records |
| 14 | `CPIS_Weight_Configuration` | `weight_config_id` | 5-factor stress weights |
| 15 | `CPIS_Risk_Tier_Lookup` | `risk_tier` | Thresholds & operational recommendations |
| 16 | `CPIS_Result` | `cpis_id` | Batch stress components & `cpis_value` |
| 17 | `ERSL_Result` | `ersl_id` | Historical remaining shelf-life results |
| 18 | `MKT_Result` | `mkt_id` | Historical Mean Kinetic Temperature (°C) |
| 19 | `BRPE_Propagation_Rule` | `rule_id` | Risk propagation rules |
| 20 | `BRPE_Result` | `assessment_id` | Historical risk propagation assessments |
| 21 | `BRPE_Synthetic_Evidence` | `(assessment_id, batch_id, batch_role)` | Co-location occupancy intervals (`occupancy_start`, `occupancy_end`) |

### 6.2 Operational Tables (`002_operations.sql` — 6 Tables)
| Table | Purpose | Concurrency / Integrity Mechanism |
|---|---|---|
| `app_users` | Authenticated dashboard users & roles | Unique `username`, Werkzeug PBKDF2 password hash |
| `quarantine_orders` | Batch quarantine state machine | Optimistic locking via `version` + `SELECT ... FOR UPDATE` + audit trigger |
| `audit_log` | Immutable compliance trail | `BEFORE UPDATE` & `BEFORE DELETE` triggers block modification |
| `ingestion_outbox` | Transactional SQL→MongoDB outbox | `id` (`Idempotency-Key`) primary key + `delivered` flag |
| `live_assessments` | Live prototype CPIS/MKT/ERSL results | Strictly separated from imported V3 historical results |
| `live_risk_assessments` | Live split-lineage exposure records | Linked to `live_assessments.reading_id` |

---

## 7. MongoDB Document Design (`frostguard.sensor_readings`)

Each document in `frostguard.sensor_readings` follows a clean time-series structure:

```json
{
  "_id": "live-9f8e7d6c...",
  "source": "LOCAL_INGESTION",
  "batch_id": "BATCH-BCG-202401-0057",
  "device_id": "DEV-014",
  "recorded_at": "2024-06-30T12:00:00+00:00",
  "duration_minutes": 10.0,
  "temperature_c": 9.0,
  "humidity_pct": 50.0,
  "light_lux": 10.0,
  "shock_g": 0.1,
  "excursions": ["thermal"]
}
```

- **Why deterministic `_id`?** Imported observations use deterministic IDs and live ingested readings use `'live-' + Idempotency-Key`. Upserting with `$setOnInsert` guarantees that retrying `deliver_outbox()` never creates duplicate documents.
- **Indexes:** Indexed on `batch_id` and `recorded_at` for fast per-batch time-series charts (`GET /api/batches/{batch_id}`) and latest-100 feed queries (`GET /api/readings`).

---

## 8. Outbox Pattern: Reliable SQL ↔ MongoDB Coordination

Because MySQL and MongoDB do not share a two-phase commit (2PC) coordinator, FrostGuard uses the **Transactional Outbox Pattern**:
1. `POST /api/sensor-readings` acquires a row lock (`FOR UPDATE`) on `Batch` and inserts into `ingestion_outbox` inside a MySQL transaction alongside `live_assessments`, `live_risk_assessments`, `quarantine_orders`, and `audit_log`.
2. After MySQL commits, `deliver_outbox(key)` upserts the document into MongoDB and sets `delivered = TRUE`.
3. If MongoDB is temporarily unreachable, `POST /api/sensor-readings` returns `HTTP 202` (`status: 'queued'`) instead of losing data, and an admin can call `POST /api/retry-ingestion` once MongoDB recovers.

---

## 9. Viva / Review Talking Points (Phase 4)

- **Q: Why use both MySQL and MongoDB instead of just one?**  
  **A:** MySQL enforces ACID transactions, foreign keys, row-level locking (`FOR UPDATE`), and immutable triggers for operational/compliance state, while MongoDB handles high-volume time-series sensor documents (`10,000` / `100,000` readings) with flexible excursion arrays.
- **Q: How do you prevent audit logs from being tampered with?**  
  **A:** `002_operations.sql` attaches `BEFORE UPDATE` and `BEFORE DELETE` triggers on `audit_log` that raise `SQLSTATE '45000'`. Even the application runtime user cannot alter or delete past audit entries.

---

## 6. Deep Dive: SQL Triggers, Views & Outbox Pattern (`002_operations.sql` & `003_analytics.sql`)

### 6.1 Immutable Audit Trail (`audit_log`)
To guarantee compliance-grade traceability, `database/mysql/002_operations.sql` attaches `BEFORE UPDATE` and `BEFORE DELETE` triggers to `audit_log`:
- Any attempt to `UPDATE` or `DELETE` a row in `audit_log` raises `SQLSTATE '45000'`.
- Verified automatically by `tests/test_system.py::test_audit_immutable`.

### 6.2 Optimistic Locking & Triggers on `quarantine_orders`
When a `quality_manager` or `admin` transitions a quarantine order (`pending` → `acknowledged` → `released` or `discarded`):
1. The backend locks the row (`SELECT * FROM quarantine_orders WHERE id=:id FOR UPDATE`).
2. It verifies both the state machine transition and `payload.version == order['version']` (returning `HTTP 409` on mismatch).
3. It sets MySQL session variable `@current_user_id` to the signed-in username, updates `status` and increments `version = version + 1`, and clears `@current_user_id`.
4. Database triggers on `quarantine_orders` read `@current_user_id` and automatically insert an immutable row into `audit_log`.

### 6.3 Transactional Outbox Pattern (`ingestion_outbox`)
Because MySQL and MongoDB do not share a single distributed two-phase commit:
1. `POST /api/sensor-readings` first commits the reading into MySQL `ingestion_outbox` (keyed by `Idempotency-Key`), computes `live_assessments` + `live_risk_assessments` + `quarantine_orders`, and writes to `audit_log` — all inside one ACID MySQL transaction (`with engine.begin() as conn:`).
2. After the SQL commit succeeds, `deliver_outbox(key)` upserts the document into MongoDB `sensor_readings` (`_id = 'live-' + key`) and marks `delivered = TRUE` in `ingestion_outbox`.
3. If MongoDB is temporarily unreachable, the API returns `HTTP 202` (`status: 'queued'`) instead of losing data, and an `admin` can replay undelivered outbox rows via `POST /api/retry-ingestion`.

### 6.4 MongoDB Schema & Indexing (`sensor_readings`)
Each document in `frostguard.sensor_readings` stores:
- `_id`: Deterministic observation identifier (e.g., source observation ID or `'live-' + idempotency_key`)
- `batch_id`: Indexed batch identifier for fast per-batch time-series queries
- `device_id`: Sensor device identifier
- `recorded_at`: UTC `datetime`
- `temperature_c`, `humidity_pct`, `light_lux`, `shock_g`: Numeric sensor measurements
- `duration_minutes`, `excursions`, `source`: Metadata for live-ingested readings

---

## 7. Reproducible Verification Scripts (Phase 4)

### 7.1 Verify Views, Procedures & Audit Immutability
```python
"""Verify MySQL views, stored procedures, and audit_log immutability triggers."""
from sqlalchemy import text
from sqlalchemy.exc import DatabaseError
from backend.config import original_engine

with original_engine.connect() as conn:
    # 1. Check analytical views
    dashboard_rows = conn.execute(text("SELECT COUNT(*) FROM vw_batch_dashboard")).scalar()
    cpis_rows = conn.execute(text("SELECT COUNT(*) FROM vw_cpis")).scalar()
    print(f"vw_batch_dashboard={dashboard_rows}, vw_cpis={cpis_rows}")

    # 2. Verify audit_log blocks UPDATE/DELETE inside a rolled-back test transaction
    tx = conn.begin()
    res = conn.execute(text("INSERT INTO audit_log(actor, action, detail) VALUES ('verify', 'check', 'temp')"))
    try:
        conn.execute(text("UPDATE audit_log SET action='tamper' WHERE id=:id"), {'id': res.lastrowid})
        raise AssertionError("UPDATE on audit_log should have been blocked by trigger!")
    except DatabaseError:
        print("audit_log UPDATE trigger verified: blocked as expected.")
    tx.rollback()
```

### 7.2 Verify MongoDB Connectivity & Document Structure
```python
from backend.config import mongo_client

db = mongo_client['frostguard']
print("Mongo ping:", db.command('ping'))
sample = db.sensor_readings.find_one({}, {'_id': 0})
print("Sample reading keys:", sorted(sample.keys()) if sample else None)
```

---

## 8. Viva / Review Talking Points (Phase 4)

- **Q: Why use a Hybrid SQL–NoSQL architecture instead of pure MySQL or pure MongoDB?**  
  **A:** MySQL excels at normalized master data, foreign-key integrity, row-level locking (`FOR UPDATE`), and immutable triggers (`audit_log`, `quarantine_orders`), while MongoDB handles high-volume time-series `sensor_readings` with flexible excursion arrays cleanly.
- **Q: How do you prevent duplicate or lost writes between MySQL and MongoDB?**  
  **A:** Using the **Transactional Outbox** pattern (`ingestion_outbox`) with an `Idempotency-Key` header and deterministic MongoDB `_id` upserts (`$setOnInsert`), plus `POST /api/retry-ingestion` for queued deliveries.
- **Q: How is concurrency handled when two managers update the same quarantine order?**  
  **A:** Optimistic locking via `version` + pessimistic row lock (`SELECT ... FOR UPDATE`). If `version` changed, the API returns `HTTP 409 Conflict`.

---

## 9. Privilege Separation & Runtime Security (`scripts/install_operations.py`)

To prevent accidental schema modification or `DROP TABLE` / `TRUNCATE` operations from the web API:
1. `setup.sh` runs `load_database.py` and `install_operations.py` using the privileged MySQL root credentials (`MYSQL_ROOT_PASSWORD`).
2. `install_operations.py` restricts the runtime SQL user (`frostguard`) to only:
   - `SELECT`, `INSERT`, `UPDATE`, `DELETE` on `frostguard.*`
   - `EXECUTE` on stored procedures (`sp_compute_cpis`)
3. Similarly, the `10×` expanded dataset uses a separate read-only MySQL user (`frostguard_expanded_reader`) granted **only `SELECT`** on `frostguard_expanded_10x.*` (`scripts/enable_expanded_reader.py`).

### Reproducible Privilege Verification
```sql
-- Run as root to inspect runtime vs expanded-reader privileges:
SHOW GRANTS FOR 'frostguard'@'%';
SHOW GRANTS FOR 'frostguard_expanded_reader'@'%';
```

---

## 9. Complete List of 21 Physical MySQL Tables (`001_schema.sql`) & 6 Operational Tables (`002_operations.sql`)

### 9.1 Core 21 Domain Tables (`001_schema.sql`)
1. `Postal_Code_Directory`
2. `Facility`
3. `Storage_Zone`
4. `Manufacturer`
5. `Product`
6. `Batch`
7. `Vehicle`
8. `Shipment`
9. `Equipment`
10. `Telemetry_Gateway`
11. `Master_Telemetry_Observation`
12. `Sensor_Breach_Event`
13. `Incident_Logger`
14. `CPIS_Weight_Configuration`
15. `CPIS_Risk_Tier_Lookup`
16. `CPIS_Result`
17. `ERSL_Result`
18. `MKT_Result`
19. `BRPE_Propagation_Rule`
20. `BRPE_Result`
21. `BRPE_Synthetic_Evidence`

### 9.2 Operational & Live Prototype Tables (`002_operations.sql`)
1. `app_users` (`username`, `password_hash`, `role`)
2. `quarantine_orders` (`id`, `batch_id`, `status`, `reason`, `version`, `created_at`, `updated_at`)
3. `audit_log` (`id`, `actor`, `action`, `batch_id`, `detail`, `created_at`) — protected by `BEFORE UPDATE` & `BEFORE DELETE` triggers
4. `ingestion_outbox` (`id`, `payload`, `delivered`, `created_at`)
5. `live_assessments` (`reading_id`, `batch_id`, `recorded_at`, `duration_minutes`, `stresses`, `cpis_value`, `risk_tier`, `ersl_days`, `mkt_celsius`, `excursion_flags`, `formula_version`, `weight_config_id`)
6. `live_risk_assessments` (`reading_id`, `batch_id`, `depth`, `relation`)
