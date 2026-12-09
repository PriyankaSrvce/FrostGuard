# FROSTGUARD Technical Report

**Project:** Hybrid SQL–NoSQL Multi-Factor Cold-Chain Batch Integrity and Risk Propagation Intelligence System  
**Report date:** 3 December 2026  
**Implementation status:** Working local prototype with verified original and expanded demonstration datasets  
**Reference data:** FROSTGUARD V3 synthetic workbook, SHA-256 `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d`

## 1. Executive technical summary

FROSTGUARD is implemented as a local full-stack cold-chain monitoring prototype. It combines a normalized MySQL database for transactional and analytical relations, MongoDB for sensor documents, a FastAPI backend, a browser dashboard, deterministic calculation functions, evidence-backed risk propagation, operational quarantine workflows and reproducible data-loading scripts.

The application supports two isolated dataset choices. **Original V3 synthetic** contains 500 batches and 10,000 observations. **10× replicated demo** contains 5,000 batches and 100,000 observations. The expanded copy is generated from the raw workbook, preserves source measurements and timestamps, namespaces replicated operational identifiers and is explicitly marked read only. It is scale-test data, not additional independent scientific evidence.

The complete verification suite passes **87 tests** after the local MySQL and MongoDB services are healthy. The test run completed in 2.79 seconds with one dependency deprecation warning from the FastAPI test client. The original workbook, original SQL fingerprints and original Mongo sensor fingerprints remain unchanged.

## 2. System objectives and implemented scope

The implemented system provides:

- batch inventory, product and facility filtering, sorting and pagination;
- UTC location history from recorded telemetry observations and shipment intervals;
- batch detail views with CPIS, stress factors, telemetry, shipments, lineage and risk evidence;
- CPIS, MKT and ERSL calculation previews;
- rule-based sensor-integrity signals for flatlines, gaps and spikes;
- evidence-backed split-lineage and exposure propagation with cycle protection;
- validated sensor ingestion with idempotency keys and an outbox for Mongo delivery;
- live assessment persistence for CPIS, ERSL, MKT and excursion flags;
- automatic quarantine creation or reopening for adverse live assessments;
- append-only audit records with database-level update/delete protection;
- role-aware quarantine transitions and administrator-only retry of pending Mongo writes;
- original/expanded dataset selection with session-scoped connections;
- a green-panel, white-background dashboard with responsive controls.

The supplied planning reports describe research extensions such as learned anomaly confidence, AI advisory analysis, field-device integration and clinical calibration. Those remain future research and deployment work. They are not represented as completed capabilities in this report.

## 3. Architecture

```mermaid
flowchart LR
    U[User browser] --> UI[Buildless dashboard]
    UI --> API[FastAPI service]
    API --> AUTH[Original app_users database]
    API --> SQL[(MySQL 8.4)]
    API --> MONGO[(MongoDB 8.0)]
    SQL --> V[Views and stored procedures]
    API --> CALC[CPIS, MKT, ERSL, sensor integrity, propagation]
    API --> OPS[Outbox, quarantine, audit]
    RAW[Immutable V3 workbook] --> GEN[Preparation and expansion scripts]
    GEN --> SQL
    GEN --> MONGO
```

The backend is run with Uvicorn on loopback port 5050. MySQL is exposed only on `127.0.0.1:3307` and MongoDB only on `127.0.0.1:27018` through Docker Compose. The runtime uses SQLAlchemy with PyMySQL and PyMongo. Database setup runs under a separate administrator connection while the application uses restricted runtime credentials.

Dataset selection is allowlisted. The original connection remains the default for scripts and authentication. The expanded connection uses a separate read-only account and database. A context variable selects the active database per request, while `LocalProxy` objects preserve the existing query surface. A request header containing the displayed dataset ID protects against stale tabs after a selection change.

## 4. Data model and physical storage

The normalized relational layer contains 21 source-derived relations:

| Area | Relations |
|---|---|
| Reference data | Product, Facility, Postal_Code_Directory, Manufacturer, Storage_Zone, Vehicle |
| Equipment | Equipment, Telemetry_Gateway, Incident_Logger |
| Operations | Batch, Shipment, Master_Telemetry_Observation, Sensor_Breach_Event |
| Analytics | CPIS_Weight_Configuration, CPIS_Result, CPIS_Risk_Tier_Lookup, ERSL_Result, MKT_Result |
| Propagation | BRPE_Propagation_Rule, BRPE_Result, BRPE_Synthetic_Evidence |

Primary keys and foreign keys are declared in `database/mysql/001_schema.sql`. The physical design retains recursive batch lineage, shipment routes, facility and zone references, product configuration references, event references and risk-assessment relationships. Unique constraints cover registration numbers, batch/timestamp observation identity, CPIS batch identity, BRPE source-event/assessed-batch identity and synthetic evidence assessment/role identity.

