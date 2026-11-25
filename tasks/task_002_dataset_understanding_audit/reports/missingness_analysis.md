# FROSTGUARD V3 — Missingness Analysis Report (`TASK-002` Prompt 2A)

- **Task ID:** `TASK-002` (Phase: Prompt 2A — Detailed Statistical Profiling)
- **Generated CSV Tables:**
  - [03_missingness_by_worksheet.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/03_missingness_by_worksheet.csv)
  - [04_missingness_by_column.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/04_missingness_by_column.csv)
- **Visualization:** [fig02_missingness_profile_14_columns.svg](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/figures/fig02_missingness_profile_14_columns.svg)

---

## 1. Executive Missingness Summary

Across the entire **FROSTGUARD V3** workbook (`19` worksheets, `220` columns, `587,411` total cells):
- **Total Null (`NaN`/`NULL`) Cells:** `23,899` out of `587,411` cells (**`4.0685%`** overall cell missingness; **`95.9315%`** cell completeness).
  - **Substantive Sheets (14 sheets, `584,344` cells):** `23,501` null cells (**`4.0218%`**).
  - **Metadata / Documentation Sheets (5 sheets, `3,067` cells):** `398` null cells (**`12.9769%`**).
- **Blank / Whitespace-Only String Cells:** **`0`** across all 220 columns and 19 worksheets. Every missing value in the workbook is represented cleanly as an empty Excel cell (`NULL`/`NaN`), with zero disguised whitespace strings (`""` or `"   "`).
- **Columns by Missingness Tier (`220` Total Columns):**
  - **`0% (No Missing Values)`:** `206` columns (`93.6364%` of columns — `181` substantive + `25` metadata)
  - **`Low (<20%)`:** `3` columns (`1.3636%` — `1` substantive + `2` metadata)
  - **`Moderate (20-60%)`:** `3` columns (`1.3636%` — `3` substantive)
  - **`High (60-99.9%)`:** `6` columns (`2.7273%` — `4` substantive + `2` metadata)
  - **`Complete (100%)`:** `2` columns (`0.9091%` — `2` substantive)

---

## 2. Missingness Summary by Worksheet (All 19 Worksheets)

| Order | Worksheet Name | Sheet Group | Total Rows | Total Cols | Total Cells | Null Cells | Blank String Cells | Sheet Null % | Cols w/ Nulls | Columns Containing Nulls |
| :---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| 1 | `Master_Observations` | Substantive | 10,000 | 36 | 360,000 | 10,000 | 0 | 2.7778% | 1 | `parent_batch_id` |
| 2 | `Products` | Substantive | 16 | 11 | 176 | 0 | 0 | 0.0000% | 0 | None |
| 3 | `CPIS_Weight_Config` | Substantive | 16 | 12 | 192 | 0 | 0 | 0.0000% | 0 | None |
| 4 | `Batches` | Substantive | 500 | 14 | 7,000 | 950 | 0 | 13.5714% | 2 | `parent_batch_id`, `deleted_at` |
| 5 | `Facilities` | Substantive | 50 | 9 | 450 | 0 | 0 | 0.0000% | 0 | None |
| 6 | `Storage_Zones` | Substantive | 102 | 7 | 714 | 0 | 0 | 0.0000% | 0 | None |
| 7 | `Vehicles` | Substantive | 50 | 9 | 450 | 0 | 0 | 0.0000% | 0 | None |
| 8 | `Shipments` | Substantive | 1,000 | 11 | 11,000 | 0 | 0 | 0.0000% | 0 | None |
| 9 | `Sensor_Events` | Substantive | 183 | 12 | 2,196 | 0 | 0 | 0.0000% | 0 | None |
| 10 | `CPIS_Results` | Substantive | 500 | 14 | 7,000 | 420 | 0 | 6.0000% | 1 | `triggered_by_event` |
| 11 | `ERSL_Results` | Substantive | 500 | 9 | 4,500 | 0 | 0 | 0.0000% | 0 | None |
| 12 | `MKT_Results` | Substantive | 500 | 10 | 5,000 | 750 | 0 | 15.0000% | 3 | `mkt_celsius`, `mkt_kelvin`, `arithmetic_mean_c` |
| 13 | `BRPE_Results` | Substantive | 6,448 | 26 | 167,648 | 11,381 | 0 | 6.7886% | 3 | `parent_batch_id`, `shipment_id`, `exposure_overlap_min` |
| 14 | `Data_Dictionary` | Metadata | 220 | 13 | 2,860 | 397 | 0 | 13.8811% | 3 | `Unit`, `Formula`, `Example_Value` |
| 15 | `Data_Quality_Report` | Metadata | 17 | 4 | 68 | 0 | 0 | 0.0000% | 0 | None |
| 16 | `Provenance_Report` | Metadata | 15 | 5 | 75 | 1 | 0 | 1.3333% | 1 | `Count` |
| 17 | `Change_Log` | Metadata | 7 | 4 | 28 | 0 | 0 | 0.0000% | 0 | None |
| 18 | `BRPE_Synthetic_Evidence` | Substantive | 1,638 | 11 | 18,018 | 0 | 0 | 0.0000% | 0 | None |
| 19 | `Methodology_Notes` | Metadata | 12 | 3 | 36 | 0 | 0 | 0.0000% | 0 | None |

