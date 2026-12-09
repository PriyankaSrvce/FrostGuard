# TASK-011 — Backend API (FastAPI + Swagger)

Date 2026-12-01 (upgraded to FastAPI on 2026-12-03).

Originally implemented in Flask and later rewritten to **FastAPI + Uvicorn** (`backend/app.py`) with native Swagger UI (`/docs`), ReDoc (`/redoc`), OpenAPI 3.0 (`/openapi.json`), `SessionMiddleware`, `CORSMiddleware` (`CORS_ORIGINS`), Cloud MySQL/MongoDB env support, role enforcement, CSRF protection, parameterized SQL, validated JSON, versioned quarantine transitions, and outbox ingestion.

See `docs/implementation/api.md` for the endpoint contract, `docs/implementation/change_inventory.md` for the file-by-file inventory, `docs/implementation/verification.md` for evidence and limits, and `docs/implementation/setup.md` for execution.
