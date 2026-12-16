# Decision log

| Date | Decision | Reason | Status |
|---|---|---|---|
| 2026-12-13 | Final demo is a live simulation: vehicle, environment, batch loading, tracking, route turning from green to red | Team requirement | Required |
| 2026-12-13 | Include early detection and reporting of attacks on high-value vaccines | Team requirement | Required |
| 2026-12-13 | Synthetic data is allowed, with stated source, method and statistics | Team requirement | Required |
| 2026-12-13 | No unjustified fixed thresholds; decide through documented experiments | Team requirement | Required |
| 2026-12-13 | Document all work so no information is lost | Team requirement | Required |
| 2026-12-13 | LSTM is a candidate for F1 and F2, adopted only if it beats the simpler models in E3/E4 | Team asked about LSTM; it suits time series but needs enough sequence data | Proposed |
| 2026-12-14 | New accounts are `viewer` | Self-registration must not grant quarantine release | Done |
| 2026-12-14 | Block sign-in after 10 failures in 15 minutes per address and account (configurable) | Security policy within the NIST SP 800-63B cap of 100; not experimentally tuned | Done |
| 2026-12-15 | Work is split into phases 0–6 (see plan.md) and finished one phase at a time | Team request; each phase depends on the one before | Agreed |
| 2026-12-15 | Live simulation screen moved to the last phase (6); trips and attacks come from the data generator meanwhile | Team request ("simulation we can later") | Agreed |
| 2026-12-15 | Generator samples every 10 minutes | CDC asks for at most 30 minutes; 10 minutes equals the app default | Done |
| 2026-12-15 | Autocorrelation, warming and stop behaviour come from physical models, not from V3 | E1: V3 normal readings are independent and uniform, with no temporal structure | Done |
| 2026-12-15 | Route colour and attack warning use direct breach and threat flags, not the integrity score | E7 part B: no generated trip leaves the intact tier, even with a real breach | Proposed; confirm with the team |
| 2026-12-15 | Observed trip data and ground truth stored in separate tables | Stops detection code from reading labels | Done |
| 2026-12-15 | Early-warning limits come from E6 (false-alarm targets 1 % standard, 5 % strict per rule); high-value products use the strict profile | Missed attack costs more than a false alarm on high-value batches | Done |
| 2026-12-15 | Shock above product limit is a separate mechanical event, not a threat rule | 27-34 % of normal simulated trips exceed it; it would hide every other result | Done (deviation from the E6 pre-registration, recorded) |
| 2026-12-15 | Combined threat score is a noisy-OR of rule precision, not a hand-weighted sum | No weights to justify; every input is measured | Done |
| 2026-12-15 | Cyber-signal limits are written as policy, not derived | No attack telemetry exists to calibrate against | Done |
| 2026-12-15 | Pure cooling failures cannot be warned about by rules; forecast needed (B17) | E6: warned before breach in 3-4 % of trips | Carried to Phase 3 |
| 2026-12-15 | Demo high-value products are products 9, 10, 11 and 13 | The dataset has no prices; editable table | Placeholder; confirm with the team |
| 2026-12-15 | AI/ML scope: forecast, anomaly detection and threat classification all tested; libraries scikit-learn and PyTorch installed on the team lead's approval | Team request for LSTM and AI/ML | Done |
| 2026-12-15 | Gradient boosting adopted for the 120-minute breach forecast; LSTM and linear trend not adopted | E3: +20 points recall and +100 minutes lead over linear trend; LSTM lower than gradient boosting | Done (LSTM: one untuned configuration) |
| 2026-12-15 | Rules remain the primary attack detector; Isolation Forest only a secondary score; autoencoder not shipped | E4: rules win on 6 of 8 scenarios | Done |
| 2026-12-15 | Random Forest names the likely threat type in incident reports, advisory only | E5: macro F1 0.88 against 0.61 | Done |
| 2026-12-15 | Models never override rule-based safety checks | Simulated-data results; safety requirement | Done |
| 2026-12-15 | Incident escalation after 30 and 60 minutes without acknowledgement (`ESCALATION_MINUTES`, two steps) | Operating-policy placeholder, not an experiment result: the owning organisation must set it | Open (team to confirm) |
| 2026-12-15 | Email alerts are written to an outbox and sent only when `SMTP_HOST` is set | No mail server in the project; nothing is sent by accident | Done (real delivery untested) |
| 2026-12-15 | PDF export is the browser's print dialog | Avoids adding a PDF library; no download of new software | Done |
| 2026-12-15 | Expiring-soon list uses 2024-06-30 as the reference date | Dataset is historical; same date the API already reports | Done |
| 2026-12-15 | Index `ix_trp_time` and the MongoDB 2dsphere index adopted; three small-table indexes rejected | Experiment E9 and its pre-written rule | Done |
| 2026-12-15 | Admins cannot remove their own admin role; reset passwords are shown once | Avoid lock-out; avoid storing temporary secrets | Done |

