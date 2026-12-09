# Verification record

Executed on 2026-12-01 using Python 3.11.18 in the frostguard environment.

- DEC-04 notebook passed exact reconstruction of 500 rows and all 14 source columns. Configuration/product references and all score-tier boundaries matched.
- SQL import passed all 21 relation counts with foreign keys enabled. The largest tables contain 10,000 observations, 6,448 assessments and 1,638 synthetic occupancy records. There are 500 batches, 1,000 shipments and 183 source events.
- Mongo import passed the 10,000-source-observation count. A second import passed with identical counts and deterministic IDs.
- The first system suite passed 18 tests. The expanded suite passed 24 tests, adding malformed JSON, sensor-integrity rules, event propagation and ingestion idempotency.
- Tests cover tier boundaries, the 0.777 CPIS worked example, MKT bounds and constant-temperature identity, the 28-day ERSL example, invalid numeric inputs, graph cycles, session authentication, role checks, CSRF rejection, query injection resistance, unknown resources, database/Python CPIS parity, audit update/delete rejection, idempotent ingestion and conflicting-key rejection.
- Browser inspection verified successful sign-in, overview metrics, batch navigation and batch detail rendering against the live databases. The white dashboard and detail view were visually inspected.
- JavaScript syntax validation passed using node --check frontend/app.js.
- Original workbook SHA-256 remains a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d.

## Corrections during verification

- Initial package installation failed because network access was restricted. Approved installation in the dedicated environment succeeded.
- Initial notebook execution required local kernel permissions. Approved execution succeeded.
- Manufacturer-only filtering omitted referenced facility IDs 7 and 8. The SQL transaction rolled back. The loader now preserves the six distinct referenced identifiers and documents the facility-role inconsistency.
- MySQL refused trigger installation by the application account while binary logging was enabled. Installation now uses the isolated administrator account. Runtime grants permit data operations and procedure execution while excluding schema changes.
- Ingestion was changed to an atomic insert with a locked payload comparison so concurrent reuse of an idempotency key cannot create duplicate readings.
- Browser and server processes may be stopped when the app interrupts a turn. scripts/run.sh provides a repeatable restart.

## Verification boundaries

Tests establish the checked behaviours on the supplied synthetic dataset. Scientific calibration, field-device connectivity, clinical validity, deployment hardening, performance benchmarks, and full mobile/browser coverage require additional evaluation. The supplied report's AI gap estimation, learned anomaly confidence and free-text incident extraction remain research extensions. The frontend uses browser-native JavaScript and canvas. React and Socket.io were described in the reference plan; this implementation uses a buildless interface and 30-second polling.

## Final integration verification

The final suite passed 24 tests in 1.03 seconds. Two additional checks cover accumulation bounds and automatic creation of quarantine and lineage-risk records inside a rolled-back transaction. The ingestion test now verifies the persisted live assessment and risk records, then removes test data in dependency order. Audit entries remain as evidence.

Final browser inspection verified the refreshed overview, live sensor feed and the complete labelled submission form. The server is running locally at port 5050. The interface keeps imported snapshot results and new live assessments visibly distinct through separate views.

## TASK-016 dashboard verification

17 new read-only tests passed in 0.60 seconds. Python and JavaScript syntax checks passed. Browser checks verified green/white styling, dropdown combinations, CPIS sorting, an exact batch/place/hour observation and Reset filters. No captured browser console errors were present. The original workbook checksum is unchanged. Full evidence and the file inventory are in [dashboard_filters.md](dashboard_filters.md). The earlier 24-test system result remains a separate prior run.

## TASK-017 dataset expansion

63 checks passed across generator, selection, existing filters and expanded integration suites. All expanded SQL fields and Mongo documents matched the exports, and all retained export values matched their source under the documented identifier remapping. Source SQL/Mongo and workbook fingerprints remained identical. The read-only account was verified to lack original-database access. Browser overview showed 5,000 batches and 100,000 readings with replication labelling. Full evidence and limitations are in [dataset_expansion.md](dataset_expansion.md).

## Technical report verification

The complete suite was rerun after restarting healthy local MySQL and MongoDB services: **87 passed, 1 warning in 2.79 seconds**. The warning is the existing Starlette deprecation notice for the FastAPI test client. The technical report consolidates the checked implementation and its boundaries in [technical_report.md](technical_report.md).
