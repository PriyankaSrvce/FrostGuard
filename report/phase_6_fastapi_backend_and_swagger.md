# Phase 6: FastAPI Backend, Swagger UI & Cloud Deployment Support (`TASK-011` + Upgrade)

**Status:** `[COMPLETE]`  
**Primary Files:** `backend/app.py`, `backend/config.py`, `requirements.txt`, `scripts/run.sh`, `docs/implementation/api.md`, `tasks/task_011_backend_api/README.md`

---

## 1. Why Phase 6 Was Done (and Upgraded to FastAPI)

Initially, `TASK-011` delivered a Flask 3.1.3 API serving both JSON endpoints and static frontend files. During later development, two architectural upgrades were made:
1. **Rewrite from Flask to FastAPI + Uvicorn:** To provide an interactive **Swagger UI (`/docs`)**, **ReDoc (`/redoc`)**, and **OpenAPI 3.0 schema (`/openapi.json`)** natively without custom HTML workarounds, and to decouple the backend API from the frontend static site.
2. **Cloud Readiness (Render + Vercel + Cloud MySQL + MongoDB Atlas):** Added configurable `CORS_ORIGINS`, cross-origin session cookie settings (`SameSite=None; Secure`), `HOST`/`PORT` binding, and Cloud MySQL TLS/SSL connection options (`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_DATABASE`, `MYSQL_SSL`, `MYSQL_SSL_CA`).

---

## 2. How Phase 6 Was Implemented

### 2.1 FastAPI Application & Middleware Stack (`backend/app.py`)
Middlewares are layered in exact order:
1. **`request_context_middleware` (innermost):**
   - Reads `request.session` to bind `_active_dataset` (`original` or `expanded_10x`) and `_current_actor` via `contextvars.ContextVar`.
   - Enforces a `64 KB` (`64 * 1024`) max body size on `POST` requests (`HTTP 413`).
   - Validates that every `POST` body is a JSON object (`dict`), returning `HTTP 400` otherwise.
2. **`SessionMiddleware` (Starlette):**
   - Signs HTTP-only session cookies with `APP_SECRET` (`itsdangerous`).
   - Automatically sets `same_site='none'` and `https_only=True` when `CORS_ORIGINS` is configured (or `lax`/`strict` locally).
3. **`CORSMiddleware` (outermost, when `CORS_ORIGINS` is set):**
   - Allows `GET`, `POST`, `OPTIONS` with `allow_credentials=True` and headers `Content-Type`, `X-CSRF-Token`, `X-FrostGuard-Dataset`, `Idempotency-Key`.

### 2.2 Security & Concurrency Guard (`require_user`)
Every protected route uses `Depends(require_user)` which enforces four checks:
1. **Authentication:** `'username' in request.session` (else `HTTP 401`).
2. **CSRF Protection:** Constant-time comparison (`secrets.compare_digest`) of `X-CSRF-Token` header against `session['csrf']` on all non-`GET` requests (else `HTTP 403`).
3. **Multi-Tab Dataset Consistency:** Compares `X-FrostGuard-Dataset` header against `active_dataset_id()` (returning `HTTP 409` if another tab switched datasets).
4. **Read-Only Dataset Protection:** Rejects mutating writes when `expanded_10x` is active (else `HTTP 403`), while still permitting read-only calculation and lineage previews.

### 2.3 Complete API Endpoint Reference (21 Endpoints + Swagger)