## Open questions
0. ERSL penalty: E8 shows it is 15-190 times larger than an Arrhenius estimate. Keep it as a labelled conservative rule, or rescale? Also: should the 24-hour stress saturation change (E7 part B)? Both need a team decision.
1. (Resolved 2026-12-15: all of F1-F3 were tested; see the decision table.)
2. Who has the exact GoMask and Kaggle dataset links and the original generation method?
3. Are there rubric or guide requirements, and what is the demo date?
4. Which backlog items form the first version?

## Phase 5 decisions (2026-12-15)
| Decision | Why | Evidence |
|---|---|---|
| Facility suitability uses hard rules only: backup power, temperature type, free space for the whole batch | These are physical requirements, not tunable thresholds | E10 |
| Temperature type of a zone is read from its label prefix (`DF`, `WIF` = freezer, otherwise cold) | `Storage_Zone` has no temperature column; the prefix is an assumption to confirm with the team | E10 |
| Free space = recorded capacity minus doses currently stored; 16 zones are already over capacity in the data | Uses the snapshot as it is; over-full zones are excluded | E10 |
| Facility distance is straight line | Road routing not available offline; the order is what matters, labelled in the API | E10 |
| Barcode text `FG1|batch|8-character check`, HMAC with `BARCODE_KEY` if set, plain SHA-256 otherwise | Plain checksum catches misreads only; set the key to stop forged labels | tests |
| QR/barcode image is not drawn; scanners that type text, or manual entry, supply the code | No image library installed and none approved | |
| Scan results are stored in `Scan_Event` and the audit log; a missing plus an unexpected batch is flagged as a possible swap | Plain reporting, no threshold | tests |
| SHA-256 chain per trip over route points and one over `audit_log`; head hash to be stored outside the database | Tail removal is invisible otherwise | E11 |
| Audit chain is extended on request (admin seal), not on every audit write | Keeps normal writes unchanged; unsealed rows are reported | E11 |
| Offline buffer: sequence numbers and idempotency key `veh-<vehicle>-<seq>`; the server insists on increasing order inside a sync | 0 lost / 0 duplicate / 0 misordered in all cases | E12 |
| With/without comparison reported as a curve over response time, false alarms next to it | Response time depends on the carrier | E13 |

### Open after Phase 5
- Confirm the zone temperature assumption and whether over-full zones should count as unavailable.
- Decide where the chain head hash is kept (printed report, separate account).
- A vehicle-side local alarm for events during an outage is not built.
- 16.8 % of normal trips raise an incident alert in E13; decide whether this is acceptable for the demo or whether to use the stricter forecast cut-off for non-high-value products.

