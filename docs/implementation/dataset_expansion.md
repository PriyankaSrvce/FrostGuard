# TASK-017 — Separate 10× dataset copy

Completed on 2026-12-01. The copied dataset is loaded into separate MySQL and MongoDB databases and available through the dashboard Dataset dropdown as **10× replicated demo**. The original source workbook and every fingerprinted original SQL table and Mongo observation remained unchanged.

## Requests and decisions

Exact user request

> suppose if u can increase the datasets copy and then do it

Requested scale

> 10×: 5,000 batches, 100,000 readings

Approved local reader

> Yes, enable the local read-only account

The approved account is frostguard_expanded_reader at the exact local Docker client address 172.19.0.1. It has SELECT access only to frostguard_expanded_10x. A verification query against the original Batch table was denied. No wildcard-host grant was made.

The expansion repeats the original linked operational records ten times. Replica zero keeps the original IDs in the separate copy. Replicas one through nine use COPY01-- through COPY09-- prefixes. Measurement values, dates, scores and reference identities are retained. This provides additional scale for dashboard browsing and testing. It does not add independent scientific evidence, new measured events, calibrated scenarios or a larger real-world sample.

Products, facilities, zones, vehicles, devices and configuration/rule tables remain shared. Repeated facility/device/time combinations are expected. Capacity and vehicle scheduling across replicas have not been physically validated. The data retains original inconsistencies and illustrative assumptions.

## Stored files and counts

The expanded relational JSON exports are in `data/generated/expanded_10x/`. That folder contains one JSON file for each of the 21 relations below, schema.sql, manifest.json and a byte-identical reference workbook at source/FROSTGUARD_Master_FINAL_v3.xlsx. The workbook copy remains the original 500-batch reference. The larger dataset is stored in the JSON exports and databases, rather than an edited Excel workbook.

| Relation | Original | Expanded |
|---|---:|---:|
| Product | 16 | 16 |
| Facility | 50 | 50 |
| Storage_Zone | 102 | 102 |
| Vehicle | 50 | 50 |
| Batch | 500 | 5,000 |
| Shipment | 1,000 | 10,000 |
| Master_Telemetry_Observation | 10,000 | 100,000 |
| Sensor_Breach_Event | 183 | 1,830 |
| CPIS_Weight_Configuration | 16 | 16 |
| CPIS_Result | 500 | 5,000 |
| ERSL_Result | 500 | 5,000 |
| MKT_Result | 500 | 5,000 |
| BRPE_Result | 6,448 | 64,480 |
| BRPE_Synthetic_Evidence | 1,638 | 16,380 |
| Postal_Code_Directory | 50 | 50 |
| Manufacturer | 6 | 6 |
| Equipment | 195 | 195 |
| Telemetry_Gateway | 12 | 12 |
| Incident_Logger | 183 | 183 |
| BRPE_Propagation_Rule | 3 | 3 |
| CPIS_Risk_Tier_Lookup | 4 | 4 |

There are 213,377 imported SQL rows across the 21 relations, 100,000 Mongo observations and 110,000 location-history rows when shipments and observations are combined. The expanded workspace also contains 110 clearly labelled demo quarantine orders derived from the copied integrity tiers. Live submissions and audit history are not copied from the original application workspace.

## Traceability and preservation

Every row in each of the nine replicated relations has source_record_id, replica_index and is_replica. The manifest stores the original workbook SHA-256, original and expanded counts, method, load order, primary keys, limitations and SHA-256 checksums for every relational export and schema.

Batch parent links, shipment links, source-event links, CPIS triggers, risk assessments and evidence references map to their own replica. Embedded batch identifiers and Event-/event references in descriptive risk text are remapped too. Null references stay null. Existing mongo_raw_ref and mongo_gps_ref values remain source placeholders and do not claim additional remote GPS/raw documents exist.

The generator reads typed values directly from the raw workbook. It does not clone the previously imported rounded values. New SQL numeric columns use DOUBLE, phone numbers use text and datetime columns use DATETIME(6). JSON serialization preserves source floating-point precision and microseconds. Mongo keeps the full timestamp string and the BSON date used for querying. BSON's millisecond resolution is explicit in the verifier; source telemetry timestamps in this dataset are whole seconds.

