# TASK-022 Phase 1: data and evidence (2026-12-15)

Prompt: "Start Phase 1"

## Built
- `synthetic/` generator (physical temperature model, door, stop and shock events, GPS, nine scripted scenarios with ground-truth labels), seeded and versioned, one trip per V3 shipment: 1,000 trips, 190,346 readings.
- `docs/enhancement/06_generator_parameters.md` generated from `synthetic/params.py`: 36 parameters (1 sourced, 8 fitted, 27 assumptions), each with its basis.
- `database/mysql/004_trips.sql` and `scripts/load_synthetic_trips.py`: Trip, Trip_Route_Point (observed), Trip_Ground_Truth (hidden labels), Threat_Event, Incident_Report. Loader is idempotent. Original tables untouched.
- `experiments/` E1, E2, E7, E8 scripts; results in `docs/enhancement/results/*.json`; records in `docs/enhancement/04_experiment_log.md`.
- Tests: `tests/test_synthetic_generator.py` (6), `tests/test_trip_tables.py` (4). Full suite 99 passed.

## Sources checked online (2026-12-15)
CDC logging interval at most 30 minutes (Pink Book ch. 5); WHO PQS E004 carrier and cold-box cold-life specifications (E004/VC01: 15 h and 30 h; CB05.4: 48 h and 96 h); USP <1079> default activation energy 83.144 kJ/mol (via a secondary source; the USP text itself was paywalled).

## Findings
1. V3 normal readings are independent and uniform; excursions are fixed 11-reading blocks. No temporal structure to fit.
2. V3 shipment durations do not follow distance.
3. Generated normal data match V3 levels (KS 0.02-0.12); cooling-failure outcomes depend mainly on insulation time constant and ambient temperature.
4. The integrity score hardly moves during a trip (no trip leaves "intact"), so route colour must use breach and threat flags.
5. The ERSL penalty is 15-190 times larger than an Arrhenius estimate.

## Open
- No real public cold-chain dataset obtained; validation is against V3 only.
- Team decisions: ERSL penalty and 24-hour saturation; AI/ML scope; dataset links.
- Docker and both database containers are running again for the loading step. Nothing committed.