## Phase 6 decisions (2026-12-16)
| Decision | Why | Evidence |
|---|---|---|
| The live screen uses its own engine, `synthetic/live.py`, a step-by-step rewrite of the batch generator that accepts triggers while running | The batch generator produces whole trips at once and cannot react to a button press | E14: same behaviour on 7 variables and 8 scenarios |
| Simulations write nothing to the database; sessions live in server memory (at most 20, each bound to the user who made it) and are lost on restart | A demo must not leave fake incidents, alerts or quarantine orders in the real tables; the read-only guard lets the 4 simulation calls through | test `test_simulation_writes_nothing` |
| The server only sees what the vehicle sends: rules, forecast and threat type run on received readings; the true inside temperature is drawn as grey dashes, marked "simulation only" | Shows the audience what a frozen or replayed sensor hides, without the system cheating | |
| Route line: green until any alert, amber on any alert (including a forecast), red only on an observed temperature breach; it never goes back | The line answers "has this load been exposed?", which does not undo itself; the integrity score reacts too slowly to colour the line (plan note) | |
| Compartment set range = the intersection of the loaded products' ranges; loads whose ranges do not overlap are refused | One compartment has one temperature | test `test_check_load_rules` |
| Dry ice with a 2-8 °C product, or a passive vehicle with a freezer product, gives a warning, not a refusal | The source data contains such pairings; refusing them is a team policy not yet decided | |
| Partial loads are allowed (doses chosen per batch, up to stock and vehicle capacity) | 460 of 1,000 source shipments exceed the vehicle's capacity, so whole batches often do not fit | |
| High-value product on board switches the whole session to the strict profile | Same rule as live ingestion (B8) | |
| Shelf life on screen uses the existing rule (3 days per reading outside any product limit) | Reuses the live-ingestion rule; the penalty itself is still open (E8) | |
| A batch counts as "affected" if it had a temperature excursion or its integrity tier is assess/compromised, not for humidity alone | The source data's normal humidity (35-52 %) is above some products' 50 % limit, so every trip would be "affected" | smoke test 2026-12-16 |
| Power cut: cooling and the data link stop, the logger keeps recording; readings are buffered (G4) and checked when power returns, marked late | Matches the offline buffer from Phase 5 | E12, E14 (0.92 detection) |
| The map is a schematic drawn from facility coordinates, with no map tiles | Works offline and needs no map service or API key; road distance shown as about 1.3 x straight line, the generator's assumption | |
| Saved scenarios (`frostguard-sim-scenario/1`) hold setup, seed and triggers; the same file always gives the same run | Replays for the demo and for tests | E14 Part C, test `test_saved_scenarios_replay_to_their_recordings` |
| Demo scenarios are illustrations: `scripts/make_demo.py` tries seeds upward and keeps the first run that tells the story with no unrelated alert before the first trigger | A demo must show one behaviour clearly; how often things happen is the job of E3-E14, not the demo | `frontend/demo/recordings/index.json` lists the seed used |
| Offline backup: recordings are bundled into one script file and played by `frontend/demo.html` without a backend | Browsers block reading local JSON from a page opened from disk; a script file loads | browser check 2026-12-16 |
| Top speed 30 samples per second | Worst-case 3.8 ms per sample (E14 Part C), so 30 samples take about 115 ms | E14 Part C |

### Open after Phase 6
- Frozen-sensor rule can fire during a slow real cooling failure in a well-insulated vehicle (E14 Part C, case 1); worth explaining if it appears in the demo.
- Sessions are not shared between server processes; run the backend as one process for the demo.
- Items still open from earlier phases are unchanged (ERSL penalty, high-value product list, escalation minutes, zone temperature, chain head storage, vehicle-side alarm, false-alarm level, B13b, real reference dataset).

## B13b decisions: unknown device (2026-12-16)
| Decision | Why | Evidence |
|---|---|---|
| Registry `Device_Registry` extends the source `Equipment` table with an owner (facility or vehicle), a status and the basis of the owner | The source data lists devices but not where they belong or whether they are in use | installer: 245 devices, 0 without an owner |
| Owners of the 195 source devices come from the data (each appears at exactly one facility); one logger per vehicle is created | Data where it exists; the vehicle logger is a stated assumption | installer, E15 pre-registration |
| Generator 1.2.0 writes the device id; nothing else changes | The plan item asked for device ids in the generated data; no random draw, so earlier results stay valid | regeneration identical except the new column |
| The check is exact (unregistered, inactive, other vehicle, other facility); no threshold | Membership needs no tuning; its errors are registry errors | E15 Part A: 0 alerts on 1,000 trips |
| Untrusted readings are kept as evidence (`Untrusted_Reading`, audit log) and never used for scores, shelf life, rules or the forecast (policy P2) | Readings that cannot be attributed to the right device must not drive safety decisions; P2 also exposes the gap as signal silence | E15: H4 met |
| Direct ingestion refuses them with 403; offline sync skips them and reports them; CSV upload reports them per line | Same rule on every path; a sync keeps going so genuine readings are not held up | tests |
| A vehicle logger may report for a batch only if that vehicle carried the batch; a facility device only for batches at its facility | The claim the reading makes must match the registry | tests |
| `unknown_device` counts as certain in the combined threat score (policy), so the level becomes alert | An exact check has no measured precision; leaving it out of the score would hide it | E15 decision |
| Substitute-device attacks exist only in the live engine | Adding a scenario to the batch generator would change every stored trip and invalidate E2-E13 | E15 |
| Existing hash-chain seals do not cover `device_id` | Re-sealing would change the chain heads already recorded; new seals could include it (open) | E11 |

### Open after B13b
- A device that copies a registered device's own id is not detected (E15 variant S): needs per-device keys and signed readings.
- 38 of 500 batches are at facilities with no registered device; readings for them are accepted only from a vehicle logger of a vehicle that carried them.
- Device replacement needs an admin to update the registry first, or genuine readings are refused (kept as evidence, so nothing is lost).
- Hash chains: decide whether to re-seal trips so `device_id` is covered.