**Concentration by Worksheet:** Exactly **7 worksheets** (`5` substantive + `2` metadata) contain all `14` columns with nulls; the remaining **12 worksheets** (`9` substantive + `3` metadata) are **100.00% complete (`0` null cells)**.

---

## 3. Column-Level Missingness & Pattern Analysis (All 14 Columns with Nulls)

| # | Worksheet | Group | Column Name | Total Rows | Non-Null | Null Count | Null % | Tier | DD `Nullable` | DD Agrees? | Structural / Conditional Missingness Mechanism |
| :---: | :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | :---: | :---: | :--- |
| 1 | `Master_Observations` | Substantive | `parent_batch_id` | 10,000 | 0 | 10,000 | 100.0000% | Complete (100%) | `YES` | **Yes** | **Structural (Root-Batch Selection):** Only 250 of the 500 batches appear in `Master_Observations`, and all 250 are root batches (`parent_batch_id` is null in `Batches` for all 250). |
| 2 | `Batches` | Substantive | `deleted_at` | 500 | 0 | 500 | 100.0000% | Complete (100%) | `YES` | **Yes** | **Structural (Soft-Delete Schema Column):** Reserved for soft-deleted batches; `0` batches are deleted in the V3 dataset snapshot. |
| 3 | `Data_Dictionary` | Metadata | `Formula` | 220 | 11 | 209 | 95.0000% | High (60-99.9%) | `NO` | **No** | **Metadata Optional Field:** Populated only for `11` key derived columns (`age_days`, `in_excursion`, `mkt_celsius`, `cpis_current`, `cpis_value`, `ersl_days`, `propagation_path`). |
| 4 | `Batches` | Substantive | `parent_batch_id` | 500 | 50 | 450 | 90.0000% | High (60-99.9%) | `YES` | **Yes** | **Structural (Batch Lineage Hierarchy):** `450` batches (`90.0%`) are root manufactured batches (no parent); `50` batches (`10.0%`) are split child sub-batches referencing 46 parent batches. |
| 5 | `BRPE_Results` | Substantive | `parent_batch_id` | 6,448 | 660 | 5,788 | 89.7643% | High (60-99.9%) | `YES` | **Yes** | **Conditional (Lineage & Child-Batch Context):** Populated for all `633` `split_child` rows (`100%`) plus `27` `direct`/`co_located` rows where the assessed batch is a child batch (`660` total); null for `5,788` root-batch assessments. |
| 6 | `CPIS_Results` | Substantive | `triggered_by_event` | 500 | 80 | 420 | 84.0000% | High (60-99.9%) | `YES` | **Yes** | **Conditional (Event-Triggered vs. Baseline Batches):** Populated for the `80` batches (`16.0%`) affected by a specific `Sensor_Events.event_id` (matching the `80` batches with `penalty_days > 0` in `ERSL_Results`); null for `420` un-breached baseline batches (`cpis_value` `0.996..0.998`). |
| 7 | `Data_Dictionary` | Metadata | `Unit` | 220 | 50 | 170 | 77.2727% | High (60-99.9%) | `NO` | **No** | **Metadata Optional Field:** Populated for `50` physical, temporal, or boolean columns; null for `170` identifier, descriptive, and metadata columns. |
| 8 | `BRPE_Results` | Substantive | `shipment_id` | 6,448 | 1,488 | 4,960 | 76.9231% | High (60-99.9%) | `YES` | **Yes** | **Conditional (Shipment Association):** Populated for `1,488` assessments (`23.08%`) associated with a transit shipment (`461` distinct shipments); null for `4,960` stationary/non-shipment assessments. |
| 9 | `MKT_Results` | Substantive | `mkt_celsius` | 500 | 250 | 250 | 50.0000% | Moderate (20-60%) | `YES` | **Yes** | **Conditional (`mkt_status == 'INSUFFICIENT_DATA'`):** Populated for all `250` `VALID` batches (`reading_count = 40`); null for all `250` `INSUFFICIENT_DATA` batches (`reading_count = 0`). |
| 10 | `MKT_Results` | Substantive | `mkt_kelvin` | 500 | 250 | 250 | 50.0000% | Moderate (20-60%) | `YES` | **Yes** | **Conditional (`mkt_status == 'INSUFFICIENT_DATA'`):** Exact same 250-row partition as `mkt_celsius`. |
| 11 | `MKT_Results` | Substantive | `arithmetic_mean_c` | 500 | 250 | 250 | 50.0000% | Moderate (20-60%) | `YES` | **Yes** | **Conditional (`mkt_status == 'INSUFFICIENT_DATA'`):** Exact same 250-row partition as `mkt_celsius`. |
| 12 | `BRPE_Results` | Substantive | `exposure_overlap_min` | 6,448 | 5,815 | 633 | 9.8170% | Low (<20%) | `YES` | **Yes** | **Conditional (`relationship_type == 'split_child'`):** Populated for `100%` of `direct` (`4,996`) and `co_located` (`819`) assessments (`5,815` rows); null for `100%` of `split_child` lineage assessments (`633` rows), where risk propagates by parent-child split rather than zone time-window overlap. |
| 13 | `Data_Dictionary` | Metadata | `Example_Value` | 220 | 202 | 18 | 8.1818% | Low (<20%) | `NO` | **No** | **Metadata Omission on V3-Added & 100%-Null Rows:** Blank for `2` 100%-null columns (`Master_Observations.parent_batch_id`, `Batches.deleted_at`) and for the `16` rows (`204..219`) appended to `Data_Dictionary` in V3 (`batch_status_as_of_date`, `batch_status_reference_date`, `BRPE_Synthetic_Evidence` [11 cols], `Methodology_Notes` [3 cols]). |
| 14 | `Provenance_Report` | Metadata | `Count` | 15 | 14 | 1 | 6.6667% | Low (<20%) | `NO` | **No** | **Metadata Footnote Row:** Populated for all `14` entity rows; null on Row 15 (`Section = 'NOTE'`, `Category = 'COUNTING_RULE'`), which is a textual instruction warning against summing entity counts. |

