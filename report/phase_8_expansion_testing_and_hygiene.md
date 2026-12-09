# Phase 8: 10× Dataset Expansion, System Testing, Documentation & Git Hygiene (`TASK-013`, `TASK-014`, `TASK-017`)

**Status:** `[COMPLETE]` *(with `[PARTIAL]` / `[MISSING]` / `[PENDING]` register documented below)*  
**Primary Files:** `tests/`, `scripts/expand_dataset.py`, `scripts/load_expanded_dataset.py`, `scripts/enable_expanded_reader.py`, `docs/implementation/`, `.gitignore`

---

## 1. Why Phase 8 Was Done

A prototype must prove three things before academic submission or cloud deployment:
1. **Scale & Isolation (`TASK-017`):** Demonstrate that the dashboard and SQL/MongoDB queries handle `5,000` batches and `100,000` sensor readings cleanly **without** mutating or contaminating the original 500-batch V3 dataset.
2. **Automated Regression Verification (`TASK-013`):** Verify authentication, CSRF, SQL injection resistance, CPIS parity, audit immutability, idempotent ingestion, dataset switching, and filter/sort/pagination contracts automatically via Pytest.
3. **Reproducible Documentation & Clean Git History (`TASK-014` + Hygiene):** Document setup, APIs, verification boundaries, and exclude large generated datasets (`/data/`) from Git tracking.

---

## 2. How Phase 8 Was Implemented

### 2.1 10× Replicated Demo Dataset (`TASK-017`)
- `scripts/expand_dataset.py` generates a deterministic `10×` replicated copy (`5,000` batches, `100,000` observations) in `data/generated/expanded_10x/`, preserving original distributions with new identifiers.
- `scripts/load_expanded_dataset.py` loads it into an isolated MySQL database (`frostguard_expanded_10x`) and MongoDB database (`frostguard_expanded_10x`), writing a completion marker in `expansion_runs` only after both stores pass row/document count validation.
- `scripts/enable_expanded_reader.py` provisions the read-only MySQL account `frostguard_expanded_reader`.
- In `backend/app.py`, `expanded_10x` is strictly **read-only** (`read_only: True`), and the UI displays an explicit provenance banner noting that records are replicated copies rather than independent observations.

### 2.2 Automated Test Suite (`TASK-013`, `tests/`)
All 87 tests run via `pytest tests -q`:

| Test File | Scope | Key Assertions |
|---|---|---|
| `tests/conftest.py` | FastAPI adapter | Wraps `fastapi.testclient.TestClient` with Starlette `SessionMiddleware` cookie signing (`itsdangerous.TimestampSigner`) |
| `tests/test_system.py` | Core system | Auth (`401`), CSRF (`403`), SQLi resistance, `sp_compute_cpis` parity (`1e-6`), immutable `audit_log` triggers, cycle-safe propagation, idempotent ingestion (`201`/`200`/`409`) |
| `tests/test_dashboard_filters.py` | Filters & history | Product/facility/batch/tier filters, multi-column sorting, 25-row pagination, UTC date/hour window filtering |
| `tests/test_dataset_selection.py` | Dataset isolation | Rejects arbitrary DB names, verifies `ContextVar` scoping, blocks writes on `expanded_10x` |
| `tests/test_dataset_expansion.py` | Expansion script | Verifies `10×` replication counts and manifest integrity |
| `tests/test_expanded_integration.py` | Live `10×` DB | Verifies `5,000` batches, `100,000` observations, `110,000` history rows on `expanded_10x` |

### 2.3 Documentation (`TASK-014`) & Git Hygiene
- `docs/implementation/` holds: `setup.md`, `api.md`, `roadmap.md`, `dashboard_filters.md`, `dataset_expansion.md`, `raw_data_integrity_audit.md`, `verification.md`, `technical_report.md`, `change_inventory.md`, `source_hashes.md`, `report_documents.md`.
- `report/` holds the per-phase documentation (`README.md`, `project_flow_and_phases.md`, `phase_1_*.md` through `phase_8_*.md`).
- `.gitignore` excludes `/data/` and `git rm -r --cached data/` untracked all dataset files from Git.

---

## 3. Reproducible Verification Commands

