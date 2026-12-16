# ❄️ FrostGuard

**Hybrid SQL–NoSQL Multi-Factor Cold-Chain Batch Integrity & Risk Propagation Intelligence System**

FrostGuard is a full-stack pharmaceutical and vaccine cold-chain monitoring platform combining **MySQL 8.4** (relational batch lineage, RBAC, quarantine workflows, immutable audit logs) with **MongoDB 8.0** (time-series sensor telemetry and operator accounts), exposed through a **FastAPI** backend with interactive **Swagger UI** and a responsive web dashboard.

---

## Key Capabilities

- **Hybrid SQL–NoSQL Persistence:**
  - **MySQL 8.4 (`:3307`)**: 21 core normalized tables + operational, trip, early-warning, hash-chain, and device-registry tables (`001`–`008` SQL scripts), analytical views (`vw_batch_dashboard`, `vw_cpis`), stored procedures (`sp_compute_cpis`, `sp_evaluate_ersl`, `sp_lineage`), version-locked `quarantine_orders`, `ingestion_outbox`, and trigger-protected immutable `audit_log`.
  - **MongoDB 8.0 (`:27018`)**: Time-series `sensor_readings` (`10,000` source observations; `100,000` in the 10× demo), `app_users` operator store, and geospatial `trip_points`.
- **FastAPI Backend & Native Swagger UI (`/docs`):**
  - 21 REST endpoints with cookie-based sessions, `X-CSRF-Token` protection, role-based access control (`viewer`, `warehouse_officer`, `quality_manager`, `admin`), and CORS support for decoupled **Vercel + Render** deployment.
  - First-time account registration (`POST /api/register`) and **username or email** sign-in (`POST /api/login`) stored in MongoDB `app_users` with MySQL sync. Repeated failed sign-ins are temporarily rate-limited.
- **Multi-Factor Cold-Chain Analytics (`backend/analytics.py`):**
  - **CPIS** (Composite Product Integrity Score across thermal, humidity, light, mechanical shock, and age).
  - **MKT** (Log-sum-exp stabilized Mean Kinetic Temperature).
  - **ERSL** (Effective Remaining Shelf Life with excursion penalties).
  - **BRPE** (Cycle-safe exposure graph propagation across co-located storage, shipment windows, and split-batch lineage).
  - **Live Ingestion (`EXPOSURE-24H-PROTOTYPE-1`)**: Idempotent `POST /api/sensor-readings` outbox pipeline that updates live assessments and triggers/reopens quarantine orders.
- **Interactive Web Dashboard (`frontend/`):**
  - Public **Home**, **About**, and **Sign in / Create account** flow before entering the workspace.
  - Workspace views: Overview, Batch inventory (filters/sorting/pagination), UTC Location history, Sensor feed (+ live ingestion form), Live assessments, Sensor events, Quarantine management, Audit trail, Batch detail modal with `<canvas>` temperature chart, and **10× replicated demo** dataset switcher.

---

## Architecture

```text
┌─────────────────────────┐       HTTPS / CORS + Cookies       ┌──────────────────────────────┐
│  Frontend Dashboard     │ ─────────────────────────────────▶ │  FastAPI Backend (Uvicorn)   │
│  frontend/ (Vercel)     │                                    │  backend/app.py (:5050)      │
│  :3000 (local preview)  │ ◀───────────────────────────────── │  Swagger UI: /docs           │
└─────────────────────────┘                                    └──────────────┬───────────────┘
                                                                              │
                                                ┌─────────────────────────────┴─────────────────────────────┐
                                                ▼                                                           ▼
                                 ┌─────────────────────────────┐                             ┌─────────────────────────────┐
                                 │  MySQL 8.4 (:3307)          │                             │  MongoDB 8.0 (:27018)       │
                                 │  Batches, Products, Views,  │                             │  sensor_readings,           │
                                 │  Quarantine, Audit Triggers │                             │  app_users                  │
                                 └─────────────────────────────┘                             └─────────────────────────────┘
```

---

## Quick Start (Local)

