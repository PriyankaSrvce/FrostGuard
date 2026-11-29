# FROSTGUARD V3 — Data Dictionary Review (`TASK-002` Prompt 1)

- **Task ID:** `TASK-002` (Prompt 1 — Dataset Understanding & Inventory)
- **Source Worksheet Inspected:** `Data_Dictionary` (Worksheet Order 14 in [FROSTGUARD_Master_FINAL_v3 (1).xlsx](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3%20(1).xlsx))
- **Row Count:** `220` rows (excluding header)
- **Column Count:** `13` columns

---

## 1. Structure of the `Data_Dictionary` Worksheet

The `Data_Dictionary` worksheet contains 13 metadata attributes describing the columns of the V3 workbook:

| Position | Column Name | Observed Type | Non-Null Count | Purpose in Dictionary |
| :---: | :--- | :--- | ---: | :--- |
| 1 | `Worksheet` | `str` | 220 / 220 | Exact parent worksheet name (19 distinct worksheets) |
| 2 | `Table` | `str` | 220 / 220 | Lowercase `snake_case` table equivalent of the worksheet name (19 distinct values) |
| 3 | `Column_Name` | `str` | 220 / 220 | Exact column name in the parent worksheet (177 distinct names across 220 entries) |
| 4 | `Description` | `str` | 220 / 220 | Text description of the column's meaning or role |
| 5 | `Data_Type` | `str` | 220 / 220 | Stated data type (`int64`, `str`, `string`, `float64`, `float`, `bool`, `integer`, `object`, `date`, `datetime`) |
| 6 | `Unit` | `str` | 50 / 220 | Measurement or semantic unit (`days`, `°C`, `%`, `lux`, `g`, `boolean`, `dimensionless`, `text`, `minutes`, `count`, `K`, `hours`, `date`, `timestamp`); 170 nulls |
| 7 | `Key_Type` | `str` | 220 / 220 | Documented key annotation in dictionary: `PK` (13 rows), `FK` (38 rows), or `NONE` (169 rows) *(dictionary metadata only; not formally confirmed relational constraints)* |
| 8 | `Nullable` | `str` | 220 / 220 | Stated nullability in dictionary: `NO` (210 rows) or `YES` (10 rows) |
| 9 | `Valid_Range` | `str` | 220 / 220 |Observed min/max bracket (e.g. `[1, 10000]`), `'Domain defined'`, `'Metadata string'`, `'Schema metadata'`, or `'[nan, nan]'` |
| 10 | `Provenance` | `str` | 220 / 220 | `SYNTHETIC_INSPIRED` (167), `SYSTEM_METADATA` (26), `SYNTHETIC / DOCUMENTATION` (16), `DERIVED` (11) |
| 11 | `Formula` | `str` | 11 / 220 | Symbolic formula expression for 11 derived columns; 209 nulls |
| 12 | `Example_Value` | `str` | 202 / 220 | Representative value from the worksheet; 18 nulls |
| 13 | `Validation_Rule` | `str` | 220 / 220 | Integrity rule or review instruction (e.g., `'Valid non-null format'`, `'age_days >= 0'`) |

---

## 2. Coverage Analysis (100% Column Match Verified)

Programmatic comparison between the actual `(Worksheet, Column_Name)` pairs across all 19 worksheets and the 220 rows of `Data_Dictionary` confirmed:

- **Total actual columns across all 19 worksheets:** `220`
- **Total rows in `Data_Dictionary`:** `220`
- **Workbook columns missing from `Data_Dictionary`:** `0` (`set()`)
- **Extra `Data_Dictionary` rows not present in the workbook:** `0` (`set()`)

### Substantive vs. Metadata Column Breakdown
As noted in `Data_Quality_Report` and `FROSTGUARD_brief_Technical_Summary_READABLE (1) (1).pdf`:
1. **Substantive Data, Result & Evidence Columns (`191` columns across 14 sheets):**
   - `Master_Observations` (36), `Products` (11), `CPIS_Weight_Config` (12), `Batches` (14), `Facilities` (9), `Storage_Zones` (7), `Vehicles` (9), `Shipments` (11), `Sensor_Events` (12), `CPIS_Results` (14), `ERSL_Results` (9), `MKT_Results` (10), `BRPE_Results` (26), and `BRPE_Synthetic_Evidence` (11).
   - Sum = `36 + 11 + 12 + 14 + 9 + 7 + 9 + 11 + 12 + 14 + 9 + 10 + 26 + 11 = 191` columns.
2. **Metadata & Documentation Columns (`29` columns across 5 sheets):**
   - `Data_Dictionary` (13), `Data_Quality_Report` (4), `Provenance_Report` (5), `Change_Log` (4), and `Methodology_Notes` (3).
   - Sum = `13 + 4 + 5 + 4 + 3 = 29` columns.