```sh
# 1. Run all 87 automated tests against FastAPI + MySQL + MongoDB
/opt/anaconda3/envs/frostguard/bin/python -m pytest tests -q
# Expected: 87 passed

# 2. Verify expanded 10x integration specifically
/opt/anaconda3/envs/frostguard/bin/python -m pytest -v tests/test_expanded_integration.py

# 3. Verify datasets are ignored by Git
git check-ignore -v data/normalized/exports/Batch.json
```

### Reproducible Python Check for Dataset Isolation
```python
from backend.config import active_dataset_id, set_active_dataset, reset_active_dataset, engine

assert active_dataset_id() == 'original'
token = set_active_dataset('expanded_10x')
try:
    assert active_dataset_id() == 'expanded_10x'
    print('Scoped engine DB:', engine.url.database)
finally:
    reset_active_dataset(token)
assert active_dataset_id() == 'original'
```

---

## 4. Complete Project Gap & Status Register

Every partial, missing, or pending item across all phases is explicitly recorded here:

| Area | Tag | Exact Gap / Boundary |
|---|---|---|
| `tasks/task_007_*` – `tasks/task_017_*` | `[PARTIAL]` | Task folders contain `README.md` summaries (and `verification.json` in `task_017`); actual code resides in `database/`, `scripts/`, `backend/`, `frontend/`, `tests/`. |
| `tasks/task_015_*` | `[MISSING]` | No `task_015` directory exists in `tasks/` (numbering jumps `task_014` → `task_016`). |
| Raw workbook precision audit | `[PARTIAL]` | `docs/implementation/raw_data_integrity_audit.md` confirmed 50 phone numbers and 6,948 timestamps have import precision defects; repair is pending. |
| AI Advisory & clinical calibration | `[MISSING / PENDING]` | `analytics/ai_advisory/` learned models and field/clinical calibration of `EXPOSURE-24H-PROTOTYPE-1` remain future work. |
| Cloud deployment (`Vercel` + `Render`) | `[PENDING]` | Code supports `CORS_ORIGINS`, `HOST`/`PORT`, `MYSQL_SSL`, `MONGO_URI`, and `frostguard-api-base`, awaiting live cloud environment provisioning. |

---

## 5. Viva / Review Talking Points (Phase 8)

- **Q: How does `tests/conftest.py` test FastAPI `SessionMiddleware` without logging in on every read-only test?**  
  **A:** `CompatTestClient.session_transaction()` base64-encodes the session dict and signs it with `itsdangerous.TimestampSigner(os.environ['APP_SECRET'])`, setting the exact `session` cookie format expected by Starlette's `SessionMiddleware`.
- **Q: Why is `data/` excluded in `.gitignore`?**  
  **A:** The raw workbook and generated `10×` JSON exports (`5,000` batches / `100,000` readings) are large data assets that can be regenerated locally via `scripts/prepare_database.py` and `scripts/expand_dataset.py` without bloating the Git repository.

---

## 7. Detailed Breakdown of All 87 Automated Tests (`tests/`)

### 7.1 `tests/test_system.py` (Core API, Database Parity, Security & Ingestion)
- `test_authentication`: Verifies `GET /api/batches` returns `401` when unauthenticated and `POST /api/login` returns `401` on invalid credentials.
- `test_live_api`: Verifies `/api/health` (`200`), `/api/overview` (`500` batches), `/api/batches` pagination (`25` items), `/api/batches/{id}` detail + MongoDB `readings`, `404` on missing batch, `400` on non-integer page, SQL-injection payload neutralization (`' OR 1=1--` returns `0` rows), and `/api/events`, `/api/quarantine`, `/api/audit`.
- `test_role_and_csrf`: Verifies `viewer` role receives `403` on quarantine transitions and invalid `X-CSRF-Token` receives `403`.
- `test_database_cpis_parity`: Calls `CALL sp_compute_cpis(:id)` inside a rolled-back MySQL transaction and asserts parity with `backend.analytics.cpis()` within `1e-6`.
- `test_audit_immutable`: Inserts a row into `audit_log` and asserts `UPDATE` and `DELETE` both raise `sqlalchemy.exc.DatabaseError` via database triggers.
- `test_event_propagation`: Verifies `GET /api/events/1/propagation` returns unique `batch_id`s and `404` for missing events.
- `test_malformed_requests`: Verifies non-object JSON bodies (`null`, `[]`, `42`, `'string'`) return `400`.
- `test_sensor_integrity`: Verifies `flatline` and `gap` detection on synthetic readings.
- `test_ingestion_idempotency`: Submits a thermal-excursion reading with `Idempotency-Key`, verifies `201` + `live_assessments` + `live_risk_assessments`, verifies replay returns `200`, verifies payload mismatch returns `409`, and verifies MongoDB document count `== 1`.

