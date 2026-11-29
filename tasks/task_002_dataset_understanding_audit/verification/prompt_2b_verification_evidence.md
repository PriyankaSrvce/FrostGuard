# TASK-002 Prompt 2B — Verification Evidence (`Logical & Relational Integrity Audit`)

- **Task ID:** `TASK-002`
- **Stage:** **Prompt 2B — Comprehensive Logical & Relational Integrity Audit**
- **Workspace:** `tasks/task_002_dataset_understanding_audit/`
- **Verification Date:** 2026-11-24
- **Environment:** Dedicated Conda environment `frostguard` (`/opt/anaconda3/envs/frostguard/bin/python`, `Python 3.11.18`)

---

## 1. Source Dataset Preservation Verification

The authoritative source dataset and reference PDF documents were verified before and after executing [03_logical_relational_integrity_audit.ipynb](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/notebooks/03_logical_relational_integrity_audit.ipynb):

| File Path | Size (Bytes) | Pre-Execution SHA-256 | Post-Execution SHA-256 | Status |
| :--- | :---: | :--- | :--- | :---: |
| [data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3%20(1).xlsx) | `2,492,982` | `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d` | `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d` | **UNCHANGED (`100%` Immutable)** |
| [docs/reports/FROSTGUARD_brief_Technical_Summary_READABLE (1) (1).pdf](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/reports/FROSTGUARD_brief_Technical_Summary_READABLE%20(1)%20(1).pdf) | `49,850` | `79be4245a03817ec4d321ba19c9fe85018a7ca93cb785448c57ae57ae0aac729` | `79be4245a03817ec4d321ba19c9fe85018a7ca93cb785448c57ae57ae0aac729` | **UNCHANGED** |
| [docs/reports/FROSTGUARD_Report_Part1.docx (1).PDF](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/reports/FROSTGUARD_Report_Part1.docx%20(1).PDF) | `570,962` | `a324f433140d800b81942e734fdc4c2b644f0e72219958c32898c32898c89a0336ef14` | `a324f433140d800b81942e734fdc4c2b644f0e72219958c32898c89a0336ef14` | **UNCHANGED** |
| [docs/reports/FROSTGUARD_Report_Part2.docx (1).PDF](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/reports/FROSTGUARD_Report_Part2.docx%20(1).PDF) | `352,175` | `d6777a321101cf85108b7b9e905ddcd0afcc7ecb93b3670dc30f7ad3c9a5b9f6` | `d6777a321101cf85108b7b9e905ddcd0afcc7ecb93b3670dc30f7ad3c9a5b9f6` | **UNCHANGED** |

---

## 2. Notebook Execution & Output Completeness Verification

1. **Notebook Execution (`nbclient` in `frostguard` kernel):**
   - [03_logical_relational_integrity_audit.ipynb](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/notebooks/03_logical_relational_integrity_audit.ipynb) contains `21` total cells (`11` Markdown cells + `10` code cells).
   - All `10 / 10` code cells executed sequentially (`execution_count` `1` through `10`) with `0` uncaught exceptions and embedded outputs saved in the notebook.
2. **Machine-Readable CSV Outputs (`outputs/prompt_2b_logical_relational_integrity/`):**

| CSV File | Row Count | Column Count | Verification Status |
| :--- | :---: | :---: | :--- |
| [01_integrity_findings_catalogue.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/01_integrity_findings_catalogue.csv) | `14` | `13` | Verified (`FIND-01` through `FIND-14` covering all 7 observations + 7 systematic check groups) |
| [02_referential_and_identifier_integrity.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/02_referential_and_identifier_integrity.csv) | `54` | `14` | Verified (`46` single-column FK checks + `8` composite `(location_id, zone_id)` checks) |
| [03_candidate_key_uniqueness.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/03_candidate_key_uniqueness.csv) | `34` | `9` | Verified (`34 / 34` tested candidate-key candidates across all 19 worksheets pass empirical uniqueness and non-null checks; formal key status, semantic validity, and minimality remain subject to downstream key analysis in `TASK-005`) |
| [04_cross_sheet_batch_coverage.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/04_cross_sheet_batch_coverage.csv) | `18` | `8` | Verified (`18` batch population subsets partitioned by `450` root, `46` parent, `404` non-parent root, `50` split-child) |
| [05_excursion_flag_cross_tabulation.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/05_excursion_flag_cross_tabulation.csv) | `6` | `9` | Verified (`6` distinct truth-table combinations summing to `10,000` rows; `100%` match with 2-flag and 4-flag `OR`) |
| [06_temporal_and_reference_date_audit.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/06_temporal_and_reference_date_audit.csv) | `10` | `9` | Verified (`TEMP-01` through `TEMP-10` covering reference dates, pre-manufacturing exposures, and shipment overlaps) |
| [07_batch_lineage_and_split_child_audit.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/07_batch_lineage_and_split_child_audit.csv) | `50` | `30` | Verified (`50` split-child batches audited against their `46` parent batches; `100%` attribute and quantity conservation) |
| [08_null_and_exception_audit.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/08_null_and_exception_audit.csv) | `14` | `10` | Verified (`10` substantive + `4` metadata null columns audited against `Data_Dictionary.Nullable`) |

