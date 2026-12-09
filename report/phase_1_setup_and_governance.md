# Phase 1: Initial Project Setup, Environment & Governance (`TASK-001`)

**Status:** `[COMPLETE]`  
**Primary Directory:** `tasks/task_001_initial_project_setup/`  
**Key Files:** `.env.example`, `.gitignore`, `requirements.txt`, `compose.yaml`, `scripts/initialize_environment.py`, `scripts/setup.sh`, `tasks/task_001_initial_project_setup/verification_evidence.md`

---

## 1. Why Phase 1 Was Done

A hybrid SQL–NoSQL research and software prototype involving raw pharmaceutical cold-chain datasets, Jupyter notebooks, relational databases, document stores, a REST API, and a web dashboard requires strict structural and operational discipline from day one. Without an isolated environment and explicit governance rules:

1. **Raw Research Data Corruption:** Ad-hoc scripts or database loaders could accidentally overwrite or mutate the immutable source Excel workbook (`FROSTGUARD_Master_FINAL_v3.xlsx`).
2. **Dependency Drift:** Mixing host Python (`3.13.9`) packages with project-specific libraries (`pandas`, `SQLAlchemy`, `PyMySQL`, `pymongo`, `fastapi`, `uvicorn`) causes irreproducible builds.
3. **Secret Leakage:** Database passwords, Flask/FastAPI session signing keys (`APP_SECRET`), and local admin credentials (`work/local_access.txt`) could be committed to Git.
4. **Traceability Loss:** Without chronological task logs and verification evidence, architectural decisions (such as why certain BCNF claims were later revised) would be lost.

Phase 1 therefore established the **directory hierarchy**, **dedicated Python environment**, **Docker Compose database isolation**, **secret management**, and **Permanent Working Rules (Sections A–K)**.

---

## 2. How Phase 1 Was Implemented

### 2.1 Repository Directory Scaffolding
The root workspace was structured into clear functional boundaries:

| Directory | Purpose |
|---|---|
| `backend/` | FastAPI application (`app.py`), database/dataset config (`config.py`), deterministic analytics (`analytics.py`) |
| `frontend/` | Static web dashboard (`index.html`, `style.css`, `app.js`, `vercel.json`) |
| `database/` | Physical MySQL DDL, operational triggers/views, and analytical routines (`database/mysql/*.sql`) |
| `scripts/` | Setup, environment initialization, ETL loading, dataset expansion, and server runner scripts |
| `tasks/` | Chronological task artifacts (`task_001`..`task_017`, excluding `task_015` `[MISSING]`) |
| `docs/` | Implementation guides (`docs/implementation/*.md`) and project logs (`docs/project_log/`) |
| `tests/` | Automated `pytest` verification suite (`87` tests) |
| `work/` | Git-ignored local credentials (`work/local_access.txt`) and scratch reference files |
| `data/` | Raw, normalized, and expanded datasets (now excluded from Git via `.gitignore`) |
| `report/` | Comprehensive per-phase documentation and project flow |

### 2.2 Dedicated Conda Environment (`frostguard`)
Host tools verified in `README.md` and `TASK-001`:
- **OS:** macOS
- **Git:** `/opt/homebrew/bin/git` (`2.52.0`)
- **Conda:** `/opt/anaconda3/bin/conda` (`26.1.1`)
- **Dedicated Python Environment:** `/opt/anaconda3/envs/frostguard` (`Python 3.11.18`)

Core Python packages pinned in `requirements.txt`:

```text
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
itsdangerous>=2.2.0
httpx>=0.27.0
SQLAlchemy==2.1.9
PyMySQL==1.2.4
pymongo==4.20.2
pandas==3.1.1
openpyxl==3.1.5
pytest==9.2.0
```

*(Note: `Flask==3.1.3` was originally used in `TASK-011` and replaced by `fastapi`, `uvicorn[standard]`, `itsdangerous`, and `httpx` during the Phase 6 FastAPI upgrade.)*