Operational tables in `database/mysql/002_operations.sql` add application users, audit records, quarantine orders, ingestion outbox rows, live assessments and live risk assessments. `database/mysql/003_analytics.sql` provides CPIS, ERSL and lineage procedures. Views expose a dashboard projection through `vw_batch_dashboard` and derive risk tiers through `vw_cpis`.

Derived values are kept distinct from source values. Risk tier is derived from bounded CPIS score thresholds. MKT Kelvin is derived. Synthetic evidence recovers its event relationship through the assessment reference. Reference dates and formula versions are retained so a calculation can be interpreted against its source or live prototype scope.

## 5. Data pipeline and preservation

The raw workbook is treated as immutable. The preparation script reads the workbook directly, maps source sheets to normalized relations, creates deterministic JSON exports, emits the physical schema and records a manifest with source hash and row counts. The normal loader uses a migration lock, foreign keys, transaction boundaries and repeat-import verification.

The raw-data audit found that the original imported database has known precision defects in a limited set of fields. Vehicle phone values were rounded by the original SQL import and several SQL timestamp columns lost fractional seconds. These defects are documented in `docs/implementation/raw_data_integrity_audit.md` and are not silently described as repaired.

The 10× generator reads typed workbook values directly instead of cloning the already imported rounded values. Nine operational relations are replicated. Products, facilities, storage zones, vehicles, devices, configurations and rules remain shared reference dimensions. Each replicated row records `source_record_id`, `replica_index` and `is_replica`. Replicated identifiers use `COPY01--` through `COPY09--` namespaces. Parent links, shipment links, event references and embedded batch/event tokens in risk descriptions are remapped consistently.

Expanded relational exports contain 213,377 rows. The expanded Mongo collection contains 100,000 observations. The loader checks every saved SQL value, every saved Mongo value, all primary keys, all declared unique keys and all foreign-key relationships. It compares before/after fingerprints of the original SQL and Mongo stores. The raw workbook copy in the expanded folder is byte-identical to the original reference.

## 6. Analytics and risk engine

### CPIS

CPIS uses five bounded stress factors: thermal, humidity, light, mechanical and age. Weights must be finite, bounded and sum to one within a tolerance. The score is:

`CPIS = clamp(1 - Σ(stress_factor × factor_weight), 0, 1)`

Risk tiers are `intact` for scores at least 0.75, `monitor` for scores from 0.50 to below 0.75, `assess` for scores from 0.25 to below 0.50 and `compromised` below 0.25. The implementation returns the formula version `V3-BOUNDED-1`.

### MKT

MKT uses a numerically stable logarithmic weighted exponential calculation over absolute temperature in Kelvin. It validates finite temperatures, positive durations, positive activation energy and temperatures above absolute zero. Equal temperatures return the same temperature, which is covered by tests.

### ERSL

ERSL starts with calendar days to expiry and subtracts severity-weighted incident penalties. Severity weights are low 1, medium 2, high 4 and critical 8. The result is floored at zero. The independent calculator and SQL procedure retain the assessed date and penalty assumptions.

### Sensor integrity

The rule-based integrity reviewer identifies a three-reading flatline, gaps longer than twice the expected interval and temperature jumps over the configured spike threshold. It intentionally reports rule signals instead of learned confidence values.

### Live assessment

New readings use formula version `EXPOSURE-24H-PROTOTYPE-1`. Declared interval duration contributes to normalized stress accumulation. The existing source stress vector seeds the first live assessment for a batch. Subsequent assessments use the previous stored vector. New timestamps must be strictly later than the last assessment for the same batch. A row lock serializes concurrent assessment writes.

An adverse assessment creates or reopens a quarantine order and creates lineage-risk rows for affected split children. The SQL transaction contains the outbox row, assessment, risk rows, quarantine update and audit entry. Mongo delivery is retried from the outbox when necessary.

## 7. Backend and API design

The API is documented by FastAPI OpenAPI at `/docs` while the application routes are under `/api/`. All protected endpoints require a signed-in session. POST requests require the session CSRF token. Query values are parameterized. Sort fields and directions are selected from explicit allowlists.

Important route groups are:

| Group | Routes | Purpose |
|---|---|---|
| System | `/api/health`, `/api/login`, `/api/session`, `/api/logout`, `/api/datasets`, `/api/dataset` | Service health, authentication and dataset selection |
| Dashboard | `/api/overview`, `/api/dashboard-options`, `/api/batches`, `/api/location-history`, `/api/batches/{id}` | Metrics, filters, history and detail |
| Telemetry | `/api/readings`, `/api/events`, `/api/live-assessments`, `/api/sensor-readings`, `/api/retry-ingestion` | Source readings, breach events and live ingestion |
| Operations | `/api/quarantine`, `/api/quarantine/{id}`, `/api/audit` | Quarantine workflow and audit trail |
| Analytics | `/api/calculate`, `/api/propagate`, `/api/events/{id}/propagation` | Formula previews and risk propagation |