### 7.2 `tests/test_dashboard_filters.py` (17 Read-Only Filter/History Checks)
- Verifies `/api/dashboard-options` returns `500` batches, `16` products, `50` facilities, `UTC` timezone, and `first_date <= last_date`.
- Verifies combined dropdown filters, legacy `search`, sorting (`cpis`, `shelf_life`, `expiry`, `tier`), pagination, and `location-history` UTC date/hour windowing and `observation` vs `shipment` filtering.

### 7.3 `tests/test_dataset_selection.py` (17 Isolation & Security Checks)
- Verifies `active_dataset_id()` defaults to `'original'`, `ContextVar` scoping isolates `expanded_10x` per request, unsupported/SQL-injection dataset names are rejected (`400`), unready copies return `409`, read-only `expanded_10x` blocks `sensor-readings`, `retry-ingestion`, and `quarantine` writes (`403`) while allowing `calculate` and `propagate`, and stale tabs sending an outdated `X-FrostGuard-Dataset` header receive `409`.

### 7.4 `tests/test_dataset_expansion.py` & `tests/test_expanded_integration.py`
- Verifies deterministic `10×` replication math, manifest checksums, `5,000` batches, `100,000` MongoDB observations, and `110,000` location-history records.

---

## 8. FastAPI Test Adapter (`tests/conftest.py`) Explained

Because the original test suite was written against Flask's `app.test_client()` and `client.session_transaction()`, `tests/conftest.py` bridges those calls to FastAPI's `TestClient` without weakening any assertions:

```python
# Inside tests/conftest.py:
# 1. session_transaction() encodes & signs the session dict using itsdangerous.TimestampSigner
#    with os.environ['APP_SECRET'] — the exact format Starlette's SessionMiddleware expects.
# 2. environ_base['HTTP_X_CSRF_TOKEN'] is forwarded as the X-CSRF-Token request header.
# 3. query_string= is mapped to httpx's params=, and response.json returns response.json().
```

---

## 9. Gitignore & Dataset Tracking Verification

```sh
# Confirm data/ is excluded by .gitignore
git check-ignore -v data/raw/
# Output: .gitignore:89:/data/    data/raw/

# Confirm no data/ files remain staged or tracked in Git
git ls-files data/
# Output: (empty)
```

---

## 7. Detailed Breakdown of the 87 Automated Tests (`tests/`)

### 7.1 `tests/test_system.py` (Core API, Security, SQL Parity & Ingestion)
- `test_authentication`: Verifies `401` on unauthenticated `GET /api/batches` and invalid `POST /api/login`.
- `test_live_api`: Verifies `/api/health`, `/api/overview` (`500` batches), `/api/batches` pagination (`25` items, `500` total), `/api/batches/{id}`, `404` on missing batch, `400` on `page=garbage`, SQL-injection safety (`search=' OR 1=1--` returns `0`), and `/api/events`, `/api/quarantine`, `/api/audit`.
- `test_role_and_csrf`: Verifies `viewer` role cannot transition quarantine (`403`) and invalid `X-CSRF-Token` returns `403`.
- `test_database_cpis_parity`: Calls MySQL `CALL sp_compute_cpis(:id)` inside a rolled-back transaction and asserts parity with `backend.analytics.cpis()` within `1e-6`.
- `test_audit_immutable`: Inserts a row into `audit_log` and asserts `UPDATE` and `DELETE` both raise `DatabaseError` from MySQL triggers.
- `test_event_propagation`: Verifies `/api/events/1/propagation` returns unique `batch_id`s and `/api/events/missing/propagation` returns `404`.
- `test_malformed_requests`: Verifies `None`, `[]`, `42`, and `'string'` JSON bodies on `POST /api/calculate` return `400`.
- `test_sensor_integrity`: Verifies `['flatline', 'gap']` detection.
- `test_ingestion_idempotency`: Verifies `201` on first reading, `live_assessments` + `live_risk_assessments` persistence, `200` on identical retry, `409` on same `Idempotency-Key` with different temperature, and `1` MongoDB document.

