# Implementation roadmap

The user authorized all phases sequentially on 2026-12-01, with detailed Markdown records, a working backend, and a white-themed dashboard. The two supplied project reports are design references. Their illustrative code and calculations require verification.

| Phase | Deliverable | Status |
|---|---|---|
| 0 | Normalization closure | DEC-04 reconstruction verified, qualifications recorded |
| 1 | Physical MySQL schema | 21 tables loaded, views and routines installed |
| 2 | Dataset loading | Transactional import and repeat import verified |
| 3 | MongoDB | 10,000 observations loaded and repeat import verified |
| 4 | Risk calculations | Core functions and automatic assessment workflow implemented and tested |
| 5 | Flask API | Implemented and tested |
| 6 | White dashboard | Implemented and browser inspected |
| 7 | System testing | 24 passing tests, broader coverage pending |
| 8 | Reproducibility and submission | Setup and engineering docs delivered, research submission pending |

## Design decisions and corrections

- DEC-04 is a lossless projection of the renamed 13-column source after removing product_id. The recommendation lookup is joined on risk_tier. Bounds are added domain metadata. product_id reconstruction requires the Batch relation and matching batch references. The binary theorem alone does not prove the entire enriched transformation.
- The closure notebook reconstructs all 500 rows and all 14 original fields exactly, verifies configuration/product correspondence and score thresholds, and verifies the immutable workbook checksum.
- A stored risk_tier derived from cpis_value leaves a non-key functional dependency. The physical CPIS table therefore stores the score and derives the tier through a view. Kelvin is also derived. Synthetic evidence recovers source_event_id from its assessment.
- The previous 14/7 and 13/8 BCNF counts are historical claims, superseded for implementation. This physical design includes explicitly documented operational snapshots and does not claim unconditional BCNF for every stored relation.
- Manufacturer identifiers are preserved from Products. IDs 7 and 8 point to facilities classified as hubs. The importer initially rejected these under a manufacturer-only filter and rolled back its entire transaction. The corrected reference table preserves the source identifiers and their facility links without changing facility types. Entity-role semantics remain a source-data issue.
- Equipment identity is derived from observed device IDs. Unknown hardware metadata is omitted instead of fabricated. Telemetry and incident namespaces remain distinct.
- CPIS uses the V3 bounded five-factor formula and four tiers. The report's suggestion of negative scores contradicts its bounded inputs and normalized weights.
- The report's 27.9°C MKT example for 5°C and 12°C is arithmetically incorrect. Implementation will test the formula and temperature bounds.
- The repository implementation runs locally against MySQL and MongoDB. The supplied reports describe additional research ambitions, whose completion will be tracked explicitly.

## Work and environment record

- Read the original task standards, normalization schema/proofs/registers, and both supplied PDF references.
- Extracted report text into work/reference_text for inspection.
- Installed Flask 3.1.3, SQLAlchemy 2.1.9, PyMySQL 1.2.4, pymongo 4.20.2, pytest 9.2.0 and httpx 0.29.0 in the frostguard environment with user approval. Python is 3.11.18.
- Started Docker Desktop with approval. Created isolated frostguard MySQL 8.4 and MongoDB 8.0 containers and persistent volumes. Ports are bound to loopback.
- Generated local random credentials in ignored .env with file mode 0600.
- Added compose.yaml, requirements.txt, backend configuration, schema/export generator and transactional loader.
- Added an executed DEC-04 notebook. Initial notebook execution required additional local-kernel permissions and succeeded after approval.
- Raw Excel and supplied reports are preserved. No original files have been deleted.

## Subsequent implementation record

Added deterministic analytics, operational SQL, protected audit triggers, versioned quarantine workflow, role-based Flask API, idempotent outbox ingestion, cycle-safe propagation, event-window downstream candidates, and a white dashboard. Added a sensor-feed view with 30-second polling. Credentials are private local files. The runtime account has data and procedure permissions while schema setup uses the isolated administrator account.

The historical source dataset remains distinct from newly ingested readings. Imported analytical results retain source semantics and reference dates. The current engine exposes calculations and evidence-backed graph traversal. The subsequent integration adds live_assessments and live_risk_assessments, transactional stress/CPIS/ERSL/MKT evaluation, explicit excursion flags and automatic quarantine creation or reopening. Research AI features described in the reports are also pending. Research extensions remain separate from the working local prototype.

## Final live-assessment decisions

Live ingestion uses formula version EXPOSURE-24H-PROTOTYPE-1. Each declared interval adds normalized excess exposure scaled by duration divided by 24 hours, capped at one per stress factor. Thermal normalization uses the product temperature-range width, humidity and light use their product limits, and mechanical stress uses the vibration limit. Age uses elapsed days divided by nominal shelf life. The existing source stress vector seeds the first live assessment. Defaults are explicit prototype decisions introduced during implementation because the reports do not provide calibrated accumulation constants.

The live MKT value summarizes newly ingested declared intervals. The live ERSL illustration subtracts three days per ingested interval containing an excursion. The independent ERSL calculator and SQL routine support the report's severity-weighted formulation. These two scopes are labelled here to avoid confusing imported values with live prototype calculations. Declared interval duration defaults to ten minutes and must be positive and at most 1440 minutes. New assessments for a batch must have strictly increasing timestamps. Idempotent retries remain valid at the same timestamp.

A batch row lock serializes concurrent assessments. The SQL transaction commits the outbox, assessment, lineage-risk records and audit entry together. Mongo delivery can be retried. A new adverse assessment reopens a previously released/discarded quarantine order and increments its version. Formula configuration IDs are retained. The dashboard includes the validated reading form and live-assessment list.

The local prototype spans all nine roadmap stages. The supplied reports' learned AI services, scientific calibration, field validation and production deployment remain future work. These boundaries are recorded rather than represented as completed research results.
