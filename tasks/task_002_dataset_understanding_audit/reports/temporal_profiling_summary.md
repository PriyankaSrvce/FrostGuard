# FROSTGUARD V3 — Temporal Profiling Summary Report (`TASK-002` Prompt 2A)

- **Task ID:** `TASK-002` (Phase: Prompt 2A — Detailed Statistical Profiling)
- **Generated CSV Table:** [07_temporal_profile.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/07_temporal_profile.csv) (`22` temporal columns across `10` worksheets)

---

## 1. Overview of Temporal Columns & Two Timeline Eras

The FROSTGUARD V3 workbook contains **22 temporal columns** (`21` in substantive worksheets + `1` in `Change_Log`). Profiling reveals **two distinct chronological eras**:
1. **Simulated Cold-Chain Domain Timeline (`2024-01-01` to `2027-04-28`, anchored at Historical Reference Date `2024-06-30`):**
   - Manufacturing dates, vehicle calibration dates, sensor observations, shipments, sensor events, co-location occupancy intervals, and historical reference dates occur in **2024** (with product expiry dates extending to **2024–2027**).
2. **Dataset Pipeline Execution Timeline (`2026-11-02`):**
   - `CPIS_Results.computed_at`, `BRPE_Results.assessed_at`, and `Change_Log.Date` record the wall-clock execution date when the synthetic V2/V3 generator ran (`2026-11-02T15:48:52...+00:00`).

---

## 2. Complete Inventory & Coverage of All 22 Temporal Columns

| Worksheet | Column Name | Non-Null | Nulls | Observed Python Type(s) | Format Pattern | Timezone | Min Date / Timestamp | Max Date / Timestamp | Span (Days) | Distinct |
| :--- | :--- | ---: | ---: | :--- | :--- | :--- | :--- | :--- | ---: | ---: |
| `Master_Observations` | `timestamp` | 10,000 | 0 | `str` | `YYYY-MM-DD HH:MM:SS.000` | Naive | `2024-01-03 00:00:00` | `2024-05-06 21:00:00` | 124.8750 | 1,000 |
| `Master_Observations` | `manufactured_date` | 10,000 | 0 | `str` | `YYYY-MM-DD` | Naive | `2024-01-01` | `2024-04-30` | 120.0000 | 109 |
| `Master_Observations` | `expiry_date` | 10,000 | 0 | `str` | `YYYY-MM-DD` | Naive | `2024-10-01` | `2027-04-28` | 939.0000 | 162 |
| `Master_Observations` | `batch_status_reference_date` | 10,000 | 0 | `Timestamp` | Excel native datetime | Naive | `2024-06-30 00:00:00` | `2024-06-30 00:00:00` | 0.0000 | 1 |
| `Batches` | `manufactured_date` | 500 | 0 | `str` | `YYYY-MM-DD` | Naive | `2024-01-01` | `2024-04-30` | 120.0000 | 120 |
| `Batches` | `expiry_date` | 500 | 0 | `str` | `YYYY-MM-DD` | Naive | `2024-10-01` | `2027-04-28` | 939.0000 | 237 |
| `Batches` | `deleted_at` | 0 | 500 | `None` (all null) | `100% NULL` (`float64`) | N/A | N/A | N/A | N/A | 0 |
| `Batches` | `batch_status_as_of_date` | 500 | 0 | `Timestamp` | Excel native datetime | Naive | `2024-06-30 00:00:00` | `2024-06-30 00:00:00` | 0.0000 | 1 |
| `Vehicles` | `last_calibration` | 50 | 0 | `str` | `YYYY-MM-DD` | Naive | `2024-01-01` | `2024-04-28` | 118.0000 | 39 |
| `Shipments` | `departed_at` | 1,000 | 0 | `str` | `YYYY-MM-DD HH:MM:SS.000` | Naive | `2024-01-09 17:00:00` | `2024-06-27 17:00:00` | 170.0000 | 753 |
| `Shipments` | `arrived_at` | 1,000 | 0 | `str` | `YYYY-MM-DD HH:MM:SS.000` | Naive | `2024-01-10 10:00:00` | `2024-06-28 23:00:00` | 170.5417 | 856 |
| `Sensor_Events` | `detected_at` | 183 | 0 | `str` | `YYYY-MM-DD HH:MM:SS.000` | Naive | `2024-01-22 04:00:00` | `2024-07-14 08:00:00` | 174.1667 | 178 |
| `Sensor_Events` | `resolved_at` | 183 | 0 | `str` | `YYYY-MM-DD HH:MM:SS.000` | Naive | `2024-01-22 07:18:00` | `2024-07-14 08:26:00` | 174.0472 | 183 |
| `CPIS_Results` | `computed_at` | 500 | 0 | `str` | ISO-8601 UTC (`...T...+00:00`) | UTC (`+00:00`) | `2026-11-02 15:48:52.338978+00:00` | `2026-11-02 15:48:52.385713+00:00` | 0.0000 | 500 |
| `ERSL_Results` | `assessment_date` | 500 | 0 | `str` | `YYYY-MM-DD` | Naive | `2024-06-30` | `2024-06-30` | 0.0000 | 1 |
| `ERSL_Results` | `expiry_date` | 500 | 0 | `str` | `YYYY-MM-DD` | Naive | `2024-10-01` | `2027-04-28` | 939.0000 | 237 |
| `BRPE_Results` | `exposure_start` | 6,448 | 0 | `datetime`, `str` | Mixed Excel datetime & string | Naive | `2024-01-22 04:00:00` | `2024-07-14 08:00:00` | 174.1667 | 225 |
| `BRPE_Results` | `exposure_end` | 6,448 | 0 | `datetime`, `str` | Mixed Excel datetime & string | Naive | `2024-01-22 07:18:00` | `2024-07-14 08:26:00` | 174.0472 | 230 |
| `BRPE_Results` | `assessed_at` | 6,448 | 0 | `str` | ISO-8601 UTC (`...T...+00:00`) | UTC (`+00:00`) | `2026-11-02 15:48:52.501153+00:00` | `2026-11-02 15:48:52.552422+00:00` | 0.0000 | 6,448 |
| `Change_Log` | `Date` | 7 | 0 | `str` | `YYYY-MM-DD` | Naive | `2026-11-02` | `2026-11-02` | 0.0000 | 1 |
| `BRPE_Synthetic_Evidence` | `occupancy_start` | 1,638 | 0 | `Timestamp` | Excel native datetime | Naive | `2024-01-25 04:00:00` | `2024-04-24 15:00:00` | 90.4583 | 47 |
| `BRPE_Synthetic_Evidence` | `occupancy_end` | 1,638 | 0 | `Timestamp` | Excel native datetime | Naive | `2024-01-25 06:36:00` | `2024-04-25 02:43:00` | 90.8382 | 47 |

