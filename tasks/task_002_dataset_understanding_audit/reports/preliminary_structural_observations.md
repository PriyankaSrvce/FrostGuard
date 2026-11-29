# FROSTGUARD V3 — Preliminary Structural Observations (`TASK-002` Prompt 1)

> **MANDATORY STAGE LABEL:**  
> All findings in this document are **Preliminary observations — not normalization conclusions**.  
> Per `TASK-002` Prompt 1 rules, this document does **not** perform functional dependency analysis, does **not** declare normalization violations, does **not** recommend dropping columns, and does **not** propose a final relational schema.

---

## 1. Wide Denormalized Snapshot vs. Entity Worksheets (`Master_Observations`)

`Master_Observations` (10,000 rows × 36 columns) is structured as a wide analytical/telemetry flat table that combines attributes from at least five other worksheets:
- **Batch attributes repeated in `Master_Observations`:** `batch_id`, `parent_batch_id`, `manufactured_date`, `expiry_date`, `batch_status`, `cpis_current`, `ersl_days`.
- **Product attributes repeated in `Master_Observations`:** `product_id`, `product_name` (`Products.name`), `product_type`, `temp_min_limit` (`Products.temp_min_celsius`), `temp_max_limit` (`Products.temp_max_celsius`).
- **Facility & Zone attributes repeated in `Master_Observations`:** `location_id`, `location_name` (`Facilities.name`), `location_type`, `district`, `state`, `gps_lat`, `gps_lng`, `zone_id`.
- **Batch-level analytical outputs repeated on every reading row of that batch:** `mkt_celsius`, `cpis_current`, `ersl_days`. Because each of the 250 observed batches has 40 time-series rows in `Master_Observations`, batch-level summary numbers (`mkt_celsius`, `cpis_current`, `ersl_days`) repeat across all 40 observation rows belonging to the same `batch_id`.

---

## 2. Partial Telemetry Coverage Across the 500 Batches (250 Observed vs. 250 Unobserved)

Comparing `Master_Observations`, `Batches`, and `MKT_Results` reveals an important structural partition among the 500 batches in `Batches`:
- `Batches` contains **500 distinct batches** (`450` root batches with `parent_batch_id = NULL`, and `50` split child batches with `parent_batch_id != NULL`).
- `Master_Observations` contains sensor readings for **exactly 250 distinct batches** (`250 batches × 40 readings = 10,000 rows`).
- All 250 batches present in `Master_Observations` are **root batches** (`0` of the 50 split child batches appear in `Master_Observations`, which is why `Master_Observations.parent_batch_id` is 100% null across all 10,000 rows).
- In `MKT_Results` (500 rows), the **250 rows with `mkt_status = 'VALID'`** (`reading_count = 40`, `duration_hours = 120`) correspond 1-to-1 to the 250 batches in `Master_Observations`, while the remaining **250 rows have `mkt_status = 'INSUFFICIENT_DATA'`** (`reading_count = 0`, `duration_hours = 0`, and `mkt_celsius = NULL`).
- Despite having `0` rows in `Master_Observations`, the other 250 batches still have populated rows in `CPIS_Results` (500 rows), `ERSL_Results` (500 rows), `Shipments` (430 distinct batches), and `BRPE_Results` (500 distinct assessed batches).

---

## 3. Stored / Cached Summary Fields Across Multiple Worksheets

Several calculated metrics appear in both dedicated result worksheets and entity/observation worksheets:
1. **CPIS Score (`cpis_current` vs. `cpis_value` vs. `cpis_at_assessment`):**
   - `Batches.cpis_current` and `CPIS_Results.cpis_value` are **100% identical across all 500 batches**.
   - `Master_Observations.cpis_current` matches `Batches.cpis_current` for all 250 observed batches.
   - `BRPE_Results.cpis_at_assessment` records the batch's CPIS score across the 6,448 propagation rows.
