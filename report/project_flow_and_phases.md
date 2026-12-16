# FrostGuard — End-to-End Project Flow & Phases

**Project:** FROSTGUARD — Hybrid SQL–NoSQL Multi-Factor Cold-Chain Batch Integrity and Risk Propagation Intelligence System  
**Domain:** Pharmaceutical & Vaccine Cold-Chain Monitoring

---

## 1. End-to-End System Flow

```text
1. Raw Dataset (V3 Excel Workbook, 500 batches / 10,000 observations)
       ↓
2. Data Audit, Cleaning & Formal Normalization (TASK-002 to TASK-006)
       ↓
3. Normalized JSON Exports & Schema Generation
       ↓
4. Hybrid Persistence Layer (Docker Compose)
   ├── MySQL 8.4 (port 3307): 21 relational tables, views, stored procedures, triggers, audit_log, quarantine_orders
   └── MongoDB 8.0 (port 27018): Time-series sensor_readings & telemetry documents
       ↓
5. Risk & Analytics Engine (backend/analytics.py)
   ├── CPIS (Composite Product Integrity Score — 5-factor weighted stress)
   ├── MKT  (Mean Kinetic Temperature — logarithmic weighted exponential)
   ├── ERSL (Effective Remaining Shelf Life — excursion penalty model)
   ├── BRPE (Batch Risk Propagation Engine — co-location, shipment & split-batch lineage)
   └── Sensor Integrity Validation (flatline / gap detection)
       ↓
6. FastAPI Backend Service (backend/app.py, port 5050)
   ├── Native Swagger UI (/docs), ReDoc (/redoc), OpenAPI (/openapi.json)
   ├── Cookie Session + CSRF Protection + Role-Based Access Control
   ├── Idempotent Sensor Ingestion Outbox (SQL transaction → MongoDB upsert)
   └── CORS & Cloud DB env support (Render + Cloud MySQL + MongoDB Atlas)
       ↓
7. Frontend Web Dashboard (frontend/, port 3000 / Vercel)
   ├── Public Views: Top Navigation Bar, Home, About, Dedicated Login Page
   └── Authenticated Workspace: Overview, Batch Inventory, Location History,
       Sensor Feed (+ live ingestion form), Live Assessments, Sensor Events,
       Quarantine Workflow, Audit Trail, and 10× Dataset Selector
```

---

## 2. Project Phases

### Phase 1: Project Setup & Governance (`TASK-001`)
- Established the repository structure, `.env.example`, `.gitignore`, and dedicated Conda environment (`frostguard`, Python 3.11.18).
- Defined permanent working rules and chronological task logging under `docs/project_log/` and `tasks/task_001_initial_project_setup/`.

### Phase 2: Dataset Understanding & Quality Audit (`TASK-002`, `TASK-003`)
- Inventoried the 19-sheet, 220-column V3 workbook and 46 entity relationships (`TASK-002`).
- Ran statistical profiling and logical/relational integrity audits (`FIND-01`..`FIND-14`) via Jupyter notebooks.
- Documented data quality decisions and synthetic dataset boundaries (`TASK-003`).

### Phase 3: Conceptual, Key/FD & Formal Normalization (`TASK-004`, `TASK-005`, `TASK-006`)
- Designed conceptual ER boundaries (`TASK-004`) and performed functional dependency & key analysis (`TASK-005`).
- Completed formal normalization closure (`TASK-006`), including lossless `DEC-04` reconstruction across all 500 rows and 14 original fields.

### Phase 4: Physical MySQL & MongoDB Implementation (`TASK-007`, `TASK-008`, `TASK-009`)
- **MySQL 8.4 (`TASK-007`, `TASK-008`):** Created 21 relational tables, views (`vw_batch_dashboard`, `vw_cpis`), stored procedures (`sp_compute_cpis`), immutable `audit_log` triggers, and `quarantine_orders` with optimistic version locking. Executed transactional, checksum-verified import.
- **MongoDB 8.0 (`TASK-009`):** Loaded 10,000 time-series sensor observations using deterministic IDs and idempotent upserts.

### Phase 5: Risk & Analytics Engine (`TASK-010`)
- Implemented deterministic cold-chain analytics in `backend/analytics.py`:
  - **CPIS** (5 bounded stress factors: thermal, humidity, light, mechanical, age).
  - **MKT** (numerically stable logarithmic weighted exponential).
  - **ERSL** (expiry-based remaining days floored at zero).
  - **BRPE** (cycle-safe lineage propagation across split batches, occupancy evidence, and shipment windows).
  - **Live Ingestion Calibration (`EXPOSURE-24H-PROTOTYPE-1`)** updating `live_assessments`, `live_risk_assessments`, and reopening/creating `quarantine_orders`.

### Phase 6: Backend API & Swagger Migration (`TASK-011` + FastAPI Upgrade)
- Originally built as a Flask REST API (`TASK-011`), then **rewritten to FastAPI + Uvicorn** (`backend/app.py`, `backend/config.py`) with:
  - Native **Swagger UI** (`/docs`), **ReDoc** (`/redoc`), and **OpenAPI 3.0** (`/openapi.json`).
  - `SessionMiddleware`, `CORSMiddleware` (`CORS_ORIGINS`), and `contextvars`-based dataset scoping.
  - Cloud deployment support for **Render** (`HOST`, `PORT`), **Cloud MySQL** (`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_DATABASE`, `MYSQL_SSL`), and **MongoDB Atlas** (`MONGO_URI`).

### Phase 7: Frontend Dashboard & Redesign (`TASK-012`, `TASK-016` + Top-Nav & Cyan/Aqua Update)
- Built the interactive dashboard (`frontend/index.html`, `frontend/style.css`, `frontend/app.js`) with dropdown filtering, multi-column sorting, pagination, UTC location history (`TASK-016`), batch detail modals, `<canvas>` temperature charts, and sensor ingestion.
- **UI Redesign:** Uses a left sidebar in the signed-in workspace and a top bar on public pages, added dedicated **Home**, **About**, and **Login** pages, styled the interface in a blue-and-white palette, and added `frontend/vercel.json` + configurable `API_BASE` for Vercel deployment.

### Phase 8: Dataset Expansion & System Testing (`TASK-013`, `TASK-014`, `TASK-017`)
- **10× Replicated Demo (`TASK-017`):** Added a separate read-only dataset (`frostguard_expanded_10x`) with 5,000 batches and 100,000 readings selectable from the dashboard.
- **Verification (`TASK-013`):** 87 automated tests in `tests/` (`test_system.py`, `test_dashboard_filters.py`, `test_dataset_selection.py`, `test_dataset_expansion.py`, `test_expanded_integration.py`) verified against the FastAPI backend via `tests/conftest.py`.
- **Documentation & Hygiene (`TASK-014`):** Engineering docs in `docs/implementation/`, project flow in `report/`, and `/data/` excluded from Git tracking via `.gitignore`.