---

## 3. Mixed Timestamp Representation Analysis in `BRPE_Results`

A critical descriptive finding in `BRPE_Results` (`6,448` rows) is that `exposure_start` and `exposure_end` contain **mixed Python data types within the same column**:
- **`relationship_type == 'co_located'` (`819` rows):** `100%` (`819 / 819`) of `exposure_start` and `exposure_end` values are stored as native Excel **`datetime.datetime`** objects (`YYYY-MM-DD HH:MM:SS`).
- **`relationship_type == 'direct'` (`4,996` rows) and `'split_child'` (`633` rows):** `100%` (`5,629 / 5,629`) of `exposure_start` and `exposure_end` values are stored as Python **`str`** timestamp strings with `.000` milliseconds (`'2024-05-24 07:00:00.000'`).
- **Root Cause:** During the V3 correction pass (documented in `Change_Log` row 7), the 819 co-location overlap intervals were recalculated from `BRPE_Synthetic_Evidence` (whose `occupancy_start`/`occupancy_end` are native Excel `datetime` cells) and written back into `BRPE_Results` as `datetime` objects, whereas the `5,629` untouched V2 rows retained their original string formatting.
- **Additional Storage-Format Contrast:** Similarly, the three V3-added reference-date/evidence sheets (`Master_Observations.batch_status_reference_date`, `Batches.batch_status_as_of_date`, and `BRPE_Synthetic_Evidence.occupancy_start`/`occupancy_end`) store dates as native Excel `Timestamp` cells, whereas `ERSL_Results.assessment_date` and all V2 date columns (`manufactured_date`, `expiry_date`, `departed_at`, `arrived_at`, `detected_at`, `resolved_at`) are stored as `str`.

