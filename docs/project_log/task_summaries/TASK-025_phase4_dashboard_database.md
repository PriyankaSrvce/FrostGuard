# TASK-025 Phase 4: dashboard and database (2026-12-15)

Prompt: "Start Phase 4".

## Built
- `backend/operations.py` (router included from `backend/app.py`): alerts with acknowledgement and escalation, email outbox, live scores, per-batch threats, user management and password reset/change, expiring list, CSV export (formula-safe), CSV upload (check then import), stored-procedure endpoints, risk-spread graph, MongoDB sensor summary and location query.
- `database/mysql/006_operations.sql` + `scripts/install_operations.py` (acknowledgement/escalation columns on `Incident_Report`, `Alert_Notification`, index `ix_trp_time`); `scripts/load_trip_points_mongo.py` (185,135 points, 2dsphere index).
- Frontend: `frontend/ops.js` (Alerts, Expiring batches, Users and access views; live-score cards on the overview; humidity/light/shock charts, MongoDB summary, stored-procedure shelf life and risk graph in the batch window); navigation entries; print stylesheet.
- Experiment E9 (index comparison, pre-registered, with an incident recorded): `experiments/e9_index_comparison.py`, `results/E9_indexes.json`.
- Tests: `tests/test_operations.py` (13). Full suite 130 passed. Browser check on a temporary admin account (removed afterwards): overview cards, alerts list, batch window extras, graph, expiring and users views rendered.

## Open
- Escalation minutes (30/60) is a placeholder policy value; email delivery untested against a real mail server; re-running `run_early_warning.py` replaces incidents (acknowledgements are lost).
- Alerts, trips and users always come from the original workspace.
- Visual polish of the new pages (layout on small screens) not reviewed; nothing committed.
