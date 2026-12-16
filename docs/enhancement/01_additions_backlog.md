# Additions backlog

Status values: `proposed`, `approved`, `in progress`, `done`, `dropped`. All items are `proposed` except E29-E31, which are `done` (2026-12-14).
**Status update 2026-12-16:** everything built in Phases 0-6 is `done`; the checklist in [plan.md](../../plan.md) is the current status of each item (open: validation against a real public dataset; B13b built 2026-12-16).
Suggested first version: A1–A6, B9–B12, B16 (not yet approved).

## A. Live simulation (final demo)
| ID | Addition |
|---|---|
| A1 | Map of manufacturer, cold store, hub and hospital using existing facility coordinates |
| A2 | Batches loaded into a chosen refrigerated vehicle (driver, capacity, insulation) |
| A3 | Vehicle moving along its route with live temperature, humidity, light and shock |
| A4 | Route line green when safe, amber on warning, red on breach |
| A5 | Side panel: integrity score, shelf life, affected batches, quarantine status |
| A6 | Triggers: cooling failure, door open, accident shock, long delay, power cut |
| A7 | Play, pause, speed, reset, replay |

## B. Early warning for attacks on high-value vaccines
| ID | Addition |
|---|---|
| B8 | Mark high-value batches and monitor them more strictly |
| B9 | Route deviation |
| B10 | Unplanned stop |
| B11 | Tampering (light or shock in a sealed container, door opened away from a stop) |
| B12 | GPS or sensor silence (possible jamming or removal) |
| B13 | Fake data: frozen values, impossible location jumps, unknown device, replayed readings |
| B14 | Cyber signals: repeated failed logins, unusual role changes, odd-hour releases |
| B15 | Combined threat score |
| B16 | Automatic incident report (template) |
| B17 | Forecast of when temperature will cross the limit |

## C. Dashboard and operations
C18 live scores on overview and batch pages · C19 in-app and email alerts · C20 user management and
password reset · C21 humidity, light and shock charts · C22 risk-spread graph · C23 expiring-soon list,
CSV/PDF export, CSV upload

## D. DBMS
D24 tables for trips, route points, threat events, incidents · D25 triggers such as blocking dispatch of a
quarantined batch · D26 use `sp_evaluate_ersl` and `sp_lineage` · D27 MongoDB location queries and sensor
summaries · D28 index comparison with `EXPLAIN`

## E. Fixes
E29 new sign-ups currently become `admin` (uncommitted change in `backend/app.py`) · E30 add `werkzeug` to
requirements; limit failed logins · E31 duplicate error handler, outdated README and `.env.example`,
imprecise imported phone numbers and timestamps, hard-coded Conda path

## F. AI/ML (the project currently has none)
| ID | Addition | Model | Baseline |
|---|---|---|---|
| F1 | Time-to-limit prediction | LSTM and gradient boosting, compared | Linear trend |
| F2 | Tamper / fake-data detection | LSTM autoencoder and Isolation Forest, compared | Statistical rules |
| F3 | Threat classification | Random Forest | Rule-based classification |

## G. Further ideas (suggested 2026-12-13)
| ID | Addition | Why |
|---|---|---|
| G1 | On a breach, recommend the nearest suitable facility with backup power and capacity | Turns detection into an action; uses existing `Storage_Zone` and coordinate data |
| G2 | QR/barcode scan at loading and delivery, flagging missing or swapped batches | Theft detection |
| G3 | Hash-chained sensor and audit records | Shows if a stored record was edited |
| G4 | Vehicle buffers readings offline and syncs in order | Network dead zones; live ingestion rejects out-of-order readings |
| G5 | Each alert states why it fired | Explainable rules and models |
| G6 | Alert acknowledgement and escalation if nobody responds | Response tracking |
| G7 | Compare runs with and without early warning: warning time, doses saved | Shows impact; dose values must be cited or labelled assumptions |
| G8 | Replayable scenarios with fixed seeds, and a recorded offline fallback | Demo still works if the network or a service fails |
| G9 | One-command demo start and tests for new features | Reliability on demo day |

Suggested priority: G8, G1, G3.

## Demo constraints found
- 412 of 500 batches have expiry dates before 2026-12-13, so the simulation needs its own clock (mid-2024).
- The integrity score accumulates slowly over short intervals, so route colour must respond to the breach
  itself, not only to the score.
- There is no real GPS or hardware: vehicle movement and attacks are simulated and must be labelled so.