| Tag | Method & Route | Auth / Role | Purpose |
|---|---|---|---|
| *(Redirect)* | `GET /` | Public | Redirects (`307`) to `/docs` (Swagger UI) |
| *(Docs)* | `GET /docs`, `/redoc`, `/openapi.json` | Public | Native FastAPI Swagger UI, ReDoc, and OpenAPI schema |
| `System` | `GET /api/health` | Public | Verifies MySQL (`SELECT 1`) & MongoDB (`ping`) readiness |
| `System` | `POST /api/login` | Public | Verifies `app_users` password hash; returns session + `csrf` |
| `System` | `GET /api/session` | Signed-in | Returns current `username`, `role`, `csrf`, `dataset` |
| `System` | `POST /api/logout` | Signed-in + CSRF | Clears session cookie |
| `System` | `GET /api/datasets` | Signed-in | Lists `original` & `expanded_10x` availability and counts |
| `System` | `POST /api/dataset` | Signed-in + CSRF | Switches session-scoped dataset |
| `Dashboard` | `GET /api/overview` | Signed-in | KPI counts, tier distribution, facility & observation counts |
| `Dashboard` | `GET /api/dashboard-options` | Signed-in | Dropdown choices & UTC date bounds |
| `Dashboard` | `GET /api/batches` | Signed-in | Filtered, sorted, 25-row paginated batch inventory |
| `Dashboard` | `GET /api/batches/{batch_id}` | Signed-in | Batch detail, stress, Mongo readings, BRPE, shipments, children, sensor flags |
| `Dashboard` | `GET /api/location-history` | Signed-in | UTC-filtered observation & shipment timeline |
| `Telemetry & Events` | `GET /api/readings` | Signed-in | Latest 100 MongoDB readings |
| `Telemetry & Events` | `POST /api/sensor-readings` | `admin` / `warehouse_officer` + CSRF | Idempotent ingestion (`Idempotency-Key`), live evaluation & outbox |
| `Telemetry & Events` | `GET /api/live-assessments` | Signed-in | Latest 100 persisted `live_assessments` |
| `Telemetry & Events` | `POST /api/retry-ingestion` | `admin` + CSRF | Retries undelivered `ingestion_outbox` records to MongoDB |
| `Telemetry & Events` | `GET /api/events` | Signed-in | Latest 200 `Sensor_Breach_Event` rows |
| `Analytics & Lineage` | `GET /api/events/{event_id}/propagation` | Signed-in | Evidence-backed exposure graph traversal |
| `Analytics & Lineage` | `POST /api/calculate` | Signed-in + CSRF | Stateless `cpis`, `mkt`, or `ersl` calculator |
| `Analytics & Lineage` | `POST /api/propagate` | Signed-in + CSRF | Bounded split-lineage preview |
| `Operations` | `GET /api/quarantine` | Signed-in | Lists quarantine orders joined with batch product names |
| `Operations` | `POST /api/quarantine/{order_id}` | Role-gated + CSRF | Optimistic-locked (`version`) status transition (`acknowledged` / `released` / `discarded`) |
| `Operations` | `GET /api/audit` | Signed-in | Latest 200 immutable `audit_log` rows |

---

## 3. What Was Produced

- **`backend/app.py`:** Complete FastAPI + Uvicorn backend (~550 lines) with Pydantic models (`LoginPayload`, `DatasetPayload`, `QuarantineTransitionPayload`, `CalculatePayload`, `PropagatePayload`, `SensorReadingPayload`) and global exception handlers (`ApiError`, `RequestValidationError`, `ValueError`/`KeyError`/`TypeError`, `SQLAlchemyError`/`PyMongoError`).
- **`backend/config.py`:** `ContextVar`-based dataset switching and Cloud MySQL/MongoDB configuration.
- **Removed:** Flask dependency (`Flask==3.1.3`), Flask HTML routes (`/`, `/assets/*`), and temporary `backend/openapi.py` helper.

---

## 4. Reproducible Backend & Swagger Verification

### 4.1 Start FastAPI Server
```sh
# Local development with frontend on :3000
CORS_ORIGINS="http://127.0.0.1:3000,http://localhost:3000" \
SESSION_COOKIE_SAMESITE=lax \
SESSION_COOKIE_SECURE=false \
sh scripts/run.sh
```

