# TASK-028 B13b: unknown-device detection (2026-12-16)

Prompt: "Yes, build B13b" (the last unbuilt plan item, offered at the end of TASK-027).

## Built
- `database/mysql/008_devices.sql` and `scripts/install_devices.py` (idempotent, needs MYSQL_ROOT_PASSWORD): `Device_Registry` (owner facility or vehicle, status, basis; CHECK constraint keeps the owner columns consistent), `Untrusted_Reading` (evidence), view `v_device_registry`; 195 source devices registered to the facility each appears at, 50 vehicle loggers created; `device_id` column added to `Trip_Route_Point` and MongoDB trip points.
- Generator 1.2.0 (`synthetic/devices.py`, `synthetic/generator.py`): device id on every reading; regenerated dataset checked identical to 1.1.0 apart from the new column; old manifest kept. Loaders updated for fresh setups.
- `backend/devices.py`: registry check (unregistered, inactive, other vehicle, other facility), database form for ingestion, evidence recording, API (`GET /api/devices`, `POST /api/devices`, `POST /api/devices/{id}/status`, `GET /api/devices/untrusted`).
- Rule `unknown_device` in `backend/early_warning.py` (raised once; untrusted readings treated as missing, policy P2; counts as certain in the combined score by policy). Wired into direct ingestion (403), offline sync (skipped and reported), CSV upload (per-line error), the batch early-warning runner and the simulation.
- Live engine: three attack triggers (unknown device, another vehicle's id, copy of the vehicle's own id), with their own random stream so existing runs are unchanged. Screen shows the device per reading and draws untrusted readings as purple dots. Demo scenario 8 added.
- Experiment E15 (pre-registered): `experiments/e15_unknown_device.py`.
- Tests: `tests/test_devices.py` (6); three existing tests changed to use registered devices instead of made-up ids.

## Evidence
E15: 0 unknown-device alerts on the 1,000 stored trips and no other alert changed; unregistered and other-vehicle ids caught in 150/150 trips at the first reading, median 3.2-3.8 h before the true breach; other rules warned before the breach in 0-2 %; a copy of the vehicle's own id is never caught (known limit). H3 failed as worded (other rules fired after onset in 24-35 %, mostly the breach shown late and unrelated road shocks); reported, not re-scored.

## Verification
- Full suite: 157 passed (151 earlier + 6 new). Tests remove their own registry and evidence rows (checked: 0 left).
- All 7 earlier demo scenarios replay with identical frames and alerts after the change; `scripts/make_demo.py` passes all 8 stories.
- Installer run twice (second run changes nothing); device ids in the database match the generated files for all 1,000 trips.
- Browser: scenario 8 on the offline page (device field, purple untrusted readings, alert text). The live page was not re-checked in the browser for this change; its API is covered by tests. Servers started for the check were stopped.

## Open
Signed readings for perfect copies; 38 batches at facilities with no registered device; registry upkeep when devices are replaced; whether to re-seal hash chains to cover device ids; earlier open items unchanged; nothing committed.