2. **ERSL Days (`Batches.ersl_days` vs. `ERSL_Results.ersl_days` vs. `Master_Observations.ersl_days`):**
   - `Batches.ersl_days` and `ERSL_Results.ersl_days` are **100% identical across all 500 batches**.
   - `Master_Observations.ersl_days` matches `Batches.ersl_days` for all 250 observed batches.
3. **Product Name Repetition (`product_name` vs. `Products.name`):**
   - Product names appear in `Products.name`, `CPIS_Weight_Config.product_name`, `Master_Observations.product_name`, and `MKT_Results.product_name`.

*(Note: Project Report Part 1 Table 4.4 Design Decision `DD3` explicitly notes that `Batches.cpis_current` and `Batches.ersl_days` are intended as procedure-maintained dashboard caches in the target design. In Prompt 1, we record this strictly as an empirical observation.)*

---

## 4. Identical / Parallel Columns Inside `BRPE_Results`

Direct column comparison across all `6,448` rows of `BRPE_Results` identified two pairs of columns with 100% identical values in every row:
1. `BRPE_Results.source_event_id` (Col 1) and `BRPE_Results.origin_incident_id` (Col 2) are **100% identical across all 6,448 rows** (both reference `Sensor_Events.event_id` `1..183`).
2. `BRPE_Results.path_length` (Col 17) and `BRPE_Results.propagation_depth` (Col 18) are **100% identical across all 6,448 rows** (taking integer values `0` for direct exposure, and `1` or `2` for propagated exposure).

---

## 5. Multiple Perspectives on Co-Location and Lineage Risk Propagation

- `BRPE_Results` (`6,448` rows) records the output of three rule types:
  - `BRPE-DIR-01` (`relationship_type = 'direct'`, `4,996` rows)
  - `BRPE-COL-02` (`relationship_type = 'co_located'`, `819` rows)
  - `BRPE-SPL-03` (`relationship_type = 'split_child'`, `633` rows)
- For the `819` co-location rows, `BRPE_Synthetic_Evidence` (`1,638` rows) provides two child rows per `assessment_id` (`batch_role = 'origin'` and `batch_role = 'assessed'`) with explicit `occupancy_start` and `occupancy_end` timestamps in the same `facility_id` and `storage_zone_id`.
- For the `633` lineage rows (`split_child`), `exposure_overlap_min` in `BRPE_Results` is `NULL`, and `parent_batch_id` is populated (along with 27 additional rows where `parent_batch_id` is populated, totaling `660` non-null `parent_batch_id` rows in `BRPE_Results`).

---

## 6. Historical Domain Timestamps vs. Dataset Generation Timestamps

The workbook contains two distinct eras of timestamps that must not be confused:
1. **Simulated Cold-Chain Domain Timeline (`2024-01` to `2024-07`, anchored at `2024-06-30`):**
   - `Batches.manufactured_date` (`2024-01` to `2024-04`) and `expiry_date` (`2025` to `2027`).
   - `Master_Observations.timestamp`, `Shipments.departed_at`/`arrived_at`, `Sensor_Events.detected_at`/`resolved_at`, and `BRPE_Synthetic_Evidence.occupancy_start`/`occupancy_end` all occur in **2024**.
   - `Master_Observations.batch_status_reference_date`, `Batches.batch_status_as_of_date`, and `ERSL_Results.assessment_date` are all fixed at **`2024-06-30`**.
2. **Synthetic Dataset Pipeline Execution Timestamps (`2026-11-02`):**
   - `CPIS_Results.computed_at` and `BRPE_Results.assessed_at` carry ISO UTC timestamps from when the V2/V3 generator script ran (`2026-11-02T15:48:52...+00:00`), matching `Change_Log.Date = '2026-11-02'`.

---

## 7. Parameter & Type Differences Across Worksheets

