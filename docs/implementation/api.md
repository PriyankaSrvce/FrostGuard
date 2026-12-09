# API reference

> **FastAPI & Swagger UI:** The backend runs on **FastAPI + Uvicorn** (`backend/app.py`). Interactive API docs are served at `/docs` (Swagger UI), `/redoc` (ReDoc), and `/openapi.json` (`GET /` redirects to `/docs`). Cross-origin deployment (Vercel → Render) is configured via `CORS_ORIGINS`, `SESSION_COOKIE_SAMESITE`, `SESSION_COOKIE_SECURE`, `HOST`, and `PORT`.

All resource endpoints require a signed-in session. POST requests after login require the X-CSRF-Token returned by login. JSON request bodies must be objects. SQL values are parameterized.

| Method | Route | Behaviour |
|---|---|---|
| GET | /api/health | Checks MySQL and Mongo readiness |
| POST | /api/login | Accepts username and password, returns session and CSRF token |
| GET | /api/session | Current username and role |
| POST | /api/logout | Clears session |
| GET | /api/overview | Dataset and integrity metrics |
| GET | /api/dashboard-options | Batch, product, facility dropdown choices and source date bounds |
| GET | /api/batches | Exact dropdown filters, search, sorting and numbered pages |
| GET | /api/location-history | Imported observation and shipment history by batch, place and UTC time window |
| GET | /api/batches/{id} | Batch, stress, readings, risk evidence, shipments, children |
| GET | /api/readings | Latest 100 Mongo readings |
| GET | /api/events | Latest 200 imported events |
| GET | /api/events/{id}/propagation | Re-evaluate evidence-backed exposure graph |
| POST | /api/propagate | Evaluate bounded split lineage from batch_id |
| GET | /api/quarantine | Quarantine orders |
| POST | /api/quarantine/{id} | Transition with status and expected version |
| GET | /api/audit | Latest 200 append-only audit records |
| POST | /api/calculate | CPIS, MKT or ERSL calculation |
| POST | /api/sensor-readings | Validated sensor ingestion with Idempotency-Key |
| POST | /api/retry-ingestion | Administrator retry of queued Mongo writes |

## Roles

viewer reads data and runs calculation previews. warehouse_officer can ingest readings and acknowledge pending quarantine orders. quality_manager can acknowledge and resolve orders. admin can perform all exposed operations and retry queued ingestion. Release and discard require a quality_manager or admin. Terminal orders reject subsequent transitions. Each update checks a version under a row lock and records the actor through a database trigger.

## Calculation payloads

CPIS uses kind=cpis, stresses and weights dictionaries with thermal, humidity, light, mechanical and age. Values must be finite and within [0,1]. Weights must sum to one within 0.000001.

MKT uses kind=mkt, temperatures in Celsius, matching positive durations, and optional activation_energy in J/mol, default 83144. The implementation uses a stable logarithmic weighted exponential expression.

ERSL uses kind=ersl, expiry and assessed_on as YYYY-MM-DD, a severities list drawn from low/medium/high/critical, and optional penalty_per_unit, default 3. The result floors remaining shelf life at zero.

Ingestion requires batch_id, device_id, recorded_at with timezone, temperature_c, humidity_pct, light_lux and shock_g. The source product limits determine excursion flags. Ingestion records observations and flags. Live readings also create a transactional assessment, excursion flags, direct/split-lineage risk records and quarantine orders when needed. Live events are represented by excursion_flags in live_assessments. Imported Sensor_Breach_Event records retain their source provenance.

GET /api/live-assessments returns the latest 100 persisted live assessments. Sensor ingestion accepts optional duration_minutes, default ten. Live results use EXPOSURE-24H-PROTOTYPE-1 as described in roadmap.md. Sensor feed and live assessment navigation are available in the dashboard.

## Dashboard filter contract

`GET /api/batches` accepts optional `batch_id`, `product_id`, `facility_id`, `tier`, legacy `search`, `sort`, `direction` and `page`. Sort values are `batch_id`, `product`, `facility`, `cpis`, `shelf_life`, `expiry`, `tier`. Defaults are batch_id ascending.

`GET /api/location-history` accepts `batch_id`, `product_id`, `facility_id`, `date` (YYYY-MM-DD), `hour` (0–23, requires date), `kind` (observation or shipment), `sort`, `direction` and `page`. Sort values are `time`, `batch_id`, `product`, `facility`, `kind`. The API defaults to time ascending, and the dashboard explicitly requests descending. An empty filter means all values. A day or hour uses a UTC half-open interval. Observation timestamps fall inside it, and shipment intervals overlap it. Facility matches the observed location or either shipment endpoint.

Both endpoints return `items`, `total`, `page` and `page_size` (25). Page is bounded to 1–1,000,000. Sorting happens before pagination with an identifier tie-breaker. History includes ISO UTC `occurred_at`/`ended_at`, `kind`, `record_id`, batch/product labels, facility/route labels and observation temperature. See [dashboard behaviour and verification](dashboard_filters.md).

## Dataset selection

GET /api/datasets lists the allowlisted original and expanded_10x datasets, availability, replication factor, read-only flag and counts. POST /api/dataset accepts a dataset value and requires authentication plus CSRF. Authentication always reads original accounts. Selected data connections are session scoped. Expanded mutation requests are rejected while calculation and lineage previews remain available. X-FrostGuard-Dataset guards against stale tabs using a different session selection. See [dataset_expansion.md](dataset_expansion.md).