### 1. Environment & Dependencies
Requires **Python 3.11** (dedicated `frostguard` Conda environment) and **Docker Desktop**:

```sh
conda activate frostguard
python -m pip install -r requirements.txt
```

### 2. First-Time Database & Account Bootstrap
Creates `.env` secrets, starts MySQL & MongoDB via Docker Compose, loads the normalized dataset, installs views/triggers, and creates an initial admin account (`work/local_access.txt`):

```sh
sh scripts/setup.sh
```

### 3. Run Locally

1. **Start Databases:**
   ```sh
   docker compose -p frostguard up -d --wait
   ```
2. **Start FastAPI Backend + Swagger UI (`http://127.0.0.1:5050/docs`):**
   ```sh
   CORS_ORIGINS="http://127.0.0.1:3000,http://localhost:3000" \
   SESSION_COOKIE_SAMESITE=lax \
   SESSION_COOKIE_SECURE=false \
   sh scripts/run.sh
   ```
3. **Start Frontend Dashboard (`http://127.0.0.1:3000`):**
   ```sh
   /opt/anaconda3/envs/frostguard/bin/python scripts/serve_frontend.py
   ```
   *(Or run `sh scripts/demo.sh` to start databases, backend, and frontend together.)*
4. **Stop Services:** Press `Ctrl + C` in the backend/frontend terminals, then run:
   ```sh
   docker compose -p frostguard stop
   ```

### 4. Run Automated Tests
```sh
python -m pytest tests -q   # inside the frostguard environment
# 157 passed
```

### 5. Final demo: live simulation
```sh
sh scripts/demo.sh                 # databases, prerequisite check (builds anything missing), backend and dashboard; Ctrl+C stops the servers
```
Sign in at http://127.0.0.1:3000 and open **Live simulation**: load batches into a vehicle, drive it on a simulated 2024 clock, trigger faults and attacks, and watch the route line turn amber and red. Eight saved scenarios are on the setup screen. `frontend/demo.html` plays recorded runs with no backend (offline backup). Talk track: [demo/DEMO_SCRIPT.md](demo/DEMO_SCRIPT.md). `python scripts/demo_check.py` lists what the demo needs; `python scripts/make_demo.py` rebuilds and re-checks the scenarios. Simulations are **simulated data** and write nothing to the database.

### 6. Synthetic trips and experiments (enhancement work)
```sh
python -m synthetic.generator --seed 20261215      # writes data/generated/synthetic_trips_v1 (seeded, with manifest)
python scripts/load_synthetic_trips.py             # creates the trip tables and loads them (needs the databases running)
python scripts/install_early_warning.py           # high-value product table and the dispatch guard trigger (needs MYSQL_ROOT_PASSWORD)
python scripts/install_extras.py                    # Scan_Event and Record_Chain (needs MYSQL_ROOT_PASSWORD)
python scripts/install_devices.py                   # device registry and trip device ids, B13b (needs MYSQL_ROOT_PASSWORD)
python scripts/seal_records.py                      # hash-chain every trip's sensor records (prints the head hash to keep)
python scripts/install_operations.py               # acknowledgement/escalation columns, email outbox table, adopted index (needs MYSQL_ROOT_PASSWORD)
python scripts/load_trip_points_mongo.py           # trip points into MongoDB with a geospatial index
python scripts/train_models.py                    # trains the models chosen in E3-E5 (needs scikit-learn and torch, in requirements.txt)
python scripts/run_early_warning.py                # rules + forecast + threat-type estimate on every stored trip; writes threat events and incident reports
python experiments/e1_profile.py                   # E1; also e2_validate.py, e7_weights_tiers.py, e8_shelf_life.py ... e15_unknown_device.py
```
Trip data is **synthetic**: GPS, movement and attacks are simulated. Method, parameters and results are in `docs/enhancement/` (start with its README and `plan.md`).

---

## Cloud Deployment (Vercel + Render)