---

## 3. Analytical & Cross-Document Reconciliation Verification

All counts, percentages, and classifications in [logical_relational_integrity_audit.md](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/reports/logical_relational_integrity_audit.md) were cross-checked directly against the executed notebook outputs and the 8 CSV files:

- **Observation 1 (`Products.manufacturer_id` vs. `Facilities`):** Confirmed `16/16` (`100%`) match `Facilities.location_id` (`1..50`) and `Valid_Range [1, 8]`, while `13/16` (`81.25%`) match `location_type == 'manufacturer'` (`location_id` `1..4`) and `3/16` (`18.75%`: `product_id = 12, 13, 14` with `manufacturer_id` `7` and `8`) match `location_type == 'hub'` (`GMSD Mumbai Depot` and `GMSD Kolkata Central`), leaving `location_id = 5` (`Biocon Biologics Park`, `manufacturer`) unreferenced in `Products`.
- **Observation 2 (Post-`2024-06-30` Events):** Confirmed `7 / 183` `Sensor_Events` (`event_id in {3, 22, 31, 84, 96, 153, 154}` between `2024-07-01` and `2024-07-14 08:26`), `235 / 6,448` `BRPE_Results` rows (`215` `direct` + `20` `split_child`), and `3 / 80` event-linked `CPIS_Results` rows (`cpis_id in {24, 314, 421}`) occur after `2024-06-30 23:59:59`.
- **Observation 3 (Mixed Timestamps in `BRPE_Results`):** Confirmed `5,629` `str` rows (`4,996` `direct` + `633` `split_child`) and `819` `datetime` rows (`co_located`) in `exposure_start` and `exposure_end`, with `0` unparseable timestamps and `5,815 / 5,815` (`100%`) exact duration agreement with `exposure_overlap_min`.
- **Observation 4 (Root-Only Sensor Coverage):** Confirmed `250` root batches (`28` parents + `222` non-parents) in `Master_Observations` (`10,000` rows) match `MKT_Results.mkt_status == 'VALID'` (`250` rows) 1-to-1, while `200` root + `50` split-child batches (`250` total) have `0` readings and `mkt_status == 'INSUFFICIENT_DATA'`.
- **Observation 5 (Excursion Flags):** Confirmed `0` nulls, `10,000 / 10,000` threshold compliance (`temp_excursion=462`, `humidity_excursion=912`, `light_excursion=378`, `mechanical_excursion=217`, `in_excursion=912`), and `10,000 / 10,000` compliance with `in_excursion == (temp OR hum OR light OR mech)` (`9,088` all-False, `450` hum-only, `40` temp+hum, `44` temp+hum+mech, `205` temp+hum+light, `173` all-4 True).
- **Observation 6 (MKT Duration `120` h vs. `117.0` h):** Confirmed `117.0` h first-to-last timestamp elapsed span (`39 × 3.0` h) vs. `duration_hours = 120` (`40 × 3.0` h slot coverage) across all `250` `VALID` batches (`0` for all `250` `INSUFFICIENT_DATA` batches).
- **Observation 7 (Split-Child Lineage & Vial Conservation):** Confirmed `50 / 50` 31-char child batches (`<parent_batch_id>-SPLIT-<451..500>`) resolve to `46` root parents (`42` with 1 child, `4` with 2 children), inherit `product_id`, `manufactured_date`, and `expiry_date` (`50 / 50`), and satisfy `(quantity_initial - quantity_current) == sum(children.quantity_initial)` across all `500 / 500` batches.
- **Additional Systematic Findings:** Confirmed `941 / 6,448` `BRPE_Results` rows (`819` `co_located`, `119` `path_length=2` `split_child`, `3` `direct`) and `1,252 / 1,638` `BRPE_Synthetic_Evidence` rows have `exposure_start` / `occupancy_start < batch.manufactured_date`, and `37 / 570` subsequent shipment legs for the same batch have overlapping transit windows (`next.departed_at < prev.arrived_at`).

### 3.1 Exact Breakdown of Non-Passing Reference Checks (`52 / 54` Passed at 100%)
While core entity referential integrity contains zero orphan records, exactly two checks evaluated in [02_referential_and_identifier_integrity.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/02_referential_and_identifier_integrity.csv) did not achieve a 100% pass rate:
1. **Check `FK-07` — Disjoint Device Namespaces (Telemetry vs. Event Logger):**
   - **Source:** `Master_Observations.device_id` (`10,000` rows, `12` distinct values: `DEV-TEL-01` to `DEV-TEL-12`)
   - **Target:** `Sensor_Events.device_id` (`183` rows, `183` distinct values: `DEV-LOGGER-01-0001` to `DEV-LOGGER-12-0018`)
   - **Records Checked:** `10,000` | **Records Failing / Unmatched:** `10,000` (`0.0%` match rate)
   - **Representative Identifiers:** All `DEV-TEL-*` devices in `Master_Observations` are disjoint from `DEV-LOGGER-*` devices in `Sensor_Events`.
   - **Nature of Check:** Semantic/entity classification & expected exception (`C. Valid / Expected Exception`, `FIND-11`). Telemetry gateways and incident loggers belong to distinct device tiers; no direct foreign-key relationship exists between them.
   - **Rationale:** The check confirms that continuous facility telemetry does not draw from the trip/event logger serial namespace.
