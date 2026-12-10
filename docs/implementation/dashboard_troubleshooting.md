# Dashboard troubleshooting record

## Expanded dataset issue

The 10× data was present in both stores, but the backend marked it unavailable because the read-only MySQL account had been granted for the previous Docker gateway (`172.19.0.1`). The current Compose network connects from `172.21.0.1`, so the exact account connection failed while the original dataset continued to work.

## Fix

The existing account `frostguard_expanded_reader` now also has `SELECT` permission on `frostguard_expanded_10x` for the current Docker gateway. No write privileges or access to the original database were added. The backend also has persistent local CORS and cookie defaults for the separate frontend on port 3000.

## Verification

- Expanded MySQL connection: `frostguard_expanded_10x`, 5,000 batches.
- Expansion completion marker: present.
- Expanded MongoDB count: 100,000 sensor readings.
- Authenticated `/api/datasets`: `available: true`, 5,000 batches, 100,000 observations.
- Dashboard selector: 10× replicated demo is enabled and can be selected.