### 2.3 Secret & Environment Initialization (`scripts/initialize_environment.py`)
Rather than hardcoding credentials in source code or `compose.yaml`, `scripts/initialize_environment.py` generates cryptographically random local secrets into `.env` (file mode `0600`, ignored by Git):
- `MYSQL_ROOT_PASSWORD`
- `MYSQL_PASSWORD`
- `MYSQL_EXPANDED_PASSWORD`
- `APP_SECRET` (used to sign HTTP-only session cookies in FastAPI's `SessionMiddleware`)

`compose.yaml` enforces these variables using `${VAR:?Set VAR}` so containers fail fast rather than starting with weak defaults:

```yaml
services:
  mysql:
    image: mysql:8.4
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD:?Set MYSQL_ROOT_PASSWORD}
      MYSQL_DATABASE: frostguard
      MYSQL_USER: frostguard
      MYSQL_PASSWORD: ${MYSQL_PASSWORD:?Set MYSQL_PASSWORD}
    ports:
      - '127.0.0.1:3307:3306'
    volumes:
      - mysql_data:/var/lib/mysql
    healthcheck:
      test: ['CMD-SHELL', 'mysqladmin ping -h localhost -uroot -p"$$MYSQL_ROOT_PASSWORD"']
      interval: 5s
      retries: 30
  mongo:
    image: mongo:8.0
    ports:
      - '127.0.0.1:27018:27017'
    volumes:
      - mongo_data:/data/db
    healthcheck:
      test: ['CMD', 'mongosh', '--quiet', '--eval', 'db.adminCommand({ping:1})']
      interval: 5s
      retries: 30
volumes:
  mysql_data:
  mongo_data:
```

Notice two critical security choices in `compose.yaml`:
1. **Loopback Binding (`127.0.0.1:3307` and `127.0.0.1:27018`):** Databases are never exposed on `0.0.0.0` to the local network.
2. **Non-Default Host Ports (`3307` / `27018`):** Avoids collisions with any host-installed MySQL (`3306`) or MongoDB (`27017`).

### 2.4 `.gitignore` & Dataset Exclusion Policy
Initially, `.gitignore` excluded `.env`, `.venv/`, `__pycache__/`, `node_modules/`, `*.log`, `.DS_Store`, `/scratch/`, `/frostguard/`, and `/work/`, while keeping `data/` tracked for research evaluation.  
During recent repository hygiene updates, `/data/` (`data/generated/`, `data/normalized/exports/`, `data/processed/cleaned/`, `data/processed/transformed/`, `data/raw/`) was added to `.gitignore` and untracked from the Git index via `git rm -r --cached data/` so large JSON/Excel datasets stay locally on disk without bloating Git commits.

### 2.5 Full Bootstrap Orchestration (`scripts/setup.sh`)
The entire local stack can be bootstrapped idempotently from a single shell script (`scripts/setup.sh`):

```sh
#!/bin/sh
# Representative setup sequence documented in docs/implementation/setup.md
conda activate frostguard
python -m pip install -r requirements.txt
sh scripts/setup.sh
sh scripts/run.sh
```

Inside `scripts/setup.sh`, the pipeline runs in strict sequence:
1. `scripts/initialize_environment.py` — creates `.env` if absent.
2. `docker compose -p frostguard up -d --wait` — starts MySQL 8.4 & MongoDB 8.0 and waits for healthchecks.
3. `scripts/prepare_database.py` — validates/builds normalized JSON exports.
4. `scripts/load_database.py` — loads MySQL tables + MongoDB readings transactionally.
5. `scripts/install_operations.py` — installs views, procedures, triggers, and runtime SQL permissions.
6. `scripts/bootstrap_account.py` — creates the initial admin user and writes credentials to `work/local_access.txt` (`0600`).

---

## 3. What Was Produced

| Artifact | Location | Role |
|---|---|---|
| Environment template | `.env.example` | Documents all supported environment variables |
| Git ignore rules | `.gitignore` | Excludes `.env`, `/work/`, `/data/`, caches, logs |
| Dependency manifest | `requirements.txt` | Pins Python packages for `frostguard` env |
| Container orchestration | `compose.yaml` | Defines isolated MySQL 8.4 and MongoDB 8.0 services |
| Setup & runner scripts | `scripts/setup.sh`, `scripts/run.sh` | One-command setup and Uvicorn server startup |
| Verification evidence | `tasks/task_001_initial_project_setup/verification_evidence.md` | Records host tool versions and initial checks |

---

## 4. Reproducible Verification Commands

```sh
# 1. Verify Python environment and key packages
/opt/anaconda3/envs/frostguard/bin/python --version
/opt/anaconda3/envs/frostguard/bin/python -c "import fastapi, uvicorn, sqlalchemy, pymysql, pymongo, pandas, pytest; print('Environment OK')"

# 2. Verify Docker Compose configuration syntax
docker compose -p frostguard config

# 3. Verify .gitignore excludes secrets, work, and datasets
git check-ignore -v .env work/local_access.txt data/
```

---

## 5. Completeness & Gap Tags

| Item | Tag | Notes |
|---|---|---|
| Directory structure & `.env.example` | `[COMPLETE]` | Present and verified |
| Dedicated Conda env (`frostguard`) | `[COMPLETE]` | Python `3.11.18` with FastAPI, Uvicorn, SQLAlchemy, PyMySQL, PyMongo, pytest |
| Docker Compose MySQL + MongoDB | `[COMPLETE]` | Loopback-bound ports `3307` and `27018` with persistent named volumes |
| Dataset exclusion in `.gitignore` | `[COMPLETE]` | `/data/` ignored and untracked from Git index while preserved locally |
| Governance rules reference link | `[COMPLETE]` | Replaced the broken external `DBMS_EL` `file://` link in `README.md` with a clean note |

---

## 7. Detailed Script-by-Script Walkthrough (Phase 1 Bootstrap)

### 7.1 `scripts/initialize_environment.py`
**Purpose:** Creates `.env` from scratch (or preserves existing keys) with cryptographically strong random secrets generated via Python's `secrets` module, and locks file permissions to `0600` (owner read/write only).

Key environment variables managed:

| Variable | Default / Generation | Purpose |
|---|---|---|
| `APP_SECRET` | `secrets.token_urlsafe(32)` | Signs FastAPI `SessionMiddleware` session cookies |
| `MYSQL_ROOT_PASSWORD` | `secrets.token_urlsafe(24)` | MySQL root password for schema/trigger DDL |
| `MYSQL_PASSWORD` | `secrets.token_urlsafe(24)` | Restricted runtime `frostguard` MySQL user password |
| `MYSQL_EXPANDED_PASSWORD` | `secrets.token_urlsafe(24)` | Read-only `frostguard_expanded_reader` password (`TASK-017`) |
| `MONGO_URI` | `mongodb://127.0.0.1:27018` | Local or MongoDB Atlas connection string |
| `MYSQL_HOST` / `MYSQL_PORT` | `127.0.0.1` / `3307` | Overridable for Cloud MySQL (Aiven, TiDB, Railway) |
| `CORS_ORIGINS` | *(empty locally)* | Comma-separated frontend origins (e.g., Vercel URL) |

### 7.2 `scripts/setup.sh` Execution Order
Why the order matters:
1. `initialize_environment.py` must run **first** because `compose.yaml` interpolates `${MYSQL_ROOT_PASSWORD}` and `${MYSQL_PASSWORD}` at container creation time.
2. `docker compose -p frostguard up -d --wait` blocks until both `mysql` (`mysqladmin ping`) and `mongo` (`db.adminCommand({ping:1})`) pass their healthchecks.
3. `prepare_database.py` validates the raw workbook checksum and exports normalized JSON files into `data/normalized/exports/`.
4. `load_database.py` creates the 21 MySQL tables, loads all rows inside an atomic transaction, and upserts 10,000 documents into MongoDB.
5. `install_operations.py` installs `002_operations.sql` (triggers, audit log, quarantine, live assessments) and `003_analytics.sql` (views, `sp_compute_cpis`), and restricts runtime SQL privileges.
6. `bootstrap_account.py` creates the initial admin account and writes `work/local_access.txt` (`0600`).

### 7.3 `scripts/run.sh` Server Launcher
```sh
#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
FROSTGUARD_PYTHON="${FROSTGUARD_PYTHON:-/opt/anaconda3/envs/frostguard/bin/python}"
exec "$FROSTGUARD_PYTHON" -m backend.app
```
- Uses `exec` so signals (`SIGTERM`/`SIGINT`) go directly to the Uvicorn process.
- Supports `HOST` (default `127.0.0.1`, set `0.0.0.0` on Render) and `PORT` (default `5050`, Render injects `$PORT`).

---

## 8. `.gitignore` & Git Hygiene Strategy

A common pitfall in data-engineering repositories is accidentally committing:
- `.env` credentials or `work/local_access.txt`
- Large Excel workbooks or multi-megabyte JSON exports (`data/generated/expanded_10x/` alone holds 5,000 batches and 100,000 telemetry records)
- Python bytecode (`__pycache__/`, `.pytest_cache/`) and macOS `.DS_Store` files

### Implemented `.gitignore` Rules for Datasets
```gitignore
# Dataset & Research Asset Handling Policy
# -----------------------------------------------------------------------------
# Exclude datasets from Git tracking (local files remain on disk).
/data/
data/generated/
data/normalized/exports/
data/processed/cleaned/
data/processed/transformed/
data/raw/
```
And to untrack already-committed dataset files without deleting them locally:
```sh
git rm -r --cached data/
```

---

## 9. Viva / Review Talking Points (Phase 1)

- **Q: Why bind MySQL to port `3307` and MongoDB to `27018` instead of default `3306` / `27017`?**  
  **A:** Binding to non-default loopback ports (`127.0.0.1:3307` and `127.0.0.1:27018`) prevents collisions with any pre-installed host MySQL/MongoDB instances and ensures databases are never exposed on `0.0.0.0` (public network interfaces) during local development.
- **Q: Why separate `MYSQL_ROOT_PASSWORD` from `MYSQL_PASSWORD`?**  
  **A:** Principle of least privilege: schema DDL, trigger creation, and privilege grants use root during `setup.sh`, whereas the live FastAPI backend runs as the restricted `frostguard` SQL user with only data/procedure permissions.
- **Q: Why use a dedicated Conda environment (`frostguard`)?**  
  **A:** Locks Python to `3.11.18` and isolates FastAPI, SQLAlchemy, PyMySQL, PyMongo, and Pandas versions from system Python (`3.13.9`), guaranteeing reproducible notebook execution and test runs.

---

## 10. Reproducible End-to-End Phase 1 Verification Script

```python
"""Verify Phase 1 environment invariants without mutating any state."""
from pathlib import Path
import os

root = Path('.')
required_files = [
    '.gitignore', '.env.example', 'compose.yaml',
    'requirements.txt', 'scripts/setup.sh', 'scripts/run.sh',
]
for rel in required_files:
    path = root / rel
    assert path.exists(), f'Missing required file: {rel}'

gitignore_text = (root / '.gitignore').read_text()
for pattern in ['/data/', '/work/', '.env', '__pycache__/']:
    assert pattern in gitignore_text, f'Missing .gitignore rule: {pattern}'

print('Phase 1 invariants verified successfully.')
```

---

## 11. Complete Setup Checklist & Troubleshooting Guide

| Step | Command | Expected Output / Effect | Common Failure & Fix |
|---|---|---|---|
| 1 | `conda activate frostguard` | Shell prompt switches to `(frostguard)` | Run `conda env list` to verify `/opt/anaconda3/envs/frostguard` exists |
| 2 | `python -m pip install -r requirements.txt` | Installs FastAPI, Uvicorn, SQLAlchemy, PyMySQL, PyMongo, Pandas, Pytest | Ensure `pip` belongs to `frostguard` (`which pip`) |
| 3 | `open -a Docker` | Docker Desktop daemon starts | Wait until `docker info` exits `0` |
| 4 | `docker compose -p frostguard up -d --wait` | `frostguard-mysql-1` and `frostguard-mongo-1` become `Healthy` | Check ports `3307` and `27018` are free (`lsof -i :3307 -i :27018`) |
| 5 | `sh scripts/setup.sh` | Generates `.env`, loads 21 SQL tables + 10,000 Mongo docs, creates `work/local_access.txt` | Re-run safely; setup is idempotent |
| 6 | `sh scripts/run.sh` | Starts Uvicorn on `http://127.0.0.1:5050` | Free port `5050` if already occupied (`lsof -ti:5050 \| xargs kill -9`) |

### Local Access File Permissions (`work/local_access.txt`)
`scripts/bootstrap_account.py` writes the generated local administrator credentials to `work/local_access.txt` with POSIX mode `0600` (`-rw-------`). Neither `.env` nor `work/` is tracked by Git.

---

## 11. Environment & Dependency Matrix (Verified Host Tools)

Per `README.md` Section 5 (Permanent Working Rule H), the following host and Conda environment tools were verified during setup:

| Layer / Tool | Path / Package | Verified Version / Status |
|---|---|---|
| Operating System | macOS (`darwin`) | Verified host OS |
| Version Control | `/opt/homebrew/bin/git` | `git version 2.52.0` |
| Environment Manager | `/opt/anaconda3/bin/conda` | `conda 26.1.1` |
| Host Base Python | `/opt/anaconda3/bin/python3` | `Python 3.13.9` |
| Project Python Env | `/opt/anaconda3/envs/frostguard/bin/python` | `Python 3.11.18` |
| Relational DBMS | Docker `mysql:8.4` (`frostguard-mysql-1`) | Port `127.0.0.1:3307` |
| NoSQL DBMS | Docker `mongo:8.0` (`frostguard-mongo-1`) | Port `127.0.0.1:27018` |
| Web Framework | `fastapi` + `uvicorn[standard]` | Upgraded from `Flask==3.1.3` in Phase 6 |
| ORM / SQL Driver | `SQLAlchemy==2.1.9` + `PyMySQL==1.2.4` | Verified |
| MongoDB Driver | `pymongo==4.20.2` | Verified |
| Data / Notebooks | `pandas==3.1.1`, `openpyxl==3.1.5`, `ipykernel` | Verified |
| Testing | `pytest==9.2.0`, `httpx` | 87 passing tests |

---

## 12. Setup Troubleshooting & Operational Recovery

1. **Docker Desktop Not Running:**  
   If `docker compose -p frostguard up -d --wait` fails with `Cannot connect to the Docker daemon`, launch Docker Desktop (`open -a Docker`), wait for the daemon socket, and re-run `docker compose -p frostguard up -d --wait`.
2. **Port `3000` Occupied by Another Service (e.g., Grafana):**  
   Check with `lsof -nP -iTCP:3000 -sTCP:LISTEN` and stop the conflicting container/service (e.g., `docker stop solarselect-grafana-1`) before launching the FrostGuard frontend preview on port `3000`.
3. **Clean Shutdown of All Local Services:**
   ```sh
   docker compose -p frostguard stop
   ```
   Named Docker volumes (`mysql_data`, `mongo_data`) persist imported records and `app_users` accounts across restarts.