### 7.2 `tests/test_dashboard_filters.py` (17 Read-Only Filter/Sort/History Tests)
- Verifies `500` batches, `16` products, `50` facilities, UTC bounds, combined filters, legacy `search`, sorting (`cpis`, `shelf_life`, `expiry`, `tier`), pagination tie-breaking, and `location-history` UTC date + hourly window overlaps.

### 7.3 `tests/test_dataset_selection.py` (17 Dataset Isolation Tests)
- Verifies `ContextVar` request-scoped `original` vs `expanded_10x` switching, rejection of invalid/SQL-injection dataset names, CSRF enforcement, `HTTP 403` write blocking on `expanded_10x`, and `HTTP 409` on stale-tab `X-FrostGuard-Dataset` mismatch.

### 7.4 `tests/test_dataset_expansion.py` & `tests/test_expanded_integration.py`
- Verifies the `10×` replicated demo manifest, `5,000` batches, `100,000` MongoDB readings, and `110,000` location-history rows.

---

## 8. How `tests/conftest.py` Bridges Flask-Style Tests to FastAPI

```python
class CompatTestClient:
    def __init__(self, fastapi_app):
        self._client = TestClient(fastapi_app)
        self.environ_base = {}
        self._session_data = {}

    @contextmanager
    def session_transaction(self):
        state = dict(self._session_data)
        yield state
        self._session_data = state
        payload = b64encode(json.dumps(state).encode('utf-8'))
        signed = TimestampSigner(os.environ['APP_SECRET']).sign(payload).decode('utf-8')
        self._client.cookies.set('session', signed)
```
This adapter signs cookies identically to Starlette's `SessionMiddleware` so all 87 tests exercise the real FastAPI middleware stack without mocking authentication.

---

## 9. Reproducible Test & Hygiene Verification Script

```sh
# Run full suite with verbose summary
/opt/anaconda3/envs/frostguard/bin/python -m pytest tests -v

# Verify Git does not track any dataset files
git ls-files data/
# Expected: empty output (0 tracked files under data/)
```

---

## 10. Detailed Walkthrough of 10× Dataset Expansion (`scripts/expand_dataset.py` & `scripts/load_expanded_dataset.py`)

### 10.1 Why Replication Was Kept Strictly Read-Only & Isolated
To benchmark and demonstrate FrostGuard at 10× scale (**5,000 batches and 100,000 sensor readings**) without ever risking contamination of the original 500-batch V3 research dataset:
1. `scripts/expand_dataset.py` reads the normalized exports and generates deterministic 10× copies (`replication_factor = 10`) into `data/generated/expanded_10x/` with a `manifest.json` and `schema.sql`.
2. `scripts/load_expanded_dataset.py` loads those records into a **completely separate** MySQL database (`frostguard_expanded_10x`) and MongoDB database (`frostguard_expanded_10x`).
3. `scripts/enable_expanded_reader.py` provisions `frostguard_expanded_reader` with **read-only `SELECT`** privileges.
4. Once both MySQL and MongoDB counts match `manifest.json`, a completion row is written to `expansion_runs` (`dataset_id = 'expanded_10x'`).
5. In the UI (`frontend/app.js`), selecting `10× replicated demo` displays a left-bordered provenance banner explicitly stating that records are replicated copies, and hides write controls (sensor ingestion form and quarantine action buttons).

---

## 11. Repository & Gitignore Verification Checklist

| Check | Command | Expected Output |
|---|---|---|
| Full test suite | `/opt/anaconda3/envs/frostguard/bin/python -m pytest tests -q` | `87 passed` |
| Expanded integration tests | `/opt/anaconda3/envs/frostguard/bin/python -m pytest tests/test_expanded_integration.py -v` | All passed (`5000` batches, `100000` readings) |
| Dataset exclusion from Git | `git ls-files data/` | Empty (no tracked files under `data/`) |
| Ignore rule active | `git check-ignore -v data/` | `.gitignore:89:/data/ data/` |
| Local data intact on disk | `ls -la data/` | `generated/`, `normalized/`, `raw/` present |

---

## 12. Engineering & Academic Documentation Index (`docs/implementation/`)

