# TASK-023 Phase 2: early warning with rules (2026-12-15)

Prompt: "Start Phase 2"

## Built
- Generator 1.1.0: benign signal dropouts and 0.1 C logger resolution (so silence and frozen-sensor rules have realistic false alarms); E2, E7, E8 repeated with no change in conclusions.
- `backend/early_warning.py`: streaming `TripMonitor` with eight rules, temperature breach alert, noisy-OR threat score, incident text, reason and action on every alert. Reads observed data only.
- `experiments/e6_limits.py`, `e6b_door_light_persistence.py`; limits file `backend/early_warning_limits.json` (derived, not chosen).
- `backend/cyber_signals.py` (failed-login bursts, off-hours releases, role changes); failed logins now written to `audit_log`.
- `database/mysql/005_early_warning.sql`, `scripts/install_early_warning.py` (High_Value_Product, dispatch guard trigger), `scripts/run_early_warning.py` (1,170 threat events, 519 incident reports on the canonical dataset).
- Tests: `tests/test_early_warning.py` (13). Full suite 112 passed.

## Findings (details in the experiment log, E6)
1. Replay, frozen values, location spoofing, route deviation and silence are caught in 83-100 % of simulated attacks, within 0-56 minutes; for replay and frozen values this is 3-4 hours before the real breach.
2. Pure cooling failure (23-30 % detected, 3-4 % before the breach) and a door held open (the breach follows within one sample) cannot be warned about by these rules. Phase 3 forecasting is needed.
3. Shock above the product limit is common in simulated normal trips (27-34 %); kept as a separate mechanical event.
4. Mistake found and fixed during the work: an in-place shuffle bug invalidated the first E6 run; discarded and recorded.

## Open
- Demo high-value product list is a placeholder; confirm with the team.
- B13b unknown-device detection not built. Role-change detection has no event source until user management exists.
- One `login_failed` audit row ("audit_probe_user") was created while verifying the audit trail; audit rows cannot be deleted by design.
- Docker and containers running. Nothing committed.