---

## 4. Time-Series Sampling Regularity & Timestamp Span vs. `MKT_Results.duration_hours`

- **Readings per Observed Batch:** Every one of the `250` distinct batches in `Master_Observations` has **exactly `40` observations** (`250 × 40 = 10,000` rows).
- **Sampling Interval ($\Delta t$) & Consecutive Transitions:** Sorting by `(batch_id, timestamp)` and computing consecutive differences $\Delta t = t_i - t_{i-1}$ across all 250 batches yields **`39` inter-reading intervals per batch** (`250 × 39 = 9,750` total intervals):
  - **`dt = 3.0 hours`:** **`9,750 / 9,750` intervals (`100.00%`)**.
  - **Irregular intervals or intra-batch time gaps:** **`0`**.
- **Reconciliation of First-to-Last Timestamp Elapsed Span (`117.0` Hours) vs. `MKT_Results.duration_hours` (`120` Hours):**
  - **Verified First-to-Last Timestamp Elapsed Span (`Master_Observations`):** For all `250/250` observed batches, the elapsed time from the first reading (`min_ts`, at `00:00:00` on `age_days = 2`) to the 40th reading (`max_ts`, at `21:00:00` on `age_days = 6`) is **strictly `117.0` hours** ($39\text{ intervals} \times 3.0\text{ hours/interval} = 117.0\text{ hours}$, or `4.875` days; e.g., `BATCH-BCG-202401-0057` spans `2024-01-17 00:00:00` to `2024-01-21 21:00:00`).
  - **Intended / Nominal 5-Day Monitoring Window (`8` three-hour slots/day $\times 5$ calendar days):** Each observed batch has `8` readings per calendar day (`00:00`, `03:00`, `06:00`, `09:00`, `12:00`, `15:00`, `18:00`, `21:00`) across `5` consecutive calendar days (`age_days` `2, 3, 4, 5, 6`). If each of the `40` readings is treated as representing a `3.0`-hour monitoring slot ($40 \times 3.0\text{ h}$), the cumulative slot duration is `120.0` hours (`5 × 24` hours), whereas the point-to-point elapsed span between the first and last instantaneous timestamps is `117.0` hours ($39 \times 3.0\text{ h}$).
  - **Recorded Value in `MKT_Results.duration_hours`:** In `MKT_Results`, all `250` `VALID` batches store `reading_count = 40` and `duration_hours = 120` (and all `250` `INSUFFICIENT_DATA` batches store `0`).
  - **Evidence & Documentation Boundary (Preliminary Observation for Prompt 2B):** In `Data_Dictionary` (Row 149), `MKT_Results.duration_hours` has only the generic description `"Duration hours in MKT_Results entity"` with `Formula = NaN`. `Methodology_Notes` (Row 6) does not specify how `duration_hours` is defined, and `FROSTGUARD_brief_Technical_Summary_READABLE (1) (1).pdf` (Section 8) notes that *"the workbook examples show 40 readings over 120 hours"* while explicitly cautioning that internal timestamp interval handling must be verified rather than assumed. Accordingly, the difference between the **`117.0`-hour first-to-last timestamp span** in `Master_Observations` and **`duration_hours = 120`** in `MKT_Results` is recorded as a **preliminary observation** for **Prompt 2B** (not as an assumed formula or a data defect requiring modification).
- **Repeated `(batch_id, timestamp)` pairs:** **`0`** (`100%` unique per batch; across the 250 batches, there are `1,000` distinct 3-hour timestamp slots between `2024-01-03 00:00:00` and `2024-05-06 21:00:00`).
- **Descriptive Temporal Observation on `Sensor_Events` vs. `2024-06-30` Snapshot Date:**
  - `Sensor_Events.detected_at` and `BRPE_Results.exposure_start` reach a maximum timestamp of **`2024-07-14 08:00:00`** (`resolved_at` max `2024-07-14 08:26:00`), whereas `Batches.batch_status_as_of_date`, `Master_Observations.batch_status_reference_date`, and `ERSL_Results.assessment_date` are fixed at **`2024-06-30`**. (Cross-entity chronological validation is deferred to **Prompt 2B**).