1. **Activation Energy (`Products.mkt_activation_energy` vs. `MKT_Results.activation_energy_dh`):**
   - For `product_id = 1` (`BCG Vaccine (Freeze-Dried)`), `Products.mkt_activation_energy` is `83144` J/mol, whereas `MKT_Results.activation_energy_dh` for all batches of `product_id = 1` is `83000` J/mol. For the remaining 15 products (`product_id` `2..16`), both columns hold identical round-thousand values (`72000` to `92000`).
2. **Device Identifier Formats (`Master_Observations.device_id` vs. `Sensor_Events.device_id`):**
   - `Master_Observations.device_id` has 12 distinct values formatted by state code and location ID (e.g., `DEV-TEL-02`, `DEV-MAH-14`).
   - `Sensor_Events.device_id` has 183 distinct values (1 per event) formatted as logger serials (`DEV-LOGGER-04-0001`..`DEV-LOGGER-11-0183`).
   - There is zero value overlap between the two columns, and no separate `Devices` worksheet exists in the workbook.
3. **Mixed Timestamp Representation in `BRPE_Results`:**
   - In `BRPE_Results`, `exposure_start` and `exposure_end` contain both Python `datetime.datetime` objects and string representations (`'2024-05-24 07:00:00.000'`) within the same column.

---

## 8. Comparison Between V3 Workbook Worksheets and Project Report Target Schema

Comparing the actual 19-sheet V3 workbook against the target architecture described in [FROSTGUARD_Report_Part1.docx (1).PDF](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/reports/FROSTGUARD_Report_Part1.docx%20(1).PDF) and [FROSTGUARD_Report_Part2.docx (1).PDF](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/reports/FROSTGUARD_Report_Part2.docx%20(1).PDF) shows that worksheet names do not map 1-to-1 to the 20 proposed SQL tables:

| Workbook Worksheet | Corresponding Target Concept in Project Reports | Structural Difference Observed |
| :--- | :--- | :--- |
| `Master_Observations` | MongoDB `sensor_readings` + MySQL `batches` / `locations` / `products` | Wide 36-column flat table in Excel vs. nested document array in MongoDB |
| `Products` | MySQL `products` (and references `manufacturers`) | No separate `Manufacturers` worksheet in V3 workbook (`manufacturer_id` `1..6` matches the 6 manufacturer rows in `Facilities`) |
| `CPIS_Weight_Config` | MySQL `product_stress_profiles` | Workbook includes `weight_config_id`, `product_name`, `weight_sum`, `formula_version`, `config_source`, `config_status`; report DDL adds 5 `sens_*` ENUM columns |
| `Facilities` | MySQL `locations` | Workbook lacks `created_at`; `pincode` is `int64` in Excel vs. `CHAR(6)` in DDL |
| `CPIS_Results`, `ERSL_Results`, `MKT_Results` | MySQL `cpis_scores`, `stress_indices`, `batches` cached columns | Workbook separates `CPIS_Results`, `ERSL_Results`, and `MKT_Results` into three 500-row batch-level sheets; no separate `stress_indices` per-event table exists in the workbook |
| `BRPE_Results` | MySQL `batch_risk_assessments` | Workbook has 26 columns (including `origin_incident_id`, `origin_batch_id`, `parent_batch_id`, `shipment_id`, `propagation_path`, `evidence_status`) vs. 12 columns in Report Part 2 DDL |
| `BRPE_Synthetic_Evidence` | MySQL `product_colocations` | Workbook stores 2 rows per co-location assessment (`origin` and `assessed` occupancy intervals) rather than a single pairwise `(batch_a_id, batch_b_id)` row |
| *(Absent from Workbook)* | MySQL `manufacturers`, `users`, `quarantine_orders`, `audit_log`, `ml_models`, `gap_estimates`, `anomaly_scores`, `incident_extractions` | Present in Report Part 1/Part 2 conceptual model & DDL, but not present as worksheets in `FROSTGUARD_Master_FINAL_v3 (1).xlsx` |