### 4.2 Verify Swagger & Health Endpoints via `curl`
```sh
curl -s -o /dev/null -w "root=%{http_code}\n" http://127.0.0.1:5050/
curl -s -o /dev/null -w "docs=%{http_code}\n" http://127.0.0.1:5050/docs
curl -s -o /dev/null -w "openapi=%{http_code}\n" http://127.0.0.1:5050/openapi.json
curl -s http://127.0.0.1:5050/api/health
```

### 4.3 End-to-End Authenticated `curl` Workflow (Login → Overview → Calculate)
```sh
# 1. Login and save cookie jar + extract CSRF token
CSRF=$(curl -s -c /tmp/fg_cookies.txt -X POST http://127.0.0.1:5050/api/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"12345"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['csrf'])")

# 2. Fetch overview
curl -s -b /tmp/fg_cookies.txt http://127.0.0.1:5050/api/overview | head -c 300

# 3. Call /api/calculate with CSRF token
curl -s -b /tmp/fg_cookies.txt -X POST http://127.0.0.1:5050/api/calculate \
  -H "Content-Type: application/json" \
  -H "X-CSRF-Token: $CSRF" \
  -d '{"kind":"mkt","temperatures":[5,12],"durations":[2,2]}'
```

---

## 5. Completeness & Gap Tags

| Item | Tag | Notes |
|---|---|---|
| FastAPI rewrite & native Swagger `/docs` | `[COMPLETE]` | All 21 `/api/*` routes ported and verified |
| CORS & Render/Cloud MySQL env configuration | `[COMPLETE]` | Ready for Render + Cloud MySQL + MongoDB Atlas |
| `task_011_backend_api` & `docs/implementation/api.md` | `[COMPLETE]` | Updated to document FastAPI + Uvicorn + Swagger `/docs` + CORS; code lives in `backend/` |
| Production WSGI/ASGI process manager (`render.yaml`) | `[PENDING]` | Can be launched on Render with `uvicorn backend.app:app --host 0.0.0.0 --port $PORT`; `render.yaml` not yet committed |

---

## 6. Viva / Review Talking Points (Phase 6)

- **Q: How did you migrate from Flask to FastAPI without breaking dataset isolation?**  
  **A:** Flask's `has_request_context()` and `session` proxy were replaced in `backend/config.py` with Python's standard `contextvars.ContextVar` (`_active_dataset`), set and reset per request inside `request_context_middleware` in `backend/app.py`.
- **Q: How does `POST /api/quarantine/{order_id}` prevent race conditions?**  
  **A:** It acquires a `SELECT ... FOR UPDATE` row lock inside a transaction and checks that the client's `version` matches the database `version`, returning `HTTP 409` on stale concurrent updates.

---

## 7. Cloud Deployment Architecture (Render + Vercel + Cloud MySQL + MongoDB Atlas)

### 7.1 Environment Variables for Production (Render)

| Variable | Example / Value | Purpose |
|---|---|---|
| `APP_SECRET` | `<random-64-char-secret>` | Signs Starlette `SessionMiddleware` cookies |
| `HOST` | `0.0.0.0` | Binds public interface inside Render container |
| `PORT` | *(injected by Render)* | Uvicorn listening port |
| `CORS_ORIGINS` | `https://frostguard.vercel.app` | Enables `CORSMiddleware` and cross-origin `SameSite=None; Secure` cookies |
| `MYSQL_HOST` | `<aiven-or-tidb-host>` | Managed Cloud MySQL hostname |
| `MYSQL_PORT` | `3306` (or provider port) | Cloud MySQL port |
| `MYSQL_USER` | `frostguard` | Runtime MySQL username |
| `MYSQL_PASSWORD` | `<mysql-password>` | Runtime MySQL password |
| `MYSQL_DATABASE` | `frostguard` | Target MySQL database |
| `MYSQL_SSL` | `true` | Enables TLS for Cloud MySQL (`MYSQL_SSL_CA` optional for custom CA cert) |
| `MONGO_URI` | `mongodb+srv://...` | MongoDB Atlas connection string |

