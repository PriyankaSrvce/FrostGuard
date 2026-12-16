# FrostGuard — Plan of additions

Last updated 2026-12-16. Phases 0-6 and B13b built and tested. Still open: validation against a real public dataset, and the team decisions listed in the decision log. Phase 6: live simulation, 8 demo scenarios, offline backup and one-command start; E14 shows the live engine matches the batch generator; E15 tests unknown-device detection. **Unticked items are planned, not built.** Tick a box only when the item is built and tested.

## Goal for the final demo
A live simulation: a vehicle and its environment, batches being loaded and tracked, and a route line that turns
from green to red when something goes wrong. For high-value vaccines, detect signs of an attack early and report it.

## Phases
Work goes one phase at a time. A phase is finished when its items are built, tested and documented (task summary, `docs/project_log/log.txt`, experiment log where relevant). The live simulation screen is deliberately last (decided 2026-12-15); until then, attacks and trips are produced by the data generator as scripted scenarios, so detection and models can be built and tested without the screen.

| Phase | Name | Items | Why this order |
|---|---|---|---|
| 0 | Fixes | E29–E31 | Done. Clean base before new work |
| 1 | Data and evidence | Section 7 generator (including trips, route points and scripted attack scenarios), D24, E1, E2, E7, E8 | Everything later runs on, or is justified by, this data |
| 2 | Early warning (rules) | B8–B16, G5, E6, D25 | Attack signals tested on the scripted scenarios; limits set by E6, not guessed |
| 3 | AI/ML | F1–F3, B17, E3, E4, E5 | Needs the scripted attacks as ground truth; each model must beat its rule baseline |
| 4 | Dashboard and database | C18–C23, D26–D28, G6 | Product features around the core |
| 5 | Extras | G1–G4, G7 | Polish that does not need the screen |
| 6 | Live simulation and demo | A1–A7, G8, G9, final tests, demo script | The demo itself, built on everything above |

### Phase 1 — Data and evidence
Generator with stated sources and seed, trips with route points and scripted attacks, trip tables (D24), validation against the reference data (E2), profile of current data (E1), sensitivity of score weights (E7) and shelf-life penalties (E8).
Done when: dataset and validation report exist, results are in the experiment log, decisions are in the decision log.

### Phase 2 — Early warning (rules)
High-value flag, route deviation, unplanned stop, tampering, signal silence, fake data, cyber signals, combined threat score, automatic incident report, a reason on every alert, dispatch-blocking trigger. Limits come from E6.
Done when: each scripted attack is flagged before the loss, with the warning time measured.

### Phase 3 — AI/ML
Time-to-limit forecast, tamper and fake-data detection, threat classification, each compared with its simple baseline in E3–E5. A model ships only if it wins; safety checks stay rule-based.
Done when: results are in the experiment log with the decision to adopt or reject each model.

### Phase 4 — Dashboard and database
Live scores, alerts and email, user management, extra charts, risk-spread graph, export and upload, stored procedures, MongoDB location queries, index comparison, alert acknowledgement.

### Phase 5 — Extras
Nearest-facility recommendation, barcode check, hash-chained records, offline buffer, with/without early-warning comparison.

Demo: run `sh scripts/demo.sh`, then follow [demo/DEMO_SCRIPT.md](demo/DEMO_SCRIPT.md).

### Phase 6 — Live simulation and demo
Map, vehicle, loading, live readings, green/amber/red route, side panel, fault triggers, play/pause/speed/reset/replay on a simulated 2024 clock; replayable scenarios, one-command demo, final test run, demo script.
Done when: a full run from loading to a red breach works in the browser and is covered by tests.

## 1. Live simulation
- [x] A1 Map of manufacturer, cold store, hub and hospital using facility coordinates (schematic, no map tiles, works offline)
- [x] A2 Batches loaded into a chosen refrigerated vehicle (driver, capacity, insulation)
- [x] A3 Vehicle moving along its route with live temperature, humidity, light and shock
- [x] A4 Route line green when safe, amber on warning, red on breach
- [x] A5 Side panel: integrity score, shelf life, affected batches, quarantine status
- [x] A6 Triggers: cooling failure, door open, accident shock, long delay, power cut (plus five attacks: route deviation, jamming, GPS spoof, frozen sensor, replay; E14)
- [x] A7 Play, pause, speed, reset, replay