3. **Grand Total:** `191 + 29 = 220` columns.

### Ordering Note Inside `Data_Dictionary`
Rows `0..177` document the initial V2 columns of Sheets 1–13 (`178` columns), rows `178..203` document the columns of `Data_Quality_Report`, `Provenance_Report`, `Change_Log`, and `Data_Dictionary` (`26` columns), and rows `204..219` append the **16 columns added in V3**:
- `Batches.batch_status_as_of_date` (row 204)
- `Master_Observations.batch_status_reference_date` (row 205)
- All 11 columns of `BRPE_Synthetic_Evidence` (rows 206–216)
- All 3 columns of `Methodology_Notes` (rows 217–219)

---

## 3. Evaluation of Descriptions, Types, Units, Formulas & Constraints

### 3.1 Understandability & Template Descriptions
- **Auto-Generated Template Descriptions (`162 / 220` rows):** 162 rows use a mechanical template description of the form `"{Column name with spaces} in {Worksheet} entity"` (e.g., `"Observation id in Master_Observations entity"`, `"Destination loc in Shipments entity"`) or `"Metadata definition attribute {Column}"`.
- **Shared Worksheet-Level Descriptions (`14 / 220` rows):** All 11 rows for `BRPE_Synthetic_Evidence` share the identical description `"Explicitly generated synthetic occupancy evidence supporting a co-location propagation scenario."` Similarly, all 3 rows for `Methodology_Notes` share `"Methodology note describing synthetic-data assumptions and calculation semantics."`
- **Detailed Custom Field Descriptions (`44 / 220` rows):** Specific domain definitions are provided for key derived and excursion fields (`parent_batch_id`, `age_days`, `humidity_pct`, `temp_excursion`, `humidity_excursion`, `light_excursion`, `mechanical_excursion`, `in_excursion`, `mkt_celsius`, `cpis_current`, `cpis_value`, `ersl_days`, `humidity_weight`, `contact_phone`, `propagation_path`, `batch_status_as_of_date`, `batch_status_reference_date`).

### 3.2 Documented Data Types vs. Observed Data Types
- `Data_Dictionary` mixes pandas dtype labels (`int64`, `float64`, `bool`, `object`) with Python/SQL type names (`str`, `string`, `float`, `integer`, `date`, `datetime`).
- **Notable Mismatches Between Documented Type and Actual Cells:**
  1. `Vehicles.contact_phone` (Row 94): Documented as `Data_Type = string`, `Unit = text`, `Description = "Contact phone stored as text to preserve leading zeros and formatting."` However, in the actual `Vehicles` worksheet, all 50 values are stored as **64-bit integers (`int64`)** (e.g., `919813356886`).
  2. `Batches.deleted_at` (Row 70): Documented as `Data_Type = float64` with `Valid_Range = [nan, nan]` because the column is 100% null in pandas (`float64` NaN), even though semantically it is a soft-delete timestamp (`TIMESTAMP NULL`).
  3. `Master_Observations.parent_batch_id` (Row 3): Documented as `Data_Type = string` with `Valid_Range = [nan, nan]`; in pandas it loads as `float64` because all 10,000 rows are null.
  4. `BRPE_Results.exposure_start` and `exposure_end` (Rows 164–165): Documented as `Data_Type = str`, whereas actual Excel cells contain a mixture of `datetime.datetime` objects and `str` strings.

### 3.3 Documented Units and Formulas
- **Units (`50 / 220` rows populated):** Physical and temporal units (`°C`, `%`, `lux`, `g`, `K`, `days`, `hours`, `minutes`) are documented for most measurement and threshold columns, though `Products.mkt_activation_energy` and `MKT_Results.activation_energy_dh` have `Unit = NaN` (their unit is `J/mol`, as noted in the technical summary).
- **Formulas (`11 / 220` rows populated):** Symbolic formulas are explicitly recorded for:
  - `Master_Observations`: `age_days`, `in_excursion`, `mkt_celsius`, `cpis_current`, `ersl_days`
  - `Batches`: `cpis_current`, `ersl_days`
  - `CPIS_Results`: `cpis_value`
  - `ERSL_Results`: `ersl_days`
  - `MKT_Results`: `mkt_celsius`
  - `BRPE_Results`: `propagation_path`
  - Other calculated fields (such as `CPIS_Weight_Config.weight_sum`, `ERSL_Results.original_remaining_days`, `Sensor_Events.breach_duration_min`, `BRPE_Results.exposure_overlap_min`, and `MKT_Results.mkt_kelvin`) have `Formula = NaN` in `Data_Dictionary` (though their formulas are explained in `Methodology_Notes`).