| Document | Topic |
|---|---|
| `docs/implementation/setup.md` | Local setup, Docker ports, credentials, and recovery |
| `docs/implementation/api.md` | Endpoint contract, roles, calculation payloads, and filter contracts |
| `docs/implementation/dashboard_filters.md` | Filter/sort behavior and UTC location-history verification |
| `docs/implementation/dataset_expansion.md` | 10× dataset replication and reader configuration |
| `docs/implementation/roadmap.md` | 9-stage implementation roadmap and design decisions |
| `docs/implementation/raw_data_integrity_audit.md` | Source workbook audit (50 phone numbers, 6,948 timestamps) |
| `docs/implementation/verification.md` | Verification boundaries and remaining research scope |
| `docs/implementation/change_inventory.md` | Detailed file inventory |
| `docs/implementation/technical_report.md` | Technical engineering report |
| `docs/implementation/source_hashes.md` | Source file cryptographic hashes |
| `docs/implementation/report_documents.md` | Reference report inventory |

---

## 13. Full System End-to-End Smoke Test (CLI)

```sh
# 1. Start databases
docker compose -p frostguard up -d --wait

# 2. Run all 87 automated tests
/opt/anaconda3/envs/frostguard/bin/python -m pytest tests -q

# 3. Verify JS syntax & FastAPI imports
node --check frontend/app.js
/opt/anaconda3/envs/frostguard/bin/python -c "import backend.app, backend.analytics, backend.config; print('OK')"

# 4. Verify git status keeps data/ untracked
git status -s | head -n 20
```

---

## 10. Complete `docs/implementation/` Reference Inventory (`TASK-014`)

All engineering documents produced in `docs/implementation/` alongside this `report/` directory:

| Document | Topic |
|---|---|
| `docs/implementation/setup.md` | Local setup, Conda/Docker requirements, persistence & recovery |
| `docs/implementation/api.md` | Complete `/api/*` endpoint, role, and calculation payload contract |
| `docs/implementation/dashboard_filters.md` | Batch inventory & UTC location history filter/sort contract |
| `docs/implementation/dataset_expansion.md` | 10× replicated demo architecture & read-only reader setup |
| `docs/implementation/roadmap.md` | Phase 0–8 design decisions, corrections, and live-assessment calibration |
| `docs/implementation/verification.md` | Test scope and remaining research boundaries |
| `docs/implementation/change_inventory.md` | Detailed file-by-file change inventory |
| `docs/implementation/raw_data_integrity_audit.md` | 2026-12-01 audit of raw workbook checksum & precision defects |
| `docs/implementation/source_hashes.md` | Immutable source file SHA-256 verification |
| `docs/implementation/technical_report.md` | Technical summary report |
| `docs/implementation/report_documents.md` | Reference PDF document index |

---

## 11. Reproducing the 10× Dataset Expansion From Scratch (`TASK-017`)

If `frostguard_expanded_10x` needs to be rebuilt on a fresh machine (where `data/generated/expanded_10x/` was excluded by `.gitignore`):

```sh
# 1. Generate the 10x replicated JSON exports locally
/opt/anaconda3/envs/frostguard/bin/python scripts/expand_dataset.py

# 2. Load the 5,000 batches and 100,000 readings into MySQL & MongoDB
/opt/anaconda3/envs/frostguard/bin/python scripts/load_expanded_dataset.py

# 3. Create/enable the read-only MySQL reader account
/opt/anaconda3/envs/frostguard/bin/python scripts/enable_expanded_reader.py

# 4. Run the expanded dataset & integration tests
/opt/anaconda3/envs/frostguard/bin/python -m pytest \
  tests/test_dataset_expansion.py \
  tests/test_dataset_selection.py \
  tests/test_expanded_integration.py -v
```

---

## 12. Final Pre-Submission Checklist

- [x] `report/` contains dedicated 300+ line documentation for every phase (`phase_1` through `phase_8`).
- [x] All `[PARTIAL]`, `[MISSING]`, and `[PENDING]` gaps are explicitly tagged.
- [x] Core backend (`backend/app.py`, `backend/config.py`, `backend/analytics.py`) and frontend (`frontend/app.js`) include clear explanatory comments.
- [x] `/data/` is ignored in `.gitignore` and untracked from Git (`git rm -r --cached data/`).
- [x] FastAPI Swagger UI (`/docs`), ReDoc (`/redoc`), and Cyan/Aqua Top-Nav Frontend (`Home`, `About`, `Login`, 8 workspace views) are verified.
- [x] All 87 Pytest checks pass against the FastAPI backend.