## 2. Early warning for attacks on high-value vaccines
- [x] B8 Mark high-value batches and monitor them more strictly (`High_Value_Product` table, strict profile; the product list is a placeholder)
- [x] B9 Route deviation
- [x] B10 Unplanned stop
- [x] B11 Tampering: light or shock in a sealed container (persistent light, shock above product limit). No door sensor exists, so a door held open is seen only through light; detected in 61-65 % of simulated tampering and never before the temperature breach (E6, E6b)
- [x] B12 GPS or sensor silence (possible jamming or removal)
- [x] B13 Fake data: frozen values, impossible location jumps, replayed readings
- [x] B13b Unknown device: device registry (`Device_Registry`, 245 devices), device ids in generated data (generator 1.2.0), check on ingestion, sync, CSV upload, trips and the simulation (E15: unregistered or other-vehicle ids caught at the first reading, about 3-4 h before the breach; a copy of the vehicle's own id is not detectable without signed readings)
- [x] B14 Cyber signals: repeated failed logins, odd-hour releases, role changes (`backend/cyber_signals.py`; failed logins are now written to the audit trail; role changes find nothing until user management exists, C20; limits are policy)
- [x] B15 Combined threat score (noisy-OR of measured rule precision)
- [x] B16 Automatic incident report (`scripts/run_early_warning.py` writes `Incident_Report` and `Threat_Event`)
- [x] B17 Forecast of when temperature will cross the limit (gives the probability of leaving the range within 120 minutes, not a time; warns about 130 minutes ahead on cooling failures)

## 3. AI/ML (the project has none today)
- [x] F1 Time-to-limit prediction: gradient boosting adopted (E3); LSTM tested, not better; linear trend no better than a distance-to-limit alert
- [x] F2 Tamper and fake-data detection: tested (E4); rules stay primary, Isolation Forest shipped only as a secondary data-quality score, autoencoder not shipped
- [x] F3 Threat classification: Random Forest adopted (E5), advisory only

A model is used only if it beats the simpler method in its experiment. Safety decisions keep a rule-based check. Outcome: gradient boosting (forecast) and Random Forest (threat type) adopted; Isolation Forest secondary only; both LSTM models tested and not adopted.

## 4. Dashboard and operations
- [x] C18 Live scores on overview and batch pages (early-warning cards on the overview; threats, scores and sensor summary in the batch window)
- [x] C19 In-app and email alerts (alerts view; email goes to an outbox and is sent only if SMTP_HOST is set; not tested against a real mail server)
- [x] C20 User management and password reset (admin sets roles and temporary passwords; everyone can change their own password)
- [x] C21 Humidity, light and shock charts
- [x] C22 Risk-spread graph between batches (recorded splits plus same-vehicle exposure)
- [x] C23 Expiring-soon list, CSV export, print-to-PDF of incident reports, CSV upload of sensor readings (PDF is the browser's print dialog, no PDF library added)

## 5. Database
- [x] D24 Tables for trips, route points, threat events and incidents (`database/mysql/004_trips.sql`; threat and incident tables are empty until Phase 2)
- [x] D25 Triggers, such as blocking dispatch of a quarantined batch (`shipment_quarantine_guard`)
- [x] D26 Use `sp_evaluate_ersl` and `sp_lineage` (API and batch window)
- [x] D27 MongoDB location queries and sensor summaries (2dsphere index on `trip_route_points`; aggregation summary)
- [x] D28 Index comparison with `EXPLAIN` (experiment E9: two indexes adopted, three rejected)

## 6. Fixes
- [x] E29 New sign-ups are `viewer` (accounts already created as `admin` are unchanged)
- [x] E30 `werkzeug` added to requirements; failed logins limited
- [x] E31 Duplicate error handler, outdated docs and `.env.example`, imprecise imported values, hard-coded Conda path

## 7. Synthetic data
- [x] Generator with a stated source and reason for every parameter (`synthetic/`; 1 sourced, 8 fitted, 32 assumptions as of 2026-12-16 (two used only by the live engine), all listed in [06_generator_parameters.md](docs/enhancement/06_generator_parameters.md))
- [x] Fixed random seed and recorded version (`manifest.json`)
- [x] Validation against the existing V3 data (E2)
- [ ] Validation against a real public cold-chain dataset (none obtained yet; V3 is itself synthetic)

Method: [02_synthetic_data_method.md](docs/enhancement/02_synthetic_data_method.md)

## 8. Experiments (no unjustified thresholds)
- [x] E1 Profile current data per product (run 1, 2026-12-15)
- [x] E2 Validate generated data (run 1, 2026-12-15)
- [x] E3 Temperature breach prediction (run 1, 2026-12-15)
- [x] E4 Sensor fault and tamper detection (run 1, 2026-12-15)
- [x] E5 Threat type classification (run 1, 2026-12-15)
- [x] E6 Route deviation and unusual stop limits (run 1, 2026-12-15; all rules, not only route and stops)
- [x] E7 Sensitivity of score weights and tiers (run 1, 2026-12-15)
- [x] E8 Sensitivity of shelf-life penalties (run 1, 2026-12-15)
- [x] E14 Live engine against the batch generator (final run 3, 2026-12-16; jamming passed only in a labelled post-hoc check)
- [x] E15 Unknown-device detection (run 1, 2026-12-16; H3 failed as worded, see the log)

Details: [experiment plan](docs/enhancement/03_experiment_plan.md) · [results log](docs/enhancement/04_experiment_log.md)

## 9. Further ideas
- [x] G1 On a breach, recommend the nearest suitable facility with backup power and capacity
- [x] G2 QR/barcode scan at loading and delivery to catch missing or swapped batches (code text and check only; no image drawn)
- [x] G3 Hash-chained sensor and audit records
- [x] G4 Offline buffering in the vehicle, synced in order
- [x] G5 A reason on every alert (early-warning alerts; older alerts unchanged)
- [x] G6 Alert acknowledgement and escalation (escalation after 30 and 60 minutes is a placeholder policy value)
- [x] G7 Comparison with and without early warning (warning time, doses saved)
- [x] G8 Replayable scenarios and a recorded offline backup (8 scenarios in `demo/scenarios/`, `frontend/demo.html`)
- [x] G9 One-command demo start and tests for new features (`scripts/demo.sh`, run end to end 2026-12-16; `tests/test_simulation.py`)

## Things to keep in mind
- Most batches are already past expiry by today's date, so the simulation needs its own clock (mid-2024).
- The integrity score builds up slowly, so the route colour must react to the breach itself.
- GPS, vehicle movement and attacks are simulated and must be labelled so.
- Results on synthetic data do not show real-world performance.

## Open questions
- Exact GoMask and Kaggle dataset links, and how the original data was generated
- Demo date and any rubric or guide requirements

Decisions are recorded in the [decision log](docs/enhancement/05_decision_log.md).