### 7.2 Why Cloud MySQL Was Recommended Over Render PostgreSQL
During Phase 6 planning, two SQL options were evaluated for Render:
1. **Managed Cloud MySQL** (Aiven MySQL free tier, Railway MySQL, TiDB Cloud): 100% compatible with FrostGuard's existing MySQL 8.4 DDL, `vw_batch_dashboard`, `vw_cpis`, `sp_compute_cpis`, `FOR UPDATE`, `INSERT IGNORE`, `ON DUPLICATE KEY UPDATE`, and `@current_user_id` triggers—zero SQL rewrite required.
2. **Render PostgreSQL:** Native to Render, but would require rewriting all 3 SQL files (`001_schema.sql`, `002_operations.sql`, `003_analytics.sql`) and MySQL-specific syntax (`INSERT IGNORE`, `ON DUPLICATE KEY UPDATE`, `JSON_UNQUOTE(JSON_EXTRACT(...))`).

### 7.3 Pydantic Request Models in `backend/app.py`
FastAPI uses Pydantic v2 models (`ConfigDict(extra='allow')`) to validate payloads and populate Swagger UI `/docs` schemas:
- `LoginPayload`: `username`, `password`
- `DatasetPayload`: `dataset` (`'original'` or `'expanded_10x'`)
- `QuarantineTransitionPayload`: `status` (`'acknowledged'`, `'released'`, `'discarded'`), `version`
- `CalculatePayload`: `kind` (`'cpis'`, `'mkt'`, `'ersl'`)
- `PropagatePayload`: `batch_id`, `max_depth` (default `20`)
- `SensorReadingPayload`: `batch_id`, `device_id`, `recorded_at`, `duration_minutes`, `temperature_c`, `humidity_pct`, `light_lux`, `shock_g`

---

## 8. Error Handling & HTTP Status Code Contract

| Status Code | Handler / Source | Meaning |
|---|---|---|
| `200 OK` / `201 Created` | Route handlers | Successful read, calculation, login, or newly inserted sensor reading |
| `202 Accepted` | `POST /api/sensor-readings` | SQL outbox committed, but MongoDB delivery queued for retry (`status: 'queued'`) |
| `307 Temporary Redirect` | `GET /` | Redirects root URL directly to FastAPI Swagger UI (`/docs`) |
| `400 Bad Request` | `request_context_middleware`, `RequestValidationError`, `ValueError`/`KeyError`/`TypeError` | Non-object JSON on `POST`, invalid query param (e.g., `page=garbage`), or out-of-range sensor value |
| `401 Unauthorized` | `require_user`, `login` | Missing/expired session cookie or incorrect username/password |
| `403 Forbidden` | `require_user`, `transition`, `ingest`, `retry_ingestion` | Invalid `X-CSRF-Token`, insufficient role, or write attempted on read-only `expanded_10x` |
| `404 Not Found` | `batch`, `transition`, `propagation`, `ingest`, `event_propagation` | Batch, quarantine order, or breach event ID not found |
| `409 Conflict` | `require_user`, `select_dataset`, `transition`, `ingest` | Stale tab `X-FrostGuard-Dataset`, unready dataset, optimistic lock `version` mismatch, or `Idempotency-Key` payload mismatch |
| `413 Payload Too Large` | `request_context_middleware` | Request body exceeds `64 KB` |
| `503 Service Unavailable` | `SQLAlchemyError`, `PyMongoError` | Database unreachable; returns `{"error": "Database operation failed. Please retry."}` |

---

## 9. Reproducible Python & `curl` Verification for FastAPI Swagger & CORS

```python
"""Verify FastAPI OpenAPI schema and CORS preflight headers in-process."""
import os
from fastapi.testclient import TestClient
from backend.app import app

client = TestClient(app)

# 1. Root redirects to /docs
r_root = client.get('/', follow_redirects=False)
assert r_root.status_code == 307 and r_root.headers['location'] == '/docs'

# 2. Swagger UI & OpenAPI JSON
assert client.get('/docs').status_code == 200
spec = client.get('/openapi.json').json()
assert '/api/login' in spec['paths']
assert '/api/sensor-readings' in spec['paths']
print(f"OpenAPI paths verified: {len(spec['paths'])} routes documented.")
```

