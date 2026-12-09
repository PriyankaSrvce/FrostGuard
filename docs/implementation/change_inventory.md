# Implementation change inventory

Files created during the implementation are recorded below. Normalized exports are deterministic outputs with their counts and source hash in manifest.json.

- backend/__init__.py
- backend/analytics.py
- backend/app.py
- backend/config.py
- frontend/app.js
- frontend/index.html
- frontend/style.css
- database/.DS_Store
- database/mysql/001_schema.sql
- database/mysql/002_operations.sql
- database/mysql/003_analytics.sql
- scripts/bootstrap_account.py
- scripts/create_user.py
- scripts/initialize_environment.py
- scripts/install_operations.py
- scripts/load_database.py
- scripts/prepare_database.py
- scripts/run.sh
- scripts/setup.sh
- tests/test_system.py
- data/normalized/exports/BRPE_Propagation_Rule.json
- data/normalized/exports/BRPE_Result.json
- data/normalized/exports/BRPE_Synthetic_Evidence.json
- data/normalized/exports/Batch.json
- data/normalized/exports/CPIS_Result.json
- data/normalized/exports/CPIS_Risk_Tier_Lookup.json
- data/normalized/exports/CPIS_Weight_Configuration.json
- data/normalized/exports/ERSL_Result.json
- data/normalized/exports/Equipment.json
- data/normalized/exports/Facility.json
- data/normalized/exports/Incident_Logger.json
- data/normalized/exports/MKT_Result.json
- data/normalized/exports/Manufacturer.json
- data/normalized/exports/Master_Telemetry_Observation.json
- data/normalized/exports/Postal_Code_Directory.json
- data/normalized/exports/Product.json
- data/normalized/exports/Sensor_Breach_Event.json
- data/normalized/exports/Shipment.json
- data/normalized/exports/Storage_Zone.json
- data/normalized/exports/Telemetry_Gateway.json
- data/normalized/exports/Vehicle.json
- data/normalized/exports/manifest.json
- docs/implementation/api.md
- docs/implementation/roadmap.md
- docs/implementation/setup.md
- docs/implementation/verification.md

## Other created files

- compose.yaml and requirements.txt
- tasks/task_006_formal_normalization/notebooks/04_dec04_closure_verification.ipynb
- tasks/task_006_formal_normalization/reports/phase_0_closure.md
- Task README files and matching project-log summaries for TASK-007 through TASK-014
- Private ignored .env and work/local_access.txt
- Ignored work/reference_text extracts and implementation scratch files

## Modified existing files

README.md gained a current implementation section while preserving the original baseline. TASK-006 README and lossless-join report gained closure notices. .gitignore gained /work/. The master log gained an append-only implementation record. The original workbook checksum was reverified. A .DS_Store change appeared during desktop activity and is unrelated to the implementation.

## Errors, decisions and evidence

Detailed records are in roadmap.md, verification.md and phase_0_closure.md. No original dataset or report was deleted. Docker volumes and local packages were added with approval. Integration-test sensor/outbox records are removed after tests, while their audit evidence is retained.

## Final additions

- database/mysql/003_analytics.sql adds explicit-reference-date ERSL and recursive lineage procedures.
- scripts/initialize_environment.py, scripts/setup.sh and scripts/run.sh provide environment initialization and repeatable launch.
- database/mysql/002_operations.sql adds live_assessments and live_risk_assessments with source references and score checks.
- backend/analytics.py adds bounded accumulation with declared interval duration.
- backend/app.py integrates atomic live assessments, risk records, quarantine reopening, ingestion validation and read endpoints.
- frontend/index.html, style.css and app.js add sensor feed, live assessments, labelled submission controls and polling that pauses while the form is open.
- tests/test_system.py contains 24 passing tests including live persistence and quarantine generation.
- Current README, roadmap, API guide and verification notes were reconciled after the final integration.

## TASK-016 dashboard updates

The green/white theme, dropdown browsing, sorting, location-history API, 17 read-only checks and every documentation change are itemized in [dashboard_filters.md](dashboard_filters.md). No source data writes or new dependencies were required.

## TASK-017 expanded copy

All generator, loader, copied-data, reader, backend, frontend, test and documentation changes are enumerated in [dataset_expansion.md](dataset_expansion.md), including database state and the explicitly approved narrow reader account. Source data and files remain unchanged.

## Technical report

`technical_report.md` consolidates the implemented architecture, physical schema, data pipeline, analytics, API, security, dashboard, reproducibility, verification results and remaining technical limitations as of 2026-12-03.
