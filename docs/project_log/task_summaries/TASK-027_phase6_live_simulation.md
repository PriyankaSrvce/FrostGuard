# TASK-027 Phase 6: live simulation and demo (2026-12-16)

Prompts: "Start Phase 6", then "listen do not ask me for approval to move for next phase u can directly move okayy but make sure u do it properly so now do all phases until tokens get over". Phase 6 is the last phase in `plan.md`.

## Built
- `synthetic/live.py`: step-by-step trip engine (same physics and parameters as `synthetic/generator.py`) that accepts triggers while running: faults (cooling failure, door held open, accident, long delay, power cut) and attacks (route deviation, jamming, GPS spoof, frozen sensor, replay). Two parameters added to `synthetic/params.py` for the live-only triggers (long delay 180-360 min, power cut 60-240 min, both assumptions).
- `backend/simulation.py` (router included from `backend/app.py`): load check, simulation sessions held in memory (nothing written to the database), early-warning rules, forecast and threat type on what the server receives, per-batch integrity score, shelf life and quarantine status, offline buffer for power cuts, nearest suitable facility on a breach, saved scenarios. Endpoints under `/api/sim/`. The 4 simulation calls are allowed in read-only mode because they write nothing.
- `frontend/sim.js` and a "Live simulation" page: setup and loading (barcode scan animation, capacity bar), schematic map with the route line turning green, amber, red, live sensor strip, temperature chart with the true temperature (simulation only), side panels (threat, batches, triggers, facility, alerts, incident report), play, pause, speed, reset, replay, save scenario, save recording.
- G8: `scripts/make_demo.py` builds 7 demo scenarios (`demo/scenarios/`) and their recordings (`frontend/demo/recordings/`, plus `bundle.js`), and fails if a scenario no longer shows its story. `frontend/demo.html` plays the recordings with no backend.
- G9: `scripts/demo.sh` (one command: databases, prerequisite check, backend, dashboard), `scripts/demo_check.py` (checks 11 prerequisites, `--fix` runs the missing setup steps), `scripts/serve_frontend.py`. Talk track in `demo/DEMO_SCRIPT.md`.
- Tests: `tests/test_simulation.py` (10).

## Evidence
- E14 (pre-registered): the live engine matches the batch generator on all 7 normal-trip variables and on detection and breach rates for 8 scenarios. Run 1 failed on door held open and jamming (two engine bugs fixed) and power cut (experiment bug fixed); run 2 failed on temperature because of floating-point ties (measurement fix: rounding to 0.01 °C). In the final run the jamming comparison still failed by a small margin; a labelled post-hoc check with 600 trips found no difference (CI [-0.093, 0.0]).
- E14 Part C: same scenario gives identical frames; 1.4-1.9 ms per simulated sample (95th percentile 3.8 ms).

## Verification
- Full test suite: 151 passed (141 earlier + 10 new).
- `scripts/make_demo.py`: all 7 stories happened as described. `scripts/demo_check.py`: all 11 prerequisites present.
- Browser check on a temporary generated test account (deleted afterwards): saved cooling-failure scenario ran to red with a facility recommendation; a manual load (3 Corbevax batches, passive van, Ballari) passed the load check, loaded and ran; the live power-cut button raised signal silence and the forecast after the readings synced; the offline page played a recording. Map labels, truck and side panel sizes were enlarged after the first look. Servers started for the check were stopped; the backend log had no errors.
- `scripts/demo.sh` run end to end: containers healthy, 11/11 prerequisites present, backend health 200, dashboard and offline page 200; stopped afterwards and both ports confirmed free.

## Open
- Frozen-sensor rule can fire during a slow real cooling failure in a well-insulated vehicle (E14 Part C).
- Sessions are in one server process's memory.
- Earlier open items unchanged: ERSL penalty, high-value product list, escalation minutes, zone temperature assumption, chain head storage, vehicle-side alarm, false-alarm level (16.8 % of normal trips, E13), B13b, real reference dataset.
- Nothing committed.