The raw source and its copied reference both have SHA-256 `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d`.

The new copy preserves all retained values under the existing normalized column mapping. Derived/omitted columns follow the same documented normalization decisions. The complete original workbook is available as the reference copy. This task does not repair the original database's previously reported phone/timestamp import defects. See [the original-data audit](raw_data_integrity_audit.md).

## Dashboard and backend changes

A labelled Dataset dropdown switches the signed-in session between original and expanded databases. The expanded option appears only when its completion marker and database connections are available. Database names are allowlisted. Failed or unknown selections cannot fall back silently to original data. Authentication always uses the original application's accounts.

A prominent banner and sidebar label identify the replicated demo. Existing green panels, white background, batch/product/facility/tier sorting and date/hour location-history filters work with the larger dataset. Switching clears cached dropdown options, per-view filters, open batch details, pending sensor form state and stale responses. Requests include the displayed dataset ID so an old tab cannot silently act on a dataset selected in another tab.

The expanded dataset is read only. Sensor submission and quarantine action controls are hidden, and the backend rejects mutations. Formula and lineage previews remain available because they do not save records. The original workspace retains its existing behaviour. SQL enforces the expanded reader's SELECT-only scope independently of the UI. Mongo remains local and the application enforces its read-only path.

New API routes are GET /api/datasets and POST /api/dataset. The POST accepts `{"dataset":"expanded_10x"}` or `{"dataset":"original"}` with the signed-in CSRF token. Dataset metadata accompanies overview and health responses. Existing CLI scripts default to the original database outside a request context.

## Reproduction and recovery

Use the dedicated frostguard Python environment. The original database setup and local Docker services must already be available.

```sh
python scripts/expand_dataset.py
python scripts/load_expanded_dataset.py
```

The generator verifies an existing identical export rather than overwriting differing files. The loader targets a fixed separate database, uses a migration lock, loads SQL in a transaction, topologically orders batch parents, compares every saved SQL field and verifies all Mongo documents. Existing records are not silently cleared or replaced. An unknown target database or mismatched manifest stops loading. Mongo uses deterministic IDs and insert-only upserts to support a retry after a partial database outage.

After approval for the exact local reader scope, the following separate step enables dashboard access.

```sh
python scripts/enable_expanded_reader.py
sh scripts/run.sh
```

The current reader is approved and enabled. Its password is stored only in ignored .env with permissions 0600. No application sign-in password was changed. The enable script refuses a different Docker client address. If Docker networking changes, review the new exact address before adjusting the reader account. This local reader has no public host access and no original-database privileges. Original account privileges were not changed.

Reload the dashboard at http://127.0.0.1:5050/ after restarting, then choose 10× replicated demo. A new sign-in starts in the original workspace. The source and expanded databases use separate names on the existing MySQL/Mongo containers and volumes. No new packages or containers were required.

## Verification evidence

- Generator verification compared 3,281,408 retained source-derived values, checked exact replica coverage and metadata, and validated all primary, foreign and declared unique keys.
- Saved SQL verification compared 3,919,478 values, including replication metadata, across all 213,377 imported rows.
- Saved Mongo verification compared 1,600,000 retained/export values across all 100,000 documents, plus identifiers, source tags, source hash and query dates.
- An independent source comparison checked all 50 phone strings, all 69,480 CPIS/BRPE timestamps in the expanded copy, and 600,000 telemetry measurement values directly against the raw workbook.
- The source workbook, every original SQL base table and the original Mongo sensor collection were fingerprinted before and after loading and again after dashboard integration. All fingerprints matched.
- 57 generation, selection-isolation and existing dashboard-filter checks passed in 1.10 seconds. Six additional expanded-database integration checks passed in 1.34 seconds, for 63 checked cases in this task. The older ingestion suite was not rerun because it creates retained audit evidence.
- Tests verify replica identities, null links, shared dimensions, embedded IDs, source precision, corruption rejection, source defaults, safe selection, read-only blocking, dataset switching back to 500 batches, exact copied-batch history and reader privilege isolation.
- JavaScript syntax validation passed. Browser inspection verified 5,000 overview batches, 100,000 readings, 4,720 intact batches, 110 needing attention, a displayed average CPIS of 0.959, the replication banner and BCG product filtering to 270 batches.
- The live API verified copied batch COPY09--BATCH-BCG-202401-0057 at facility 2 on 21 Jan 2024 during 21:00–22:00 UTC and all 110,000 history records.