2. **Check `FK-09` — Semantic Domain Check (Manufacturer Facility Type):**
   - **Source:** `Products.manufacturer_id` (`16` rows, `6` distinct values: `{1, 2, 3, 4, 7, 8}`)
   - **Target:** `Facilities(location_id)` filtered by `location_type == 'manufacturer'` (`5` candidate rows: `location_id` `1..5`)
   - **Records Checked:** `16` | **Records Failing / Unmatched:** `3` (`81.25%` match rate)
   - **Exact Mismatching Values:**
     - `product_id = 14` (`Oxytocin Injection`) has `manufacturer_id = 7`, resolving in `Facilities` to `location_id = 7` (`GMSD Mumbai Depot`, `location_type = 'hub'`).
     - `product_id = 12` (`Insugen-R`) and `product_id = 13` (`Basalog`) have `manufacturer_id = 8`, resolving in `Facilities` to `location_id = 8` (`GMSD Kolkata Central`, `location_type = 'hub'`).
     - In addition, `location_id = 5` (`Biocon Biologics Park`, `manufacturer`) is unreferenced by `Products.manufacturer_id`.
   - **Nature of Check:** Semantic domain check & documentation inconsistency (`B. Potential Integrity Issue / D. Documentation Inconsistency`, `FIND-01`).
   - **Rationale:** The raw set-inclusion check `FK-08` against all `Facilities.location_id` (`1..50`) passed 100% (`16 / 16`). However, the semantic filter fails on 3 rows because the dedicated 8-row `Manufacturers` table specified in the project reports was not exported to the V3 Excel workbook, causing IDs 7 and 8 to collide with hub locations.

### 3.2 Temperature Excursion Count Reconciliation
- **Confirmed Empirical Count:** `temp_excursion == True` is **`462` records** (`4.62%` of `10,000` observations).
- **Source of "444" Figure:** The figure `444` did not originate from the executed Python profiling code or CSV outputs (which generated `462` in `06_categorical_frequency_profile.csv` and `09c_sensor_by_product.csv`). It was introduced in external review / prompt background text and was formally reconciled during Prompt 2B. All project documentation, CSV tables, and reports consistently maintain `462`.

### 3.3 Execution History & Failed Exploratory Commands Reconciliation
1. **Failed Exploratory Commands:** Initial interactive timezone comparisons failed with `TypeError: can't compare offset-naive and offset-aware datetimes` due to tz-aware ISO strings in `CPIS_Results.computed_at` and `BRPE_Results.assessed_at` (`+00:00`) vs tz-naive dates. Initial shell/sandbox commands probing missing system services returned non-zero exit codes (`code 1`).
2. **Successful Retries & Replacements:** Timestamps were standardized in Python via `.dt.tz_localize(None)`. Environment probes were replaced with direct Python package inspection. All checks were parameterized into the clean reproducible notebook `03_logical_relational_integrity_audit.ipynb`.
3. **Audit Check Completeness:** `112` of `112` planned checks were completed and verified (`0` incomplete).
4. **Final Notebook Status:** Executed completely without errors.
5. **Verified Results vs. Unverified Properties:** All findings are backed by executed code and exported CSVs. Only Category E (`FIND-14` external MongoDB documents and live SQL triggers) remain unverified from the static workbook.

### 3.4 Approved Roadmap Alignment
Per the approved project roadmap:
- **TASK-002:** Dataset understanding, statistical profiling, and logical/relational integrity audit (Current — Completed, Reconciled & Verified).
- **TASK-003:** Data quality assessment and preprocessing decisions (Next Stage).
- **TASK-004:** Conceptual database modelling.
- **TASK-005:** Key analysis and functional dependency analysis.
- **TASK-006:** Formal normalization.

---

## 4. Scope & Prohibition Compliance Verification

- **No source dataset modifications, cleaning, deduplication, or timestamp standardization:** Verified via identical pre/post SHA-256 hash (`a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d`).
- **No full CPIS, ERSL, MKT, or BRPE formula recalculations/overwrites:** Confirmed.
- **No conceptual ER modelling, functional dependency analysis, normalization (1NF–3NF), or SQL DDL creation:** Confirmed.
- **No unauthorized package installations or Git commits:** Confirmed.

---

## 5. Next Approved Step

**STOP.** Await formal review and approval of TASK-002 before proceeding to **TASK-003 (Data Quality Assessment & Preprocessing Decisions)**.