---

## 7. Pydantic Schemas, Role Matrix & Error Codes (`backend/app.py`)

### 7.1 Request Models
FastAPI validates incoming JSON payloads using Pydantic v2 models (`ConfigDict(extra='allow')` where arbitrary calculation parameters are accepted):

| Model | Route | Fields |
|---|---|---|
| `LoginPayload` | `POST /api/login` | `username: str`, `password: str` |
| `DatasetPayload` | `POST /api/dataset` | `dataset: Any` (`'original'` or `'expanded_10x'`) |
| `QuarantineTransitionPayload` | `POST /api/quarantine/{order_id}` | `status: str`, `version: Optional[int]` |
| `CalculatePayload` | `POST /api/calculate` | `kind: str` (`'cpis'`, `'mkt'`, `'ersl'`) + calculation-specific keys |
| `PropagatePayload` | `POST /api/propagate` | `batch_id: str`, `max_depth: int = 20` |
| `SensorReadingPayload` | `POST /api/sensor-readings` | `batch_id`, `device_id`, `recorded_at`, `duration_minutes = 10`, `temperature_c`, `humidity_pct`, `light_lux`, `shock_g` |

### 7.2 Role-Based Access Control (RBAC) Matrix

| Role | Read Endpoints | `POST /api/calculate` & `/api/propagate` | `POST /api/sensor-readings` | Quarantine `acknowledged` | Quarantine `released` / `discarded` | `POST /api/retry-ingestion` |
|---|---|---|---|---|---|---|
| `viewer` | Yes | Yes | No (`403`) | No (`403`) | No (`403`) | No (`403`) |
| `warehouse_officer` | Yes | Yes | Yes | Yes | No (`403`) | No (`403`) |
| `quality_manager` | Yes | Yes | No (`403`) | Yes | Yes | No (`403`) |
| `admin` | Yes | Yes | Yes | Yes | Yes | Yes |

### 7.3 Standardized HTTP Error Contract
- **`400 Bad Request`:** Malformed JSON, non-object JSON (`null`, `[]`, primitive), invalid sort/filter/date/hour, or `RequestValidationError`.
- **`401 Unauthorized`:** Missing session cookie or invalid username/password on `/api/login`.
- **`403 Forbidden`:** Missing/mismatched `X-CSRF-Token`, insufficient role, or mutating request on read-only `expanded_10x` dataset.
- **`404 Not Found`:** Missing `batch_id`, `event_id`, or `order_id`.
- **`409 Conflict`:** `Idempotency-Key` reused with different payload, `quarantine_orders.version` mismatch, unready dataset switch, or stale tab `X-FrostGuard-Dataset` mismatch.
- **`413 Payload Too Large`:** `POST` body exceeds `MAX_CONTENT_LENGTH = 64 * 1024` bytes.
- **`503 Service Unavailable`:** `SQLAlchemyError` or `PyMongoError` database outage.

---

## 8. Cloud Deployment Guide (Render + Cloud MySQL + MongoDB Atlas)

### 8.1 Render Web Service Settings
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn backend.app:app --host 0.0.0.0 --port $PORT` (or `HOST=0.0.0.0 sh scripts/run.sh`)
- **Required Environment Variables on Render:**
  - `APP_SECRET` — random 64-char secret string
  - `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`
  - `MYSQL_SSL=true` (or `MYSQL_SSL_CA=/etc/secrets/ca.pem` for Aiven/TiDB)
  - `MONGO_URI` — MongoDB Atlas SRV connection string (`mongodb+srv://...`)
  - `CORS_ORIGINS` — exact Vercel frontend URL (e.g., `https://frostguard.vercel.app`)
  - `SESSION_COOKIE_SAMESITE=none`, `SESSION_COOKIE_SECURE=true` (auto-enabled when `CORS_ORIGINS` is set)