Machine-readable fingerprints and results are in `tasks/task_017_dataset_expansion/verification.json`. This establishes the checked copy and browsing behaviours. It is not a throughput benchmark or clinical validation.

## Issues encountered and resolved

The first schema parser did not accept backtick-quoted SQL table names. Validation stopped before exports were created. The parser and provenance-column insertion were corrected and tested against the actual schema.

Independent review tightened replica validation to reject out-of-range indices, inconsistent flags, missing source identities and incomplete replica coverage. Existing generated artifacts passed the stronger validator unchanged.

Automatic approval review rejected a broad existing-account grant, then required explicit approval even for the separate narrow reader. Data creation and verification continued without permission changes. The user approved the exact account, database and host, and only then was the SELECT-only account enabled. Both rejected loader proposals were not executed.

A browser verification tab became unavailable during further navigation. The confirmed overview/filter checks and separate live API tests supply the recorded evidence; no unobserved browser behaviour is claimed.

## Complete change inventory

| File or group | Actual change |
|---|---|
| scripts/expand_dataset.py | Added raw-source extraction, deterministic linked expansion, identity/text mapping, precision preservation, schema creation, checksums and validation |
| scripts/load_expanded_dataset.py | Added isolated transactional SQL load, Mongo copy, full saved-value checks, original fingerprints and readiness marker |
| scripts/enable_expanded_reader.py | Added separately approved exact-host reader creation and verification |
| data/generated/expanded_10x/*.json | Created 21 relation exports plus manifest.json |
| data/generated/expanded_10x/schema.sql | Created separate precision-preserving schema with provenance columns |
| data/generated/expanded_10x/source/FROSTGUARD_Master_FINAL_v3.xlsx | Created byte-identical reference copy |
| backend/config.py | Added allowlisted session-specific connections, original default, and separate expanded reader credentials |
| backend/app.py | Added selection/metadata routes, original authentication, read-only enforcement and cross-tab dataset guard |
| frontend/index.html | Added Dataset control, description region and sidebar dataset label |
| frontend/app.js | Added catalog loading, switching, labels, state/cache reset, stale-request checks and hidden mutation controls in the copy |
| frontend/style.css | Added responsive green dataset selector/banner styling |
| tests/test_dataset_expansion.py | Added 23 generator/mapping/validation cases |
| tests/test_dataset_selection.py | Added 17 selection/isolation/protection cases |
| tests/test_expanded_integration.py | Added six real-database checks, including exact reader privileges |
| tasks/task_017_dataset_expansion/verification.json | Saved source fingerprints and verified database results |
| tasks/task_017_dataset_expansion/README.md | Added task entry and evidence links |
| docs/project_log/task_summaries/TASK-017_dataset_expansion.md | Added task summary |
| docs/implementation/dataset_expansion.md | This complete decision, change and verification record |
| docs/implementation/api.md | Added selection contract |
| docs/implementation/setup.md | Added expanded-copy setup and usage |
| docs/implementation/verification.md | Appended verification results |
| docs/implementation/change_inventory.md | Linked this inventory |
| README.md | Added expansion status and guide |
| docs/project_log/log.txt | Appended prompt, approval, actions, issues and final outcome |
| .env (ignored) | Added generated MYSQL_EXPANDED_PASSWORD, preserving 0600 permissions |

Created local database state includes frostguard_expanded_10x in MySQL and Mongo, completion/build markers, read-only runtime account, dashboard views and empty application support tables. No original files or datasets were deleted, no original data were updated, and no Git commit or push was made. Temporary edit scripts stayed outside the project. Stable reusable scripts were used because the expansion, import and validation must run as a reproducible setup procedure.
