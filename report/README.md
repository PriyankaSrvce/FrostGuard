# FrostGuard — Complete Project Report Index

This `report/` directory contains **one dedicated documentation file per project phase** (each 300+ lines) covering **why** each phase was done, **how** it was implemented, **what** was produced, **reproducible commands/code**, **viva talking points**, and explicit **`[COMPLETE]` / `[PARTIAL]` / `[MISSING]` / `[PENDING]`** tags.

## Phase Reports

| Phase | Document | Tasks Covered |
|---|---|---|
| Overview | [project_flow_and_phases.md](project_flow_and_phases.md) | End-to-end architecture flow & 8-phase summary |
| Phase 1 | [phase_1_setup_and_governance.md](phase_1_setup_and_governance.md) | `TASK-001` — Setup, Conda, Docker, `.env`, `.gitignore` hygiene |
| Phase 2 | [phase_2_eda_and_data_quality.md](phase_2_eda_and_data_quality.md) | `TASK-002`, `TASK-003` — Workbook Inventory, EDA (12 CSVs + 6 SVGs), Data Quality, Precision Audit `[PARTIAL]` |
| Phase 3 | [phase_3_modeling_and_normalization.md](phase_3_modeling_and_normalization.md) | `TASK-004`–`TASK-006` — Conceptual ERD, Keys/FDs, Minimal Cover, `DEC-04` Lossless Normalization |
| Phase 4 | [phase_4_physical_databases_and_migration.md](phase_4_physical_databases_and_migration.md) | `TASK-007`–`TASK-009` — MySQL 8.4 (21 tables, triggers, views), Migration, MongoDB 8.0 |
| Phase 5 | [phase_5_risk_and_analytics_engine.md](phase_5_risk_and_analytics_engine.md) | `TASK-010` — CPIS, MKT, ERSL, Sensor Integrity, BRPE Propagation, `EXPOSURE-24H-PROTOTYPE-1` |
| Phase 6 | [phase_6_fastapi_backend_and_swagger.md](phase_6_fastapi_backend_and_swagger.md) | `TASK-011` + Upgrade — FastAPI + Uvicorn rewrite, Swagger `/docs`, CORS, Render/Cloud DB support |
| Phase 7 | [phase_7_frontend_dashboard_and_redesign.md](phase_7_frontend_dashboard_and_redesign.md) | `TASK-012`, `TASK-016` + Redesign — Top navbar, Home/About/Login, Cyan+Aqua theme, Vercel config |
| Phase 8 | [phase_8_expansion_testing_and_hygiene.md](phase_8_expansion_testing_and_hygiene.md) | `TASK-013`, `TASK-014`, `TASK-017` — 10× Demo Dataset, 87 Pytest Checks, Docs, Gap Register |

## Completeness & Gap Tag Legend

- **`[COMPLETE]`** — Implemented, documented, and verified in this repository.
- **`[PARTIAL]`** — Core implementation or documentation exists, but some artifacts, repairs, or task sub-deliverables are incomplete.
- **`[MISSING / PENDING]`** — Planned in reference reports or noted in audits, not yet implemented.
