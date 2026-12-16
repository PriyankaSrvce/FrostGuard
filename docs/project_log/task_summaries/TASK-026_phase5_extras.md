# TASK-026 Phase 5: extras (2026-12-15)

Prompt: "Start Phase 5".

## Built
- `backend/extras.py` (router included from `backend/app.py`): G1 `GET /api/batches/{id}/nearest-facility`; G2 `GET /api/batches/{id}/barcode`, `POST /api/scan`, `GET /api/scan-events`; G3 `GET /api/chain/trips/{id}/verify`, `POST /api/chain/audit/seal`, `GET /api/chain/audit/verify`; G4 `OfflineBuffer` class and `POST /api/sync/readings`.
- `database/mysql/007_extras.sql` (`Scan_Event`, `Record_Chain`), `scripts/install_extras.py` (idempotent, needs MYSQL_ROOT_PASSWORD), `scripts/seal_records.py` (1,000 trip chains sealed).
- Frontend: batch window shows facilities that can take the batch and the label code (`frontend/ops.js`).
- Experiments (pre-registered first): E10 nearest facility, E11 hash chain, E12 offline buffer, E13 with/without early warning; results in `docs/enhancement/results/` and the experiment log.
- Tests: `tests/test_extras.py` (11). Full suite: 141 passed.

## Findings
E10 nearest facility unusable in 40.5 % of breaches. E11 100 % tamper detection, except tail removal with its hashes unless the head is stored elsewhere. E12 0 lost/duplicate/misordered. E13 early warning gives a warning before the breach in 63 % of breaching trips (none without), at 16.8 % alerts on normal trips.

## Open
Zone temperature assumption, where to keep the chain head, no vehicle-side alarm, false alarm level, browser check of the new panel not done, nothing committed.