### 8.2 Managed Cloud SQL Options Compatible With FrostGuard
Because FrostGuard uses MySQL 8.4 views, triggers, `FOR UPDATE`, `INSERT IGNORE`, and `sp_compute_cpis`:
1. **Aiven for MySQL / TiDB Cloud Serverless / Railway MySQL (Recommended):** Directly compatible with `database/mysql/*.sql` and `mysql+pymysql` with zero SQL rewrite.
2. **Render PostgreSQL:** Requires porting MySQL-specific syntax (`INSERT IGNORE`, `ON DUPLICATE KEY UPDATE`, `SET @current_user_id`, `JSON_UNQUOTE(JSON_EXTRACT(...))`, and triggers) to PostgreSQL PL/pgSQL.

---

## 9. Reproducible Swagger & Idempotent Ingestion Test (`curl`)

```sh
# 1. Authenticate and capture CSRF token
LOGIN_JSON=$(curl -s -c /tmp/fg.cookies -X POST http://127.0.0.1:5050/api/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"12345"}')
CSRF=$(python -c "import json,sys; print(json.loads(sys.argv[1])['csrf'])" "$LOGIN_JSON")

# 2. Submit a sensor reading with an Idempotency-Key
KEY="demo-$(uuidgen)"
curl -s -b /tmp/fg.cookies -X POST http://127.0.0.1:5050/api/sensor-readings \
  -H "Content-Type: application/json" \
  -H "X-CSRF-Token: $CSRF" \
  -H "Idempotency-Key: $KEY" \
  -d '{
    "batch_id": "BATCH-BCG-202401-0057",
    "device_id": "DEMO-DEV-01",
    "recorded_at": "2024-06-30T14:00:00Z",
    "duration_minutes": 10,
    "temperature_c": 4.5,
    "humidity_pct": 48.0,
    "light_lux": 12.0,
    "shock_g": 0.08
  }'
```

---

## 10. RBAC Permission Matrix Across FastAPI Endpoints

| Role | Read Endpoints (`GET`) | `/api/calculate` & `/api/propagate` | `/api/sensor-readings` | `/api/quarantine/{id}` | `/api/retry-ingestion` |
|---|---|---|---|---|---|
| `viewer` | Allowed | Allowed | `403 Forbidden` | `403 Forbidden` | `403 Forbidden` |
| `warehouse_officer` | Allowed | Allowed | Allowed | `pending` → `acknowledged` only | `403 Forbidden` |
| `quality_manager` | Allowed | Allowed | `403 Forbidden` | `acknowledged` → `released` / `discarded` | `403 Forbidden` |
| `admin` | Allowed | Allowed | Allowed | All valid transitions | Allowed |

### Reproducible `curl` Check for Role Enforcement
```sh
# Confirm unauthenticated access is rejected with HTTP 401
curl -s -o /dev/null -w "unauth_batches=%{http_code}\n" http://127.0.0.1:5050/api/batches
# Expected: unauth_batches=401
```

---

## 10. FastAPI vs. Flask Comparison Summary (Why FastAPI Won)

| Feature | Flask (Original `TASK-011`) | FastAPI (Current) |
|---|---|---|
| **API Docs / Swagger** | Required custom `backend/openapi.py` + CDN HTML | Native `/docs`, `/redoc`, `/openapi.json` built in |
| **Request Validation** | Manual `dict` / `KeyError` checks | Pydantic v2 models (`LoginPayload`, `SensorReadingPayload`, etc.) |
| **Dataset Scoping** | `flask.has_request_context` + `flask.session` | Standard-library `contextvars.ContextVar` (async-safe) |
| **CORS & Cloud Ready** | Manual `after_request` headers | Built-in `CORSMiddleware` + `SessionMiddleware` |
| **ASGI Server** | Flask dev server (`Werkzeug`) | Production-ready `uvicorn` ASGI server |