The dashboard filter API sorts before pagination and returns a stable tie-breaker. Location history combines telemetry observations and shipment intervals. Dates and hourly windows are UTC. A sensor row represents a recorded facility at a timestamp. A shipment row represents its recorded origin, destination and interval. No continuous location is inferred between records.

## 8. Security and operational controls

Session cookies are HTTP-only and SameSite strict. Secure cookies and CORS origins are configurable through environment variables. CSRF validation applies to protected POST requests. Dataset names and database names are allowlisted. Authentication is always evaluated against the original application user table.

Roles are `admin`, `quality_manager`, `warehouse_officer` and `viewer`. Viewers can inspect records and run calculation previews. Warehouse officers can ingest readings and acknowledge pending quarantine orders. Quality managers and administrators can resolve orders. Administrators can retry pending Mongo deliveries.

Audit records are append-only through database triggers. Quarantine transitions use row locks, expected versions and a permitted transition map. Idempotency keys prevent duplicate readings and reject reuse with different content. The expanded demo rejects mutations at the backend and its dedicated SQL reader has SELECT access only to the expanded database from the approved local Docker host.

## 9. Dashboard and user interface

The dashboard is a buildless browser application served from `frontend/`. The UI uses a white canvas with green panels and responsive layout rules. Overview panels show total batches, intact batches, attention count and average CPIS. Batch inventory uses dropdowns for product, facility, batch, tier, sort field and order. Location history adds date, hour and evidence-type controls.

Dataset switching clears filter state, option caches, open detail state and pending ingestion state. The expanded copy displays a read-only replication banner, hides mutation controls and keeps formula previews available. A stale-response generation guard prevents an older request from replacing a newer selection.

## 10. Reproducibility and setup

The dedicated environment is the `frostguard` Python environment. Core packages include FastAPI, Uvicorn, SQLAlchemy, PyMySQL, PyMongo, pandas, openpyxl and pytest. Docker Compose supplies MySQL 8.4 and MongoDB 8.0.

```sh
conda activate frostguard
sh scripts/setup.sh
sh scripts/run.sh
```

The original data pipeline is reproducible through `prepare_database.py`, `load_database.py` and `install_operations.py`. The expanded copy uses:

```sh
python scripts/expand_dataset.py
python scripts/load_expanded_dataset.py
python scripts/enable_expanded_reader.py
```

The generated expansion refuses to overwrite differing output. The loader refuses an unrecognized target database or mismatched manifest. Secrets remain in ignored `.env` with restrictive file permissions. The local application runs on `http://127.0.0.1:5050/`.

## 11. Verification results

The final full suite executed after restarting healthy local services:

`87 passed, 1 warning in 2.79s`

Verification includes calculation boundaries, input validation, authentication, CSRF rejection, role rules, query injection resistance, CPIS database parity, audit immutability, idempotent ingestion, automatic quarantine, dataset isolation, expansion mapping, replica metadata, saved SQL/Mongo values, reader privileges, dropdown filters, sorting and UTC history windows.

The expansion verification additionally checked 3,281,408 generated retained values, 3,919,478 saved SQL values and 1,600,000 saved Mongo values. Browser checks showed the expanded overview at 5,000 batches and 100,000 readings, the replication banner and BCG filtering at 270 batches.

## 12. Limitations and next technical work

The project remains a research and engineering prototype. It does not claim clinical validation, field-device connectivity, scientific calibration of exposure constants, production deployment hardening, throughput benchmarking or learned AI confidence. The expanded copy increases deterministic scale and UI test coverage but does not increase independent evidence.

Before production use, the project would need a production WSGI/ASGI deployment, HTTPS, secret management, rate limiting, stronger account lifecycle controls, backups and restore drills, monitoring, load tests, browser compatibility testing, formal migration versioning, calibrated models and independent domain validation. The existing raw-data precision findings should be resolved through a documented migration decision before claiming lossless import of every field.

## 13. Source files and evidence

- [API reference](api.md)
- [Implementation roadmap](roadmap.md)
- [Dashboard filters and history](dashboard_filters.md)
- [Dataset expansion](dataset_expansion.md)
- [Raw-data integrity audit](raw_data_integrity_audit.md)
- [Verification record](verification.md)
- [Setup instructions](setup.md)
- [Task 017 machine-readable verification](../../tasks/task_017_dataset_expansion/verification.json)