- **Frontend (Vercel):** Deploy `frontend/` (`frontend/vercel.json` rewrites `/assets/*` → `/*`). Set `<meta name="frostguard-api-base" content="https://<your-render-url>.onrender.com">` in `frontend/index.html`.
- **Backend (Render):** Run `uvicorn backend.app:app --host 0.0.0.0 --port $PORT` with `APP_SECRET`, `CORS_ORIGINS`, `MONGO_URI` (MongoDB Atlas), and Cloud MySQL variables (`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`, `MYSQL_SSL=true`).

---

## Repository Structure

```text
FrostGuard-main/
├── backend/                  # FastAPI app (app.py), config.py, analytics.py, early_warning.py, cyber_signals.py, devices.py, extras.py, operations.py, simulation.py
├── frontend/                 # Static UI (index.html, style.css, app.js, ops.js, sim.js, demo.html, vercel.json)
├── database/mysql/           # 001_schema.sql – 008_devices.sql (tables, triggers, views, trips, early warning, devices)
├── synthetic/                # Seeded synthetic trip generator and its documented parameters
├── ml/                       # Features, PyTorch/sklearn models, runtime, threat classifier (models/model_card.json)
├── experiments/              # Experiment scripts E1–E15 (results in docs/enhancement/results/)
├── demo/                     # Live demo script (DEMO_SCRIPT.md) and 8 scenario JSONs
├── scripts/                  # setup.sh, run.sh, demo.sh, serve_frontend.py, loaders, 10x expansion, repair & sealing
├── tests/                    # 157 automated tests + FastAPI TestClient adapter (conftest.py)
├── report/                   # Detailed 300+ line per-phase reports (Phases 1–8), flow & schema images
├── docs/implementation/      # API, setup, filters, roadmap, dataset expansion & audit docs
├── docs/enhancement/         # Enhancement backlog, method, experiment log & decision log
├── tasks/                    # Chronological task workspaces (task_001 – task_028 summaries)
├── output/technical_report/  # Generated technical report (PDF, DOCX, figures)
├── compose.yaml              # Docker Compose for MySQL 8.4 & MongoDB 8.0
└── requirements.txt          # Python dependencies
```

*(Note: `data/`, `work/`, and `.env` are excluded from Git tracking via `.gitignore`.)*

---

## Documentation & Phase Reports

- **Per-Phase Reports:** [report/README.md](report/README.md) · [End-to-End Flow](report/project_flow_and_phases.md)
- **Schema Diagrams & Code Images:** [Hybrid Schema](report/mysql_mongodb_schema.png) · [MySQL DDL](report/mysql_schema_code.png) · [MongoDB Schema](report/mongodb_schema_code.png)
- **Setup & Local Run:** [docs/implementation/setup.md](docs/implementation/setup.md) · [Live Demo Script](demo/DEMO_SCRIPT.md)
- **API Reference:** [docs/implementation/api.md](docs/implementation/api.md) (or live at `/docs` when running)
- **Dashboard Filters & History:** [docs/implementation/dashboard_filters.md](docs/implementation/dashboard_filters.md)
- **10× Replicated Demo:** [docs/implementation/dataset_expansion.md](docs/implementation/dataset_expansion.md)
- **Enhancement Experiments & ML:** [docs/enhancement/README.md](docs/enhancement/README.md) · [Model Card](models/model_card.json)
- **Roadmap & Design Decisions:** [docs/implementation/roadmap.md](docs/implementation/roadmap.md)
- **Verification & Scope:** [docs/implementation/verification.md](docs/implementation/verification.md)

---

## Known Audit & Research Boundaries

- **Raw Workbook Import Precision:** [docs/implementation/raw_data_integrity_audit.md](docs/implementation/raw_data_integrity_audit.md) confirmed the raw workbook is unchanged and flagged import precision defects affecting 50 phone numbers and 6,948 timestamps (repair script provided at `scripts/repair_import_precision.py`).
- **Research & Simulation Boundaries:** Live batch ingestion uses explicit prototype calibration (`EXPOSURE-24H-PROTOTYPE-1`). Synthetic trips, ML forecast/threat-type models (`ml/`, `models/model_card.json`), and live simulation scenarios (`demo/`) operate on simulated data; clinical/field calibration remains future work.