---

## 4. Anomalies in `Data_Dictionary` Key, Nullability, and Example Metadata

While preserving `Data_Dictionary` strictly read-only, our review compared the dictionary's documented `Key_Type` annotations (`PK`, `FK`, `NONE`) and `Nullable` flags against the observed identifier patterns, preliminary relationship candidates, and actual cell null counts in the workbook. *(Note: These observations compare dictionary metadata against preliminary empirical patterns; formal primary-key, foreign-key, and normalization analysis is deferred to subsequent project tasks.)*

1. **Non-Relationship Measurement/Status Columns Annotated `Key_Type = FK` in `Data_Dictionary`:**
   - `Products.humidity_max_pct` (Row 42): Annotated `Key_Type = FK` in `Data_Dictionary` (actually a numeric upper humidity limit in `%`).
   - `CPIS_Results.humidity_stress` (Row 122): Annotated `Key_Type = FK` and `Unit = %` in `Data_Dictionary` (actually a `[0.0, 1.0]` dimensionless stress index).
   - `BRPE_Results.evidence_status` (Row 174): Annotated `Key_Type = FK` in `Data_Dictionary` (actually a categorical status string).
   - `BRPE_Results.rule_id` (Row 157): Annotated `Key_Type = FK` in `Data_Dictionary` (categorical rule code `'BRPE-DIR-01'`, `'BRPE-COL-02'`, `'BRPE-SPL-03'`; no separate rules sheet exists in the workbook).
2. **Observed Row-Identifier Candidate Annotated `Key_Type = FK` in `Data_Dictionary`:**
   - `BRPE_Results.assessment_id` (Row 177): Annotated `Key_Type = FK` in `Data_Dictionary`, even though `assessment_id` (`1..6448`, unique per row) is the observed row-identifier candidate of `BRPE_Results` and is referenced by `BRPE_Synthetic_Evidence.assessment_id`.
3. **Preliminary Relationship Candidates Annotated `Key_Type = NONE` in `Data_Dictionary`:**
   - `Batches.current_location` (Row 65) → preliminary relationship candidate matching `Facilities.location_id` (`35/35` values match).
   - `Shipments.origin_location` (Row 98) → preliminary relationship candidate matching `Facilities.location_id` (`35/35` values match).
   - `Shipments.destination_loc` (Row 99) → preliminary relationship candidate matching `Facilities.location_id` (`50/50` values match).
   - `CPIS_Results.triggered_by_event` (Row 129) → preliminary relationship candidate matching `Sensor_Events.event_id` (`80/80` non-null values match).
4. **Stale Pre-V3 `Example_Value` Entries in `Data_Dictionary`:**
   - `CPIS_Weight_Config.config_status` (Row 57): Dictionary `Example_Value` is `'VERIFIED_NORMALIZED'`, whereas actual V3 cells contain `'ILLUSTRATIVE_NORMALIZED'`.
   - `BRPE_Results.evidence_status` (Row 174): Dictionary `Example_Value` is `'VERIFIED_PHYSICAL_BREACH'`, whereas actual V3 cells contain `'SIMULATED_DIRECT_SCENARIO'`, `'SIMULATED_LINEAGE_SCENARIO'`, and `'SIMULATED_COLOCATION_EVIDENCE'`.
   - `Master_Observations.location_id` (Row 11) and `zone_id` (Row 18): Dictionary `Valid_Range` states `[1, 15]` and `[1, 41]`, reflecting the 12 facilities (`location_id` min `2`, max `15`) and 12 zones (`zone_id` min `4`, max `41`) sampled in `Master_Observations`, whereas `Facilities` has `1..50` and `Storage_Zones` has `1..102`.
5. **Reconciled Nullability Flags (`Data_Dictionary` vs. Observed Nulls in Workbook):**
   - In `Data_Dictionary`, exactly **10 rows** are marked `Nullable = YES` and **210 rows** are marked `Nullable = NO`.
   - Those **10 `Nullable = YES` rows** correspond 1-to-1 to the **10 substantive columns** across `Master_Observations` (1), `Batches` (2), `CPIS_Results` (1), `MKT_Results` (3), and `BRPE_Results` (3) that actually contain null/blank values in the workbook.
   - However, **4 metadata/documentation columns** (`Data_Dictionary.Unit` [170/220 nulls], `Data_Dictionary.Formula` [209/220 nulls], `Data_Dictionary.Example_Value` [18/220 nulls], and `Provenance_Report.Count` [1/15 nulls]) also contain observed nulls in the workbook despite being marked `Nullable = NO` in `Data_Dictionary`, bringing the total number of workbook columns with observed nulls to **14 (`10` substantive + `4` metadata)**.