---

## 4. Key Conclusions from Missingness Analysis

1. **Zero Unexplained or Random Missingness in Substantive Data:** Every single null value across the 10 substantive columns (`23,501` cells) is 100% governed by deterministic domain structure (root vs. child batch hierarchy, active vs. soft-deleted status, event-triggered vs. baseline CPIS evaluation, 250 observed `VALID` MKT batches vs. 250 unobserved `INSUFFICIENT_DATA` batches, and direct/co-located time-overlap vs. lineage propagation).
2. **100% Agreement Between `Data_Dictionary` and Substantive Sheets:** For all `191` substantive columns, `Data_Dictionary.Nullable` (`10` `YES`, `181` `NO`) matches observed missingness in the workbook with **100% accuracy (`191/191`)**. The only 4 disagreements occur on metadata columns inside `Data_Dictionary` (`Unit`, `Formula`, `Example_Value`) and `Provenance_Report` (`Count`), which were bulk-tagged `Nullable = NO` in `Data_Dictionary`.
3. **Imputation Guidance for Future Stages:** None of the 10 substantive columns with nulls should be imputed! Imputing `mkt_celsius` on `INSUFFICIENT_DATA` batches, or filling `parent_batch_id` on root batches, or filling `exposure_overlap_min` on `split_child` lineage assessments would corrupt the domain semantics explicitly documented in `Methodology_Notes`.

