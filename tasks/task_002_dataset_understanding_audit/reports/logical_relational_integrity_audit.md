# FROSTGUARD V3 — Comprehensive Logical & Relational Integrity Audit (`TASK-002` Prompt 2B)

- **Project:** FROSTGUARD — Hybrid SQL–NoSQL Multi-Factor Cold-Chain Batch Integrity and Risk Propagation Intelligence System
- **Task ID:** `TASK-002`
- **Phase:** Dataset Understanding & Audit — **Prompt 2B: Logical & Relational Integrity Audit**
- **Task Workspace:** `tasks/task_002_dataset_understanding_audit/`
- **Authoritative Dataset:** [data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3%20(1).xlsx) (`V3`, `2,492,982` bytes, SHA-256: `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d`)
- **Executed Audit Notebook:** [notebooks/03_logical_relational_integrity_audit.ipynb](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/notebooks/03_logical_relational_integrity_audit.ipynb)
- **Machine-Readable Audit Outputs:** `outputs/prompt_2b_logical_relational_integrity/` (`01`–`08` CSV files)
- **Date:** 2026-11-24

> **MANDATORY SCOPE & PRESERVATION NOTICE:**  
> This audit was executed strictly read-only against the authoritative V3 workbook inside the dedicated `frostguard` Conda environment (`Python 3.11.18`). No records were cleaned, modified, deduplicated, or recalculated, and no conceptual ER modelling, functional dependency analysis, or schema normalization was performed.

---

## 7.1 Executive Summary

### Overall Integrity Assessment
The **FROSTGUARD V3** synthetic demonstration workbook (`19` worksheets, `21,547` total rows, `220` columns: `191` substantive + `29` metadata) exhibits **high structural, referential, key-uniqueness, and cross-sheet attribute integrity**, alongside a clearly bounded set of **synthetic generator artifacts and metadata inconsistencies** that must be accounted for before conceptual ER modelling and relational normalization:

- **Candidate-Key Candidates Empirical Uniqueness & Non-Null Status (`34 / 34` tested candidates passed):** 34/34 tested candidate-key candidates passed empirical uniqueness and non-null checks across all 19 worksheets (`0` duplicate keys, `0` null key rows). Formal key status, semantic validity, and minimality remain subject to downstream key analysis.
- **Referential & Identifier Scope Clarification (`52 / 54` reference checks passed at 100%):** 52 out of 54 reference checks passed at 100% with zero orphan rows across core transactional and entity records. Zero orphan foreign keys exist across core entities (batches, products, storage zones, facilities, vehicles, shipments, sensor events, and BRPE assessments). Exactly two checks did not achieve a 100% pass rate, neither of which represents an orphan foreign key in core transactional records:
  1. **`FK-07` (`0.0%` match, `10,000 / 10,000` unmatched):** Inter-device namespace check between `Master_Observations.device_id` (`12` stationary facility telemetry gateway IDs: `DEV-TEL-01` to `DEV-TEL-12`) and `Sensor_Events.device_id` (`183` event logger serials: `DEV-LOGGER-01-0001` to `DEV-LOGGER-12-0018`). This is an expected exception (`C. Valid / Expected Exception`, `FIND-11`), representing two separate device tiers (stationary facility telemetry vs. trip/incident loggers), not an actual relational foreign key.
  2. **`FK-09` (`81.25%` match, `3 / 16` unmatched):** Semantic domain filter checking `Products.manufacturer_id` against `Facilities` filtered by `location_type == 'manufacturer'`. 13/16 products resolve to manufacturer facilities (`location_id` `1..4`), while 3 products (`product_id = 14` with `manufacturer_id = 7`, and `product_id = 12, 13` with `manufacturer_id = 8`) resolve to `hub` facilities (`GMSD Mumbai Depot` and `GMSD Kolkata Central`), and manufacturer facility `5` (`Biocon Biologics Park`) is unreferenced. In contrast, the raw set-inclusion check `FK-08` against all `Facilities.location_id` (`1..50`) achieves 100% (16/16). This reflects an entity omission / documentation inconsistency (`B. Potential Integrity Issue / D. Documentation Inconsistency`, `FIND-01`), because the V3 workbook omitted the dedicated 8-row `Manufacturers` table present in the project architecture reports.
- **100% Denormalized & Cached Attribute Consistency:** All `18` denormalized batch, product, facility, MKT, CPIS, and ERSL columns in `Master_Observations` (`10,000` rows), cached dashboard scores in `Batches` (`500` rows), product activation energies in `MKT_Results` (`500` rows), and parent-child vial quantity conservation (`parent.quantity_initial - parent.quantity_current == sum(child.quantity_initial)` across all `500` batches) match `100.0%` (`0` discrepancies).
- **100% Excursion Flag & Physical Threshold Consistency:** Across all `10,000` rows of `Master_Observations`, every individual excursion flag (`temp_excursion`: `462` True; `humidity_excursion`: `912` True; `light_excursion`: `378` True; `mechanical_excursion`: `217` True) matches its product threshold `10,000 / 10,000`, and `in_excursion` (`912` True) matches the documented 4-flag disjunction `temp_exc OR humidity_exc OR light_exc OR mechanical_exc` in `10,000 / 10,000` rows (`0` violations).

### Summary of Checks Performed and Classification Breakdown
Across the audit, **`112` programmatic integrity checks** were executed and synthesized into **`14` master findings** (`FIND-01` through `FIND-14` in [01_integrity_findings_catalogue.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/01_integrity_findings_catalogue.csv)):
- **`54` Referential & Composite Foreign-Key Checks** ([02_referential_and_identifier_integrity.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/02_referential_and_identifier_integrity.csv))
- **`34` Primary, Alternate, & Composite Candidate Key Checks** ([03_candidate_key_uniqueness.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/03_candidate_key_uniqueness.csv))
- **`10` Temporal & Reference-Date Checks** ([06_temporal_and_reference_date_audit.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/06_temporal_and_reference_date_audit.csv))
- **`14` Column Nullability & Exception Checks** ([08_null_and_exception_audit.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/08_null_and_exception_audit.csv))

| Classification Category | Master Findings Count | Finding IDs & Summary |
| :--- | :---: | :--- |
| **A. Confirmed Integrity Violation** | **1** (`2` sub-checks: `TEMP-08`, `TEMP-09`) | **`FIND-08`**: Pre-manufacturing exposure timestamps in `BRPE_Results` (`941 / 6,448` rows: `819/819` `co_located`, `119/119` `path_length=2` `split_child`, and `3/4,996` `direct` rows have `exposure_start < assessed_batch.manufactured_date`) and `BRPE_Synthetic_Evidence` (`1,252 / 1,638` occupancy rows have `occupancy_start < batch.manufactured_date`). |
| **B. Potential Integrity Issue** *(including hybrid B/D items)* | **3** | **`FIND-01`** (Obs 1: `Products.manufacturer_id` `{7, 8}` resolve to `hub` facilities in `Facilities`, while manufacturer facility `5` is unused and no `Manufacturers` sheet exists); **`FIND-02`** (Obs 2: `7` `Sensor_Events`, `235` `BRPE_Results`, and `3` `CPIS_Results` occur in July 2024 after the `2024-06-30` reference date); **`FIND-09`** (`37 / 570` subsequent shipment legs for the same batch have overlapping transit windows, and all `1,000` shipments originate at `Batches.current_location`). |
| **C. Valid / Expected Exception** | **6** | **`FIND-04`** (Obs 4: `250` root batches observed in `Master_Observations` vs. `250` unobserved batches with `MKT_Results.mkt_status = 'INSUFFICIENT_DATA'`); **`FIND-05`** (Obs 5: `10,000/10,000` excursion flag compliance with nested generator subsets); **`FIND-07`** (Obs 7: `50` split-child batches referencing `46` root parents with `100%` attribute inheritance and vial quantity conservation); **`FIND-10`** (role-dependent `(facility_id, storage_zone_id)` pairing in `BRPE_Results`); **`FIND-11`** (separate device ID namespaces in `Master_Observations` vs. `Sensor_Events`); **`FIND-12`** (`100%` denormalized/cached attribute agreement and `10` conditional substantive null columns). |
| **D. Documentation Inconsistency** *(pure D items, plus hybrid B/D & C/D)* | **3** *(+3 hybrid)* | **`FIND-03`** (Obs 3: mixed `datetime` vs. `str` cell serialization in `BRPE_Results.exposure_start` / `exposure_end`, though `100%` parseable and semantically consistent); **`FIND-06`** (Obs 6: undocumented slot-coverage rule `duration_hours = 40 × 3.0 = 120` h vs. `39 × 3.0 = 117.0` h elapsed timestamp span); **`FIND-13`** (`14` `Data_Dictionary` metadata errors in `Key_Type` and self-metadata `Nullable=NO` flags). |
| **E. Unverifiable Rule** | **1** | **`FIND-14`**: External MongoDB document resolution (`1,000` `Shipments.mongo_gps_ref` and `183` `Sensor_Events.mongo_raw_ref` 24-hex ObjectIds), live database RBAC/triggers, and exact `ERSL_Results.penalty_days` formula coefficients. |

---

## 7.2 Audit Scope and Methodology

### 1. Dataset and Worksheets Covered
All `19` worksheets (`21,547` rows, `220` columns) of [FROSTGUARD_Master_FINAL_v3 (1).xlsx](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3%20(1).xlsx) were audited programmatically in [03_logical_relational_integrity_audit.ipynb](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/notebooks/03_logical_relational_integrity_audit.ipynb):
- **13 Substantive Entity, Operational, Sensor, & Result Worksheets (`191` columns, `21,276` rows):** `Master_Observations` (`10,000×36`), `Products` (`16×11`), `CPIS_Weight_Config` (`16×12`), `Batches` (`500×14`), `Facilities` (`50×9`), `Storage_Zones` (`102×7`), `Vehicles` (`50×9`), `Shipments` (`1,000×11`), `Sensor_Events` (`183×12`), `CPIS_Results` (`500×14`), `ERSL_Results` (`500×9`), `MKT_Results` (`500×10`), and `BRPE_Results` (`6,448×26`).
- **1 Synthetic Supporting Evidence Worksheet (`11` columns, `1,638` rows):** `BRPE_Synthetic_Evidence` (`1,638×11`). *(Note: Included within the 191 substantive/evidence columns documented in `Data_Dictionary`.)*
- **5 Metadata & Documentation Worksheets (`29` columns, `271` rows):** `Data_Dictionary` (`220×13`), `Data_Quality_Report` (`17×4`), `Provenance_Report` (`15×5`), `Change_Log` (`7×4`), and `Methodology_Notes` (`12×3`).

### 2. Distinction Between Documented Rules and Inferred Rules
Every rule evaluated in this audit is explicitly tagged by its rule basis:
1. **Explicitly Documented Rules:** Stated in `Data_Dictionary` (`Key_Type`, `Nullable`, `Valid_Range`, `Formula`, `Validation_Rule`), `Methodology_Notes` (rows 1–12), `Data_Quality_Report` (rows 1–17), or the project reference reports ([FROSTGUARD_brief_Technical_Summary_READABLE (1) (1).pdf](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/reports/FROSTGUARD_brief_Technical_Summary_READABLE%20(1)%20(1).pdf), [FROSTGUARD_Report_Part1.docx (1).PDF](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/reports/FROSTGUARD_Report_Part1.docx%20(1).PDF), [FROSTGUARD_Report_Part2.docx (1).PDF](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/reports/FROSTGUARD_Report_Part2.docx%20(1).PDF)).
2. **Empirically Justified / Domain Causal Rules:** Rules required by physical cold-chain causality or relational set theory (e.g., a batch cannot experience physical co-location exposure in a storage zone before its `manufactured_date`; a split-child batch's `parent_batch_id` must exist in `Batches.batch_id`).
3. **Inferred / Candidate Rules:** Rules that depend on an unresolved architectural or business interpretation (e.g., whether a `Shipment` row represents a partial consignment from a fixed base depot or a full-batch relocation; whether `2024-06-30` is a global event cutoff or strictly an ERSL snapshot anchor).

### 3. Severity Criteria
Where severity is assigned in the findings catalogue ([01_integrity_findings_catalogue.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/01_integrity_findings_catalogue.csv)), the following criteria are used:
- **High:** Directly impacts foreign-key target table design (`Products.manufacturer_id` target entity) or violates causal temporal ordering (`exposure_start < manufactured_date` in `941` BRPE rows) in a way that would cause SQL `FOREIGN KEY` or `CHECK` constraint failures if not explicitly addressed.
- **Medium:** Requires an explicit domain or temporal scoping rule during conceptual modelling (`7` post-`2024-06-30` sensor events; `37` overlapping multi-shipment transit windows).
- **Low:** Serialization formatting or metadata tagging issues (`datetime` vs. `str` in `BRPE_Results`; `duration_hours = 120` vs. `117.0` h documentation; `Data_Dictionary` `Key_Type` tags) that do not corrupt data semantics and are easily handled during ETL/schema documentation.
### 4. Execution History & Command Reconciliation
During interactive exploration and systematic audit execution across the task workspace, command execution history is formally reconciled as follows:
1. **Exploratory Commands with Non-Zero Exit Codes:** Early ad-hoc interactive Python evaluation encountered a `TypeError: can't compare offset-naive and offset-aware datetimes` when comparing timezone-aware ISO string timestamps (`+00:00` in `CPIS_Results.computed_at` and `BRPE_Results.assessed_at`) directly with tz-naive `2024-06-30` datetime objects. Additionally, initial shell/environment probe commands (such as probing missing database services or uninstalled global utilities outside the project environment) returned non-zero exit codes (`code 1`).
2. **Successful Retries & Analytical Replacements:** The timezone mismatch was systematically resolved in Python by standardizing all timestamps to UTC and stripping timezone offsets (`pd.to_datetime(..., utc=True).dt.tz_localize(None)`), enabling clean, error-free temporal comparisons across all 21,547 rows. Environment probing was replaced by direct Python package and filesystem introspection. All preliminary checks were formalized into reproducible, parameterized cells within [03_logical_relational_integrity_audit.ipynb](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/notebooks/03_logical_relational_integrity_audit.ipynb).
3. **Completeness of Final Audit Checks:** Zero audit checks remain incomplete. All `112` planned checks across all `14` master findings (`FIND-01` through `FIND-14`) were fully executed and exported to `8` CSV files under `outputs/prompt_2b_logical_relational_integrity/`.
4. **Final Notebook Execution Status:** [03_logical_relational_integrity_audit.ipynb](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/notebooks/03_logical_relational_integrity_audit.ipynb) executed sequentially from start to finish without warnings, errors, or uncaught exceptions, producing embedded verification tables that match the exported CSVs.
5. **Supported Results vs. Unverified Properties:** All substantive findings, metrics, and tables in this report are backed by successfully executed code and exported artifacts. The only unverified items are classified under Category E (`FIND-14`), which explicitly isolates external MongoDB documents (`1,000` `mongo_gps_ref` and `183` `mongo_raw_ref`), live database triggers, and exact `ERSL_Results.penalty_days` formula constants that cannot exist within an offline static Excel workbook.

---

## 7.3 Seven-Observation Investigation

### Observation 1 — Manufacturer / Facility Identifier Consistency (`FIND-01`)

- **Original Observation:** `Products.manufacturer_id` contains `{1, 2, 3, 4, 7, 8}`, whereas `Facilities` contains only `5` rows with `location_type == 'manufacturer'` (`location_id` `1..5`), and `location_id` `7` and `8` are classified as `hub`. *(Note: This also corrects a preliminary Prompt 1 table note that had cursorily written `1..6` before Prompt 2A enumerated the exact distinct set `{1, 2, 3, 4, 7, 8}`.)*
- **Investigation Performed:**
  1. Inspected all `16` rows of `Products` (`product_id`, `name`, `product_type`, `manufacturer_id`), all `50` rows of `Facilities` (`location_id`, `name`, `location_type`), and `Data_Dictionary` row 38 (`Products.manufacturer_id`).
  2. Joined `Products.manufacturer_id` to `Facilities.location_id` and cross-checked real-world Indian pharmaceutical product authorship (`Insugen-R`, `Basalog`, `Oxytocin`) against the facility names in `Facilities` and the target DDL in [FROSTGUARD_Report_Part2.docx (1).PDF](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/reports/FROSTGUARD_Report_Part2.docx%20(1).PDF).
  3. Checked whether `Shipments.origin_location` or `Master_Observations.location_id` restricts products to their `Products.manufacturer_id`.
- **Evidence & Results (`16` records checked):**

| `product_id` | Product Name | `product_type` | `Products.manufacturer_id` | Matched `Facilities.location_id` | `Facilities.name` | `Facilities.location_type` | Alignment Status |
| :---: | :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| `1, 3, 4, 5, 6, 7, 10, 15` (`8` rows) | BCG, HepB, Pentavalent, MR, Rotasiil, Rabivax-S, Covishield, TT | `vaccine` | **`1`** | `1` | `SII Hadapsar Plant` | `manufacturer` | **Pass (`manufacturer`)** |
| `8, 9, 16` (`3` rows) | Typbar, Covaxin, JENVAC | `vaccine` | **`2`** | `2` | `Bharat Biotech Genome Valley` | `manufacturer` | **Pass (`manufacturer`)** |
| `11` (`1` row) | Corbevax (Protein Subunit) | `vaccine` | **`3`** | `3` | `Biological E Gaganpahad Plant` | `manufacturer` | **Pass (`manufacturer`)** |
| `2` (`1` row) | bOPV (Oral Polio Vaccine) | `vaccine` | **`4`** | `4` | `Sanofi Bio-Park Verna` | `manufacturer` | **Pass (`manufacturer`)** |
| *(None in `Products`)* | *(Unreferenced in `Products.manufacturer_id`)* | — | *(5 unused)* | `5` | `Biocon Biologics Park` | `manufacturer` | **Unreferenced in `Products`** |
| `14` (`1` row) | Oxytocin Injection | `medicine` | **`7`** | `7` | `GMSD Mumbai Depot` | **`hub`** | **Type Mismatch (`hub`)** |
| `12, 13` (`2` rows) | Human Insulin Regular (Insugen-R), Insulin Glargine (Basalog) | `biologic` | **`8`** | `8` | `GMSD Kolkata Central` | **`hub`** | **Type Mismatch (`hub`)** |

  - **Key Empirical Findings:**
    1. **Raw ID Set Inclusion (`FK-08`):** `16 / 16` (`100.0%`) of `Products.manufacturer_id` values (`6` distinct IDs: `{1, 2, 3, 4, 7, 8}`) exist in `Facilities.location_id` (`1..50`) and fall inside `Data_Dictionary` row 38 `Valid_Range = [1, 8]`.
    2. **Manufacturer Facility Type Check (`FK-09`):** Only **`13 / 16` (`81.25%`)** of `Products` rows (`4 / 6` distinct `manufacturer_id` values: `{1, 2, 3, 4}`) resolve to a `Facilities` row with `location_type == 'manufacturer'`. The remaining **`3 / 16` (`18.75%`)** rows (`product_id = 12, 13, 14` with `manufacturer_id` `7` and `8`) resolve in `Facilities` to `GMSD Mumbai Depot` (`location_id = 7`, `location_type = 'hub'`) and `GMSD Kolkata Central` (`location_id = 8`, `location_type = 'hub'`).
    3. **Domain & Architectural Root Cause:** In [FROSTGUARD_Report_Part1.docx (1).PDF](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/reports/FROSTGUARD_Report_Part1.docx%20(1).PDF) and [FROSTGUARD_Report_Part2.docx (1).PDF](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/reports/FROSTGUARD_Report_Part2.docx%20(1).PDF), `products.manufacturer_id` is designed to reference a separate **`manufacturers`** table (containing 8 pharmaceutical manufacturers, `manufacturer_id` `1..8`), rather than `locations` (`Facilities`, which has `5` manufacturing plants `location_id` `1..5`, where `location_id = 5` is `Biocon Biologics Park`—the real-world manufacturer of `Insugen-R` and `Basalog`). Because the V3 Excel workbook omits a `Manufacturers` worksheet, joining `Products.manufacturer_id` directly to `Facilities.location_id` collides with `location_id` `7` and `8` (`hub` depots) and leaves `location_id = 5` (`Biocon Biologics Park`) unused in `Products`.
    4. **Operational Independence in `Batches`, `Shipments`, and `Master_Observations`:** Across `Batches`, `Shipments`, and `Master_Observations`, `location_id = 5` (`Biocon Biologics Park`) **is** actively used (e.g., `800` sensor observations in `Master_Observations`, `20` batches in `Batches.current_location`, and `74` shipments in `Shipments.origin_location`), and batches of any product can be stored at or shipped from any of the `5` manufacturer facilities.
- **Classification:** **B. Potential Integrity Issue / D. Documentation Inconsistency** (`FIND-01`, High Severity for relational FK design).
- **Conclusion & Remaining Uncertainty:** `Products.manufacturer_id` (`{1, 2, 3, 4, 7, 8}`) reflects an 8-manufacturer ID domain (`Valid_Range = [1, 8]`) whose dedicated `Manufacturers` table was not exported as a worksheet in the V3 workbook. Whether downstream relational modelling (`TASK-003`) should create the dedicated 8-row `manufacturers` table or map `Products.manufacturer_id` to `Facilities.location_id` (`1..5`) is an explicit design decision reserved for `TASK-003`.

---

### Observation 2 — Events Beyond the Historical Reference Date (`2024-06-30`) (`FIND-02`)

- **Original Observation:** The dataset documents a historical reference date of `2024-06-30`, but `Sensor_Events.detected_at` and `BRPE_Results.exposure_start` reach `2024-07-14 08:00:00` (`resolved_at` / `exposure_end` reaching `2024-07-14 08:26:00`).
- **Investigation Performed:**
  1. Audited every temporal column across all 19 worksheets against `2024-06-30 00:00:00` and `2024-06-30 23:59:59`.
  2. Checked `Methodology_Notes` rows 4–5 and `Data_Quality_Report` row 16 for the documented scope of `2024-06-30`.
  3. Traced all post-`2024-06-30` records across `Sensor_Events`, `BRPE_Results`, `BRPE_Synthetic_Evidence`, `CPIS_Results`, and `ERSL_Results`.
- **Evidence & Results:**
  1. **Documented Scope of `2024-06-30`:**
     - `Methodology_Notes` row 4 (`Topic = 'ERSL assessment date'`): *"2024-06-30 historical assessment snapshot. ERSL and historical batch status are evaluated as of this date, not as of the current date."*
     - `Methodology_Notes` row 5 (`Topic = 'Batch status'`): *"batch_status is the status at the explicit reference date stored in the corresponding date column."*
  2. **Worksheets Strictly Bounded On or Before `2024-06-30` (`0` post-reference operational records):**
     - `Batches.manufactured_date` (`500` rows): `2024-01-01` to `2024-04-30` (`0` rows `> 2024-06-30`).
     - `Master_Observations.timestamp` (`10,000` rows): `2024-01-03 00:00:00` to `2024-05-06 21:00:00` (`0` rows `> 2024-06-30`).
     - `Vehicles.last_calibration` (`50` rows): `2024-01-01` to `2024-04-28` (`0` rows `> 2024-06-30`).
     - `BRPE_Synthetic_Evidence.occupancy_start` / `occupancy_end` (`1,638` rows): `2024-01-25 04:00:00` to `2024-04-25 02:43:00` (`0` rows `> 2024-06-30`).
     - `Shipments.departed_at` / `arrived_at` (`1,000` rows): `2024-01-09 17:00:00` to `2024-06-28 23:00:00` (`0` rows `> 2024-06-30`).
     - Reference date anchor columns (`Master_Observations.batch_status_reference_date`, `Batches.batch_status_as_of_date`, `ERSL_Results.assessment_date`): identically `2024-06-30` across all rows.
  3. **Records Extending Into July 2024 (`2024-07-01` to `2024-07-14`):**
     - **`Sensor_Events` (`7 / 183` rows = `3.83%`):** Exactly `7` events occur after `2024-06-30`:
       - `event_id = 96` (`2024-07-01 11:00` to `14:26`, `thermal_breach`, `critical`, `location_id=42, zone_id=94`)
       - `event_id = 84` (`2024-07-05 19:00` to `19:47`, `thermal_breach`, `high`, `location_id=6, zone_id=16`)
       - `event_id = 31` (`2024-07-06 19:00` to `20:50`, `light_breach`, `medium`, `location_id=1, zone_id=1`)
       - `event_id = 154` (`2024-07-07 07:00` to `08:39`, `spike_anomaly`, `medium`, `location_id=2, zone_id=4`)
       - `event_id = 3` (`2024-07-10 20:00` to `20:26`, `thermal_breach`, `medium`, `location_id=4, zone_id=10`)
       - `event_id = 153` (`2024-07-14 06:00` to `06:49`, `spike_anomaly`, `critical`, `location_id=2, zone_id=4`)
       - `event_id = 22` (`2024-07-14 08:00` to `08:26`, `thermal_breach`, `medium`, `location_id=1, zone_id=1`)
     - **`BRPE_Results` (`235 / 6,448` rows = `3.64%`):** All `235` post-`2024-06-30` BRPE rows (`215` `direct` + `20` `split_child`; `0` `co_located`) are directly triggered by those exact `7` July `Sensor_Events` (`event_id = 3`: `52` rows; `153`: `44` rows; `154`: `44` rows; `84`: `36` rows; `22`: `29` rows; `31`: `29` rows; `96`: `1` row), affecting `162` distinct `assessed_batch_id` values.
     - **`CPIS_Results` & `ERSL_Results` Cross-Linkage (`3 / 80` event-linked batches):** Three batches in `CPIS_Results` reference a July 2024 event in `triggered_by_event`:
       - `cpis_id = 24` (`BATCH-HEP-202404-0024`, `triggered_by_event = 3` on `2024-07-10`, `ERSL_Results.assessment_date = 2024-06-30`, `incident_count = 3`, `penalty_days = 46`)
       - `cpis_id = 314` (`BATCH-HEP-202404-0314`, `triggered_by_event = 154` on `2024-07-07`, `ERSL_Results.assessment_date = 2024-06-30`, `incident_count = 2`, `penalty_days = 76`)
       - `cpis_id = 421` (`BATCH-HUM-202404-0421`, `triggered_by_event = 31` on `2024-07-06`, `ERSL_Results.assessment_date = 2024-06-30`, `incident_count = 3`, `penalty_days = 88`)
  4. **Pipeline Execution Timestamps (`2026-11-02`):** `CPIS_Results.computed_at` (`500` rows) and `BRPE_Results.assessed_at` (`6,448` rows) record `2026-11-02T15:48:52...+00:00`, which is the V2/V3 synthetic dataset generation execution timestamp (matching `Change_Log.Date = 2026-11-02`).
- **Classification:** **B. Potential Integrity Issue / D. Documentation Inconsistency** (`FIND-02`, Medium Severity).
- **Conclusion & Remaining Uncertainty:** While `Methodology_Notes` row 4 defines `2024-06-30` specifically as the calendar anchor for `ERSL_Results.original_remaining_days = (expiry_date - '2024-06-30').days` (`500 / 500` exact match), `3` batches evaluated in `CPIS_Results` / `ERSL_Results` as of `2024-06-30` reference `triggered_by_event` IDs (`3, 31, 154`) whose `detected_at` timestamps fall 6 to 10 days *after* `2024-06-30`.

---

### Observation 3 — Mixed Timestamp Representations in `BRPE_Results` (`FIND-03`)

- **Original Observation:** `BRPE_Results.exposure_start` and `exposure_end` contain native Excel/Python `datetime` objects for `co_located` rows (`819` rows) and ISO-like strings for `direct` (`4,996` rows) and `split_child` (`633` rows) rows.
- **Investigation Performed:**
  1. Inspected the exact Python/Excel value types of `exposure_start`, `exposure_end`, and `assessed_at` across all `6,448` rows of `BRPE_Results` partitioned by `relationship_type`.
  2. Tested parseability (`pd.to_datetime`), timezone awareness, precision, and exact arithmetic agreement between `(exposure_end - exposure_start)` and `exposure_overlap_min`, as well as agreement with `Sensor_Events.detected_at`/`resolved_at` and `BRPE_Synthetic_Evidence.occupancy_start`/`occupancy_end`.
- **Evidence & Results (`6,448` records checked):**
  1. **Exact Cell Type Partition (`exposure_start` and `exposure_end`):**
     - `direct` (`4,996` rows) and `split_child` (`633` rows) = **`5,629` rows (`87.30%`)** stored as ISO-like strings with millisecond precision (`'2024-05-24 07:00:00.000'`), matching the string format of `Sensor_Events.detected_at` and `resolved_at`.
     - `co_located` = **`819` rows (`12.70%`)** stored as native Excel/Python `datetime.datetime` objects (`datetime.datetime(2024, 2, 7, 22, 0)`), written when the V3 patch script (`Change_Log` row 7) recalculated the `819` co-location overlap intervals from `BRPE_Synthetic_Evidence` (whose `occupancy_start` and `occupancy_end` are also native Excel `datetime` cells).
  2. **Semantic Equivalence & Arithmetic Verification:**
     - **Unparseable or Malformed Values:** **`0 / 6,448` (`0.0%`)** in both `exposure_start` and `exposure_end`.
     - **Duration Consistency:** Across all `5,815` rows with non-null `exposure_overlap_min` (`4,996` `direct` + `819` `co_located`), `(exposure_end - exposure_start)` in minutes equals `exposure_overlap_min` in **`5,815 / 5,815` (`100.0%`)** of rows (`max abs diff = 0.0`).
     - **Co-location Overlap Formula Agreement (`Methodology_Notes` row 10):** Across all `819` `co_located` rows, `exposure_start == max(event.detected_at, origin.occupancy_start, assessed.occupancy_start)` and `exposure_end == min(event.resolved_at, origin.occupancy_end, assessed.occupancy_end)` hold in **`819 / 819` (`100.0%`)** of rows (and because the synthetic occupancy windows in `BRPE_Synthetic_Evidence` are bounded to equal the event window, `exposure_start == event.detected_at` and `exposure_end == event.resolved_at` across all `6,448 / 6,448` rows of `BRPE_Results`).
  3. **Processing & Database Import Impact:**
     - Direct Python comparison or sorting on the raw unparsed `object` column (`datetime.datetime` vs. `str`) raises `TypeError: '<' not supported between instances of 'str' and 'datetime.datetime'`. Once parsed via `pd.to_datetime()` or ingested into a SQL `DATETIME`/`TIMESTAMP` column, the values are 100% homogeneous and semantically equivalent.
- **Classification:** **D. Documentation Inconsistency** (Serialization inconsistency between V2 string export and V3 `datetime` update; `Data_Dictionary` rows 168–169 document `Data_Type = str`; `FIND-03`, Low Severity).
- **Conclusion & Remaining Uncertainty:** No semantic corruption exists. Do not modify the Excel workbook; normalize the column to a standard datetime type during ETL/database loading.

---

### Observation 4 — Root-Only Sensor Observation Coverage (`FIND-04`)

- **Original Observation:** `Master_Observations` contains sensor readings for `250` 21-character root batches (`40` readings each = `10,000` rows) and `0` 31-character split-child batches.
- **Investigation Performed:**
  1. Audited the `500` batches in `Batches` (`450` 21-char root batches with `parent_batch_id = NULL`; `50` 31-char split-child batches with `parent_batch_id != NULL`).
  2. Cross-tabulated batch presence across `Master_Observations`, `MKT_Results`, `CPIS_Results`, `ERSL_Results`, `Shipments`, `BRPE_Results`, and `BRPE_Synthetic_Evidence` (saved to [04_cross_sheet_batch_coverage.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/04_cross_sheet_batch_coverage.csv)).
  3. Checked `Data_Quality_Report` row 6 and `Methodology_Notes` row 6 for explicit documentation of the 250-batch sensor telemetry coverage.
- **Evidence & Results (`500` batches checked):**
  1. **Exact Population Partition of the 500 Batches:**
     - **Observed Root Batches (`250` batches = `50.0%` of all batches, `55.56%` of the 450 root batches):** Comprise `28` of the `46` parent root batches (`60.87%`) and `222` of the `404` non-parent root batches (`54.95%`). Every one of these `250` batches has **exactly `40` readings** in `Master_Observations` (`10,000` rows total) and **`mkt_status == 'VALID'`** in `MKT_Results` (`reading_count = 40`, `duration_hours = 120`, non-null `mkt_celsius`, `mkt_kelvin`, `arithmetic_mean_c`).
     - **Unobserved Root Batches (`200` batches = `40.0%` of all batches, `44.44%` of the 450 root batches):** Comprise `18` of the `46` parent root batches and `182` of the `404` non-parent root batches. These `200` root batches have `0` rows in `Master_Observations` and **`mkt_status == 'INSUFFICIENT_DATA'`** in `MKT_Results` (`reading_count = 0`, `duration_hours = 0`, null `mkt_celsius`).
     - **Unobserved Split-Child Batches (`50` batches = `10.0%` of all batches, `100.0%` of the 50 child batches):** All `50` split-child batches have `0` rows in `Master_Observations` and **`mkt_status == 'INSUFFICIENT_DATA'`** in `MKT_Results` (`reading_count = 0`, `duration_hours = 0`).
  2. **Explicit Documentation in Workbook Metadata:**
     - `Data_Quality_Report` row 6 (`Metric = 'MKT Arrhenius Compliance'`): *"250 VALID time-series calculations; 250 INSUFFICIENT_DATA | Valid time-series only; activation energy illustrative | PASS - WITH ASSUMPTIONS"*.
     - `Methodology_Notes` row 6 (`Topic = 'MKT'`): *"Arrhenius-based prototype calculation using configured activation-energy values and available time series... insufficient time series remains unavailable."*
     - Because `0` split-child batches appear in `Master_Observations`, `Master_Observations.parent_batch_id` is `100%` null (`10,000 / 10,000` rows), which matches `Data_Dictionary` row 3 (`Nullable = YES`).
  3. **Effect on Derived Results (`CPIS_Results`, `ERSL_Results`, `BRPE_Results`):**
     - Whereas `MKT_Results` requires the 40-reading `Master_Observations` time series (`250` `VALID` vs. `250` `INSUFFICIENT_DATA`), `CPIS_Results` (`500` rows), `ERSL_Results` (`500` rows), and `BRPE_Results` (`500` distinct `assessed_batch_id` rows) are populated for **all `500 / 500` batches** (because prototype CPIS and ERSL in the synthetic generator are driven by product weights, batch age as of `2024-06-30`, and discrete `Sensor_Events` / `BRPE_Results` rather than the `Master_Observations` continuous telemetry sheet).
- **Classification:** **C. Valid / Expected Exception** (`FIND-04`, Info Severity).
- **Conclusion & Remaining Uncertainty:** The 250-observed vs. 250-unobserved batch partition is an intentional, explicitly documented design feature of the V3 dataset that demonstrates both `VALID` and `INSUFFICIENT_DATA` MKT handling.

---

### Observation 5 — Logical Relationships Between Excursion Flags (`FIND-05`)

- **Original Observation:** Prompt 2A observed equal marginal counts in `Master_Observations` for `humidity_excursion == True` (`912` rows) and `in_excursion == True` (`912` rows), alongside `temp_excursion == True` (`462` rows; noted as `444` in the Prompt 2B background text, verified below as `462`).
- **Investigation Performed:**
  1. Checked for nulls or non-Boolean values across all `5` excursion flag columns in `Master_Observations` (`temp_excursion`, `humidity_excursion`, `light_excursion`, `mechanical_excursion`, `in_excursion`).
  2. Verified every row's `4` individual physical excursion flags against the physical readings (`temperature_c`, `humidity_pct`, `light_lux`, `shock_g`) and product limits in `Products` (`temp_min_celsius`, `temp_max_celsius`, `humidity_max_pct`, `light_max_lux`, `vibration_max_g`).
  3. Computed the complete joint truth-table distribution across all `10,000` rows (saved to [05_excursion_flag_cross_tabulation.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/05_excursion_flag_cross_tabulation.csv)) and evaluated `in_excursion` against both `temp_excursion OR humidity_excursion` and the documented 4-flag disjunction `temp_exc OR humidity_exc OR light_exc OR mechanical_exc` (`Data_Dictionary` row 30).
- **Evidence & Results (`10,000` records checked):**
  1. **Data Types, Nulls, & Marginal Counts (`10,000` rows):**
     - All `5` columns are strict `bool` with **`0` nulls** and **`0` non-Boolean values**.
     - Exact verified marginal `True` counts:
       - `temp_excursion == True`: **`462` rows (`4.62%`)** (`False`: `9,538` rows) *(Note: reconciles the `444` figure cited in the prompt background text with the actual workbook count of `462`.)*
       - `humidity_excursion == True`: **`912` rows (`9.12%`)** (`False`: `9,088` rows)
       - `light_excursion == True`: **`378` rows (`3.78%`)** (`False`: `9,622` rows)
       - `mechanical_excursion == True`: **`217` rows (`2.17%`)** (`False`: `9,783` rows)
       - `in_excursion == True`: **`912` rows (`9.12%`)** (`False`: `9,088` rows)
  2. **100% Physical Threshold Agreement (`10,000 / 10,000` rows each):**
     - `temp_excursion == ((temperature_c < temp_min_limit) | (temperature_c > temp_max_limit))`: **`10,000 / 10,000` (`100.0%` match, `0` violations)**.
     - `humidity_excursion == (humidity_pct > Products.humidity_max_pct)`: **`10,000 / 10,000` (`100.0%` match, `0` violations)**.
     - `light_excursion == (light_lux > Products.light_max_lux)`: **`10,000 / 10,000` (`100.0%` match, `0` violations)**.
     - `mechanical_excursion == (shock_g > Products.vibration_max_g)`: **`10,000 / 10,000` (`100.0%` match, `0` violations)**.
  3. **Complete 5-Flag Row-by-Row Cross-Tabulation (`10,000` rows):**

| `temp_excursion` | `humidity_excursion` | `light_excursion` | `mechanical_excursion` | `in_excursion` | Row Count | `%` of `10,000` | Matches `temp OR hum`? | Matches 4-Flag `OR` (`Data_Dictionary` Row 30)? |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `False` | `False` | `False` | `False` | **`False`** | **`9,088`** | `90.88%` | **Yes (`100%`)** | **Yes (`100%`)** |
| `False` | `True` | `False` | `False` | **`True`** | **`450`** | `4.50%` | **Yes (`100%`)** | **Yes (`100%`)** |
| `True` | `True` | `False` | `False` | **`True`** | **`40`** | `0.40%` | **Yes (`100%`)** | **Yes (`100%`)** |
| `True` | `True` | `False` | `True` | **`True`** | **`44`** | `0.44%` | **Yes (`100%`)** | **Yes (`100%`)** |
| `True` | `True` | `True` | `False` | **`True`** | **`205`** | `2.05%` | **Yes (`100%`)** | **Yes (`100%`)** |
| `True` | `True` | `True` | `True` | **`True`** | **`173`** | `1.73%` | **Yes (`100%`)** | **Yes (`100%`)** |
| **Total** | — | — | — | — | **`10,000`** | **`100.00%`** | **`10,000 / 10,000` (`0` fails)** | **`10,000 / 10,000` (`0` fails)** |

  4. **Why `in_excursion` (`912`) and `humidity_excursion` (`912`) Are Row-by-Row Identical (`10,000 / 10,000`):**
     - The joint truth table proves that in the synthetic telemetry generator, physical excursions were generated in a **strictly nested hierarchy**:
       $$\text{mechanical\_excursion } (217) \subset \text{temp\_excursion } (462) \subset \text{humidity\_excursion } (912) = \text{in\_excursion } (912)$$
       $$\text{light\_excursion } (378) \subset \text{temp\_excursion } (462) \subset \text{humidity\_excursion } (912) = \text{in\_excursion } (912)$$
     - Specifically, `450` rows experience a standalone humidity breach (`temp=False, hum=True, light=False, mech=False`), while every single row with a temperature breach (`40 + 44 + 205 + 173 = 462` rows) simultaneously has a humidity breach (`hum=True`), and light (`205 + 173 = 378`) and mechanical (`44 + 173 = 217`) breaches occur exclusively within those `462` temperature+humidity breach rows.
     - Consequently:
       - `in_excursion == (temp_excursion OR humidity_excursion OR light_excursion OR mechanical_excursion)` holds in **`10,000 / 10,000` rows (`0` mismatches)**.
       - `in_excursion == (temp_excursion OR humidity_excursion)` holds in **`10,000 / 10,000` rows (`0` mismatches)**.
       - `temp_excursion`, `humidity_excursion`, `light_excursion`, and `mechanical_excursion` are each `100%` subsets of `in_excursion == True`.
- **Classification:** **C. Valid / Expected Exception** (`100%` logical and physical threshold compliance; `FIND-05`, Info Severity).
- **Conclusion & Remaining Uncertainty:** Zero logical violations exist in the excursion flags.

---

### Observation 6 — MKT Duration: `120` Hours vs. `117.0` Hours (`FIND-06`)

- **Original Observation:** Each of the `250` observed batches in `Master_Observations` has `40` readings at exact `3.0`-hour intervals (`39` consecutive intervals $\Rightarrow$ `39 × 3.0 = 117.0` hours first-to-last timestamp elapsed span), whereas `MKT_Results.duration_hours` records `120` for all `250` `VALID` batches (`40 × 3.0 = 120.0` hours slot coverage).
- **Investigation Performed:**
  1. Verified `reading_count`, `duration_hours`, and `mkt_status` across all `500` rows of `MKT_Results` and compared them against per-batch `Master_Observations` timestamp spans and daily slot counts.
  2. Checked `Data_Dictionary` rows 150–155, `Methodology_Notes` row 6, `Data_Quality_Report` row 6, and [FROSTGUARD_brief_Technical_Summary_READABLE (1) (1).pdf](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/reports/FROSTGUARD_brief_Technical_Summary_READABLE%20(1)%20(1).pdf) Section 8.
- **Evidence & Results (`500` batches checked):**
  1. **Empirically Verified Facts:**
     - Across all `250` batches with `mkt_status == 'VALID'`, `reading_count = 40` and `duration_hours = 120` (`250 / 250` rows, `0` exceptions).
     - Across all `250` batches with `mkt_status == 'INSUFFICIENT_DATA'`, `reading_count = 0` and `duration_hours = 0` (`250 / 250` rows, `0` exceptions).
     - In `Master_Observations`, all `250` observed batches have `40` readings spaced at exact `3.0`-hour steps (`00:00, 03:00, 06:00, 09:00, 12:00, 15:00, 18:00, 21:00` = `8` readings/day) across `5` consecutive calendar days (`age_days` `2, 3, 4, 5, 6`).
     - Therefore, for all `250 / 250` observed batches:
       - Point-to-point elapsed timestamp span: $(t_{40} - t_1) = 39 \times 3.0\text{ h} = 117.0\text{ h}$ (`4 days, 21 hours`).
       - Total 3-hour slot-coverage duration: $N \times \Delta t = 40 \times 3.0\text{ h} = 120.0\text{ h}$ (`5 calendar days × 24 hours/day`, where the final reading at `21:00` covers the 3-hour interval `[21:00, 24:00)`).
       - Across all `500` rows of `MKT_Results`, `duration_hours == reading_count * 3` holds in **`500 / 500` (`100.0%`)** of rows.
  2. **Explicitly Documented Definitions:**
     - `Data_Dictionary` row 153 (`MKT_Results.duration_hours`): `Description = 'Duration hours in MKT_Results entity'`, `Data_Type = 'float64'`, `Unit = 'hours'`, `Valid_Range = '[0.0, 120.0]'`, `Formula = NaN`.
     - `Data_Dictionary` row 150 (`MKT_Results.mkt_celsius`): `Formula = '(dH / R) / -ln(sum(exp(-dH / R*T_i) * dt_i) / sum(dt_i)) - 273.15'`. When every reading $i \in \{1,\dots,40\}$ is assigned an equal time-step weight $\Delta t_i = 3.0\text{ h}$, $\sum_{i=1}^{40} \Delta t_i = 40 \times 3.0 = 120.0\text{ h}$, and $\Delta t_i$ cancels between numerator and denominator in the Equal-Time-Step Haynes MKT formula ([FROSTGUARD_brief_Technical_Summary_READABLE (1) (1).pdf](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/reports/FROSTGUARD_brief_Technical_Summary_READABLE%20(1)%20(1).pdf) Section 8).
  3. **Inferences:**
     - `MKT_Results.duration_hours = 120` represents $\sum_{i=1}^{N} \Delta t_i = 40 \times 3.0 = 120\text{ hours}$ (the total monitoring window covered by $N = 40$ equal 3-hour sampling slots across 5 calendar days), rather than $(t_N - t_1) = 117.0\text{ hours}$.
  4. **Unresolved Ambiguities:**
     - Because `Data_Dictionary` row 153 leaves `Formula = NaN` for `duration_hours`, the slot-coverage formula `duration_hours = reading_count × 3.0` is not explicitly written in the metadata column.
- **Classification:** **D. Documentation Inconsistency** (Undocumented formula `duration_hours = reading_count × 3.0` in `Data_Dictionary` row 153; `100%` internally consistent across all `500` rows; `FIND-06`, Low Severity).
- **Conclusion & Remaining Uncertainty:** `duration_hours = 120` is `100%` consistent with the 40-slot ($\sum_{i=1}^{40} \Delta t_i = 120\text{ h}$) time-weighted MKT denominator; only the metadata description in `Data_Dictionary` requires clarification.

---

### Observation 7 — Split-Child Batch Sampling and Lineage (`FIND-07`)

- **Original Observation:** `Batches` contains `50` 31-character split-child batches referencing `46` parent batches; split-child batches do not appear in `Master_Observations` or `BRPE_Synthetic_Evidence`, and `BRPE_Results` contains `633` `split_child` rows.
- **Investigation Performed:**
  1. Audited every one of the `50` split-child batches (`rows 451..500` of `Batches`) against its referenced `parent_batch_id` (saved to [07_batch_lineage_and_split_child_audit.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/07_batch_lineage_and_split_child_audit.csv)).
  2. Checked ID formatting, tree depth (single-level vs. multi-level splitting), product/date inheritance (`product_id`, `manufactured_date`, `expiry_date`), vial quantity conservation (`quantity_initial` vs. `quantity_current`), and cross-sheet presence across all worksheets.
- **Evidence & Results (`500` batches and `6,448` BRPE rows checked):**
  1. **100% Parent Resolution & Tree Topology (`50` child batches, `46` parent batches):**
     - All `50 / 50` (`100.0%`) non-null `Batches.parent_batch_id` values resolve to existing 21-character root batches in `Batches.batch_id`.
     - **Zero Multi-Level Nesting:** `0 / 50` child batches are themselves parents (`parent_ids ∩ child_ids = ∅`); the lineage hierarchy is strictly a 2-level tree (Root Parent $\rightarrow$ Split Child).
     - **Parent Multiplicity:** Of the `46` parent root batches, **`42` parents have `1` split child** (`42` children) and **`4` parents have `2` split children** (`8` children: `BATCH-COV-202402-0148`, `BATCH-JAP-202401-0177`, `BATCH-MEA-202402-0395`, and `BATCH-PEN-202404-0295`), totaling $42 \times 1 + 4 \times 2 = 50$ split-child batches.
  2. **100% Identifier Pattern & Attribute Inheritance (`50 / 50` children):**
     - **Exact ID Rule:** Every split-child `batch_id` (`31` chars) equals `<parent_batch_id>-SPLIT-<451..500>` (`50 / 50` exact prefix match with its own `parent_batch_id`).
     - **Attribute Inheritance:** `50 / 50` (`100.0%`) split-child batches have `product_id == parent.product_id`, `manufactured_date == parent.manufactured_date`, and `expiry_date == parent.expiry_date`.
  3. **100% Vial Quantity Conservation Invariant (`500 / 500` batches):**
     - Across all `500` rows of `Batches`, the vial conservation law
       $$\text{quantity\_initial} - \text{quantity\_current} = \sum_{c \in \text{children}(b)} c.\text{quantity\_initial}$$
       holds in **`500 / 500` (`100.0%`)** of batches:
       - For all **`46 / 46` parent root batches**, `parent.quantity_initial - parent.quantity_current` equals the exact sum of `quantity_initial` of their split child(ren) (including the `4` parents with `2` children each!).
       - For all **`404 / 404` non-parent root batches** and all **`50 / 50` split-child batches** (`454` batches without children), `quantity_current == quantity_initial`.
  4. **Cross-Sheet Coverage of Split-Child Batches (`50` children):**
     - `CPIS_Results`, `ERSL_Results`, `MKT_Results`: **`50 / 50` (`100.0%`)** present (`MKT_Results.mkt_status = 'INSUFFICIENT_DATA'` for all `50`, matching their absence from `Master_Observations`).
     - `Shipments`: **`44 / 50` (`88.0%`)** split-child batches have shipment records (`86` shipment rows total), compared to `386 / 450` (`85.78%`) root batches (`914` shipment rows).
     - `BRPE_Results`: **`50 / 50` (`100.0%`)** split-child batches appear as `assessed_batch_id` across **`660` total rows**:
       - **`633` rows with `relationship_type == 'split_child'` (`rule_id = 'BRPE-SPL-03'`):** In all `633 / 633` rows, `origin_batch_id == parent_batch_id` (`46` distinct parents), `assessed_batch_id` is the split child (`50` distinct children), `exposure_overlap_min` is `NULL`, `source_facility_id` is the event facility, and `(dest_facility_id, storage_zone_id)` is the child batch's `(current_location, current_zone_id)`. These `633` rows subdivide into `514` rows with `path_length = 1` (`Event -> Parent -> Split Child`) and `119` rows with `path_length = 2` (`Event -> Co-located Batch -> Co-located Parent -> Split Child`).
       - **`27` rows with `relationship_type == 'direct'` (`rule_id = 'BRPE-DIR-01'`):** `11` split-child batches also experience direct exposure at their own `current_zone_id` (`origin_batch_id == assessed_batch_id`, with `parent_batch_id` populated to match `Batches.parent_batch_id`).
       - Across all `6,448` rows of `BRPE_Results`, `BRPE_Results.parent_batch_id == Batches.parent_batch_id` (for `assessed_batch_id`, including both `NULL` when `assessed_batch_id` is a root batch) holds in **`6,448 / 6,448` (`100.0%`)** of rows (`633 + 27 = 660` non-null rows; `5,788` null rows).
     - `BRPE_Synthetic_Evidence`: **`0 / 50` (`0.0%`)** split-child batches appear in `BRPE_Synthetic_Evidence` because all `819` `co_located` assessments (`1,638` evidence rows) involve root batches (`189` distinct root batches).
- **Classification:** **C. Valid / Expected Exception** (`100%` parent-child referential, attribute-inheritance, and vial-conservation integrity; `FIND-07`, Info Severity).
- **Conclusion & Remaining Uncertainty:** Batch lineage is `100%` internally consistent and satisfies exact vial quantity conservation across all `500` batches.

---

## 7.4 Systematic Integrity Audit Results

### 4.1 Identifier and Reference Integrity
All `46` single-column relationship candidates and `8` composite `(location_id, zone_id)` relationships (`54` total checks in [02_referential_and_identifier_integrity.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/02_referential_and_identifier_integrity.csv)) were evaluated programmatically:
- **Zero Orphan Foreign Keys (`52 / 54` checks pass at `100.0%`):** Every foreign key referencing `Products.product_id`, `CPIS_Weight_Config.weight_config_id`, `Batches.batch_id`, `Facilities.location_id`, `Storage_Zones.zone_id`, `Vehicles.vehicle_id`, `Shipments.shipment_id`, `Sensor_Events.event_id`, and `BRPE_Results.assessment_id` resolves `100.0%` with `0` unmatched rows.
- **Role-Dependent Composite `(facility_id, storage_zone_id)` Alignment in `BRPE_Results` (`FIND-10`):**
  - Across `Master_Observations` (`10,000`), `Batches` (`500`), `Shipments` origin (`1,000`) & destination (`1,000`), `Sensor_Events` (`183`), and `BRPE_Synthetic_Evidence` (`1,638`), `(location_id, zone_id)` matches `Storage_Zones(location_id, zone_id)` in **`100.0%`** of rows.
  - In `BRPE_Results` (`6,448` rows), `storage_zone_id` always equals `assessed_batch.current_zone_id` (`6,448 / 6,448`). Consequently:
    - For `direct` (`4,996` rows) and `co_located` (`819` rows), the exposure occurs in `source_facility_id == Sensor_Events.location_id`, so `(source_facility_id, storage_zone_id)` matches `Storage_Zones(location_id, zone_id)` in **`5,815 / 5,815` (`100.0%`)** of rows. (In the `1,488` `direct` rows where `shipment_id` is non-null, `dest_facility_id` records `Shipments.destination_loc`, whereas in the `3,508` non-shipment `direct` rows and `819` `co_located` rows, `dest_facility_id == source_facility_id`).
    - For `split_child` (`633` rows), `source_facility_id` records the parent/event facility (`Sensor_Events.location_id`), whereas `dest_facility_id` and `storage_zone_id` record the child batch's `(current_location, current_zone_id)`, matching `Storage_Zones(dest_facility_id, storage_zone_id)` in **`633 / 633` (`100.0%`)** of rows.
- **Disjoint Device Identifier Namespaces (`FIND-11`):**
  - `Master_Observations.device_id` (`12` distinct values: `DEV-TEL-02`..`DEV-KAR-13`, 1-to-1 with the `12` observed `location_id` values) and `Sensor_Events.device_id` (`183` distinct values: `DEV-LOGGER-<loc>-<0001..0183>`, 1-to-1 with `event_id` and embedding the 2-digit `location_id`) have `0` overlapping values (`FK-07`) and no `Devices` master worksheet exists in the workbook despite `Data_Dictionary` rows 19 and 110 marking `Key_Type = FK`.

### 4.2 Candidate-Key Candidates Empirical Uniqueness & Record Identity
34/34 tested candidate-key candidates passed empirical uniqueness and non-null checks across all 19 worksheets ([03_candidate_key_uniqueness.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/03_candidate_key_uniqueness.csv)). Formal key status, semantic validity, and minimality remain subject to downstream key analysis in TASK-005. The tested candidate-key candidates include:
- Single-column primary-key candidates on all 14 data/evidence sheets (`observation_id`, `product_id`, `weight_config_id`, `batch_id`, `location_id`, `zone_id`, `vehicle_id`, `shipment_id`, `event_id`, `cpis_id`, `assessment_id`, `synthetic_evidence_id`).
- Composite natural key candidates: `Master_Observations(batch_id, timestamp)` (`10,000` unique), `Storage_Zones(location_id, zone_label)` (`102` unique), `BRPE_Results(source_event_id, origin_batch_id, assessed_batch_id, relationship_type)` (`6,448` unique), `BRPE_Synthetic_Evidence(assessment_id, batch_role)` (`1,638` unique), and `Data_Dictionary(Worksheet, Column_Name)` (`220` unique).

### 4.3 Cross-Sheet Record Coverage
Cross-sheet population comparisons ([04_cross_sheet_batch_coverage.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/04_cross_sheet_batch_coverage.csv)) confirm:
- **1-to-1 Complete Product Coverage (`16 / 16` products):** All `16` products appear in `Products`, `CPIS_Weight_Config`, `Batches`, `Master_Observations`, `CPIS_Results`, and `MKT_Results`.
- **1-to-1 Complete Batch Result Coverage (`500 / 500` batches):** Every batch in `Batches` (`450` root + `50` split-child) has exactly `1` row in `CPIS_Results`, `1` row in `ERSL_Results`, `1` row in `MKT_Results`, and at least `1` row as `assessed_batch_id` in `BRPE_Results` (`500 / 500` distinct assessed batches).
- **1-to-2 Complete Co-Location Evidence Coverage (`819 / 819` assessments):** The `819` `co_located` rows in `BRPE_Results` match the `819` distinct `assessment_id` values in `BRPE_Synthetic_Evidence` (`1,638` rows = `819` `batch_role='origin'` + `819` `batch_role='assessed'`, across `47` distinct `source_event_id` values and `5` storage zones) `100.0%` (`0` orphan or missing evidence rows).

### 4.4 Cross-Column and Domain Integrity
- **`Data_Dictionary` `Valid_Range` Compliance:** `0 / 220` columns violate their documented numeric `[min, max]` range in `Data_Dictionary`.
- **Denormalized & Cached Attribute Equivalence (`FIND-12`):**
  - `Master_Observations` vs. `Batches` (`7` shared attributes), `Products` (`4` shared attributes), `Facilities` (`6` shared attributes), and `MKT_Results` (`mkt_celsius`): **`10,000 / 10,000` (`100.0%`) exact match** on every column.
  - `Batches.cpis_current == CPIS_Results.cpis_value` (`500 / 500`), `Batches.ersl_days == ERSL_Results.ersl_days` (`500 / 500`), and `BRPE_Results.cpis_at_assessment == CPIS_Results.cpis_value` (for `assessed_batch_id`, `6,448 / 6,448`).
  - `Products.mkt_activation_energy == MKT_Results.activation_energy_dh`: **`500 / 500` (`100.0%`) exact match** (`product_id = 1` is `83144` J/mol in both `Products` and `MKT_Results`; `product_id` `2..16` are `72000`–`92000` J/mol in both sheets, correcting an earlier preliminary note in Prompt 1).
  - `Batches.batch_status` vs. `CPIS_Results.cpis_tier`: Deterministic mapping (`intact` [`472`] and `monitor` [`17`] $\rightarrow$ `active` [`489`]; `assess` [`9`] $\rightarrow$ `assessed` [`9`]; `compromised` [`2`] $\rightarrow$ `quarantined` [`2`]).
  - `CPIS_Results.triggered_by_event.notna()` vs. `ERSL_Results.incident_count > 0`: **`500 / 500` (`100.0%`) exact match** (`80` batches with `triggered_by_event != NULL` and `incident_count in {1..4}`, `penalty_days > 0`; `420` batches with `triggered_by_event == NULL`, `incident_count == 0`, `penalty_days == 0`).
  - `ERSL_Results`: `original_remaining_days == (expiry_date - '2024-06-30').days` (`500 / 500`) and `ersl_days == max(0, original_remaining_days - penalty_days)` (`500 / 500`).
  - `MKT_Results`: For all `250` `VALID` rows, `|(mkt_kelvin - mkt_celsius) - 273.15| < 1e-6` (`250 / 250`) and `mkt_celsius >= arithmetic_mean_c` (`250 / 250`, satisfying Jensen's inequality for the convex Arrhenius exponential).
  - `BRPE_Results` Duplicate Columns: `source_event_id == origin_incident_id` (`6,448 / 6,448`) and `path_length == propagation_depth` (`6,448 / 6,448`).

### 4.5 Batch, Shipment, Event, and BRPE Temporal Integrity
Programmatic evaluation of `10` temporal rules ([06_temporal_and_reference_date_audit.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/06_temporal_and_reference_date_audit.csv)) revealed two significant findings in addition to Observation 2:
1. **Confirmed Violation — Pre-Manufacturing Exposure Timestamps in `BRPE_Results` (`941 / 6,448` rows = `14.59%`) and `BRPE_Synthetic_Evidence` (`1,252 / 1,638` rows = `76.43%`) (`FIND-08`):**
   - **Root Cause Discovery:** When the synthetic BRPE generator created assessments for a `Sensor_Event` occurring in a given `storage_zone_id` at timestamp `detected_at`:
     - Batches assigned to that `current_zone_id` whose `manufactured_date <= detected_at` were classified as **`direct` (`BRPE-DIR-01`, `4,996` rows)**—except for **`3` `direct` rows** (`assessment_id = 1484, 2328, 2827` on events `43, 69, 81`) where `detected_at` occurred on the prior afternoon/evening (1 to 8 hours before `00:00:00` of `manufactured_date`, e.g., `2024-04-13 20:00` vs. `manufactured_date = 2024-04-14`).
     - For **`co_located` (`BRPE-COL-02`, `819` rows)** across `47` events, the generator paired batches in the same `current_zone_id` whose `manufactured_date` was **after** `event.detected_at`! As a result, **`819 / 819` (`100.0%`)** of `co_located` rows in `BRPE_Results` have `exposure_start < assessed_batch.manufactured_date`, and **`433 / 819` (`52.87%`)** also have `exposure_start < origin_batch.manufactured_date` (corresponding to `819 + 433 = 1,252 / 1,638` rows in `BRPE_Synthetic_Evidence` where `occupancy_start < batch.manufactured_date`).
     - For **`split_child` (`BRPE-SPL-03`, `633` rows)**, all **`514 / 514` (`100.0%`)** rows at `path_length = 1` (propagated from a `direct` parent exposure) satisfy `exposure_start >= manufactured_date` (`0` violations), whereas all **`119 / 119` (`100.0%`)** rows at `path_length = 2` (propagated from a `co_located` parent exposure) inherit the pre-manufacturing `exposure_start` from the co-location event!
2. **Potential Issue — Multi-Shipment Static Origin & Overlapping Transit Windows (`FIND-09`):**
   - Within each individual row of `Shipments` (`1,000` rows), `departed_at < arrived_at` (`1,000 / 1,000`), `departed_at >= Batches.manufactured_date` (`1,000 / 1,000`), `arrived_at <= Batches.expiry_date` (`1,000 / 1,000`), and `origin_location != destination_loc` (`1,000 / 1,000`).
   - However, across all `1,000 / 1,000` shipment rows, `(Shipments.origin_location, Shipments.origin_zone_id)` is identically equal to `(Batches.current_location, Batches.current_zone_id)`. Consequently, for batches with multiple shipments (`570` subsequent legs across `430` shipped batches), `0 / 570` legs chain `prev.destination_loc -> next.origin_location`, `0 / 430` batches have `last.destination_loc == Batches.current_location`, and **`37 / 570` (`6.49%`)** subsequent shipment legs (across `37` distinct batches, e.g., `BATCH-BCG-202401-0336` shipments `745` and `420`) have `next.departed_at < prev.arrived_at` (simultaneous overlapping transit).

### 4.6 Null and Exception Integrity
Every one of the `14` columns containing null values across the entire 220-column workbook ([08_null_and_exception_audit.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/08_null_and_exception_audit.csv)) was audited:
- **All `10` Substantive Columns with Nulls Are Structurally or Conditionally Valid (`10 / 10` documented as `Nullable = YES` in `Data_Dictionary`):**
  1. `Master_Observations.parent_batch_id` (`10,000/10,000` null — root-only observation coverage).
  2. `Batches.parent_batch_id` (`450/500` null — `450` root batches vs. `50` split-child batches).
  3. `Batches.deleted_at` (`500/500` null — soft-delete timestamp; `0` deleted batches).
  4. `CPIS_Results.triggered_by_event` (`420/500` null — populated for the `80` batches with `ERSL_Results.incident_count > 0`).
  5. `MKT_Results.mkt_celsius` (`250/500` null — `250` `INSUFFICIENT_DATA` batches).
  6. `MKT_Results.mkt_kelvin` (`250/500` null — `250` `INSUFFICIENT_DATA` batches).
  7. `MKT_Results.arithmetic_mean_c` (`250/500` null — `250` `INSUFFICIENT_DATA` batches).
  8. `BRPE_Results.parent_batch_id` (`5,788/6,448` null — populated in the `660` rows where `assessed_batch_id` is a split-child batch).
  9. `BRPE_Results.shipment_id` (`4,960/6,448` null — populated in the `1,488` shipment-linked `direct` rows).
  10. `BRPE_Results.exposure_overlap_min` (`633/6,448` null — null in the `633` `split_child` lineage rows).
- **All `4` Metadata Columns with Nulls Have `Nullable = NO` in `Data_Dictionary` (`FIND-13`):** `Provenance_Report.Count` (`1/15` null), `Data_Dictionary.Unit` (`170/220` null), `Data_Dictionary.Formula` (`209/220` null), and `Data_Dictionary.Example_Value` (`18/220` null).

---

## 7.5 Integrity Findings Catalogue

The consolidated catalogue below summarizes all `14` master findings ([01_integrity_findings_catalogue.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2b_logical_relational_integrity/01_integrity_findings_catalogue.csv)):

| Finding ID | Category | Rule Tested | Tables / Columns | Records Checked | Violations | Classification | Severity | Representative Evidence | Recommendation |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :---: | :--- | :--- |
| **`FIND-01`** | Obs 1 / Identifier & Domain | `Products.manufacturer_id` resolves to a manufacturer-type facility or dedicated `Manufacturers` table | `Products.manufacturer_id` $\rightarrow$ `Facilities.location_id`, `location_type` | `16` | `3` (`18.75%`) | **B. Potential Issue / D. Doc Inconsistency** | **High** | `product_id=14` (`manufacturer_id=7` $\rightarrow$ `GMSD Mumbai Depot`, `hub`); `product_id=12,13` (`manufacturer_id=8` $\rightarrow$ `GMSD Kolkata Central`, `hub`); `location_id=5` (`Biocon Biologics Park`, `manufacturer`) unused in `Products`. | Decide in `TASK-003` (preprocessing) and `TASK-004` (conceptual modelling) whether to introduce the 8-row `manufacturers` table from Report Part 2 DDL or align `Products.manufacturer_id` with manufacturer facilities. |
| **`FIND-02`** | Obs 2 / Temporal Boundary | Operational events & assessments vs. `2024-06-30` historical reference date | `Sensor_Events.detected_at`, `BRPE_Results.exposure_start`, `CPIS_Results.triggered_by_event` | `183` events (`6,448` BRPE, `500` CPIS) | `7` events (`3.83%`); `235` BRPE; `3` CPIS | **B. Potential Issue / D. Doc Inconsistency** | **Medium** | `Sensor_Events` `event_id in {3, 22, 31, 84, 96, 153, 154}` occur `2024-07-01` to `2024-07-14 08:26`; referenced by `235` BRPE rows and `cpis_id in {24, 314, 421}`. | Clarify in schema documentation whether `2024-06-30` is strictly the ERSL calendar anchor or an operational cutoff. |
| **`FIND-03`** | Obs 3 / Serialization Type | Homogeneous cell representation in timestamp columns | `BRPE_Results.exposure_start`, `exposure_end` | `6,448` | `819` (`12.70%` type mix; `0` parse fails) | **D. Documentation Inconsistency** | **Low** | `5,629` `direct`+`split_child` rows are `str` (`'2024-05-24 07:00:00.000'`); `819` `co_located` rows are native `datetime`. `100%` parseable & duration-consistent. | Parse both cell types to uniform SQL `DATETIME`/`TIMESTAMP` during ETL ingestion. |
| **`FIND-04`** | Obs 4 / Record Coverage | Sensor telemetry coverage across root (`450`) and split-child (`50`) batches | `Master_Observations.batch_id`, `Batches.batch_id`, `MKT_Results.mkt_status` | `500` | `0` (`0.0%`) | **C. Valid / Expected Exception** | **Info** | `250` root batches (`28` parents + `222` non-parents) have `40` readings each & `mkt_status='VALID'`; `200` root + `50` child batches have `0` readings & `INSUFFICIENT_DATA`. | Model telemetry as optional per batch and preserve `VALID` vs. `INSUFFICIENT_DATA` status in MKT views. |
| **`FIND-05`** | Obs 5 / Cross-Column Logic | Excursion flags vs. product thresholds and `in_excursion` disjunction | `Master_Observations` (`5` excursion flags), `Products` thresholds | `10,000` | `0` (`0.0%`) | **C. Valid / Expected Exception** | **Info** | `10,000/10,000` match product thresholds (`temp=462, hum=912, light=378, mech=217, in_exc=912`) and `in_excursion == 4-flag OR` (`mech/light ⊂ temp ⊂ hum`). | Document the nested synthetic generator co-excursion hierarchy. |
| **`FIND-06`** | Obs 6 / Calculation Convention | `MKT_Results.duration_hours` (`120` h) vs. first-to-last timestamp span (`117.0` h) | `MKT_Results.duration_hours`, `reading_count`; `Master_Observations.timestamp` | `500` | `0` (`0.0%`) | **D. Documentation Inconsistency** | **Low** | `250` `VALID` batches have `reading_count=40`, `duration_hours=120` ($40 \times 3.0\text{ h/slot}$) vs. $39 \times 3.0 = 117.0\text{ h}$ point-to-point span; `Data_Dictionary` row 153 has `Formula=NaN`. | Document `duration_hours = reading_count × 3.0` (total slot coverage) in data dictionary metadata. |
| **`FIND-07`** | Obs 7 / Batch Lineage | Split-child parent resolution, attribute inheritance, and vial conservation | `Batches` (`50` children, `46` parents), `BRPE_Results` (`660` rows) | `500` | `0` (`0.0%`) | **C. Valid / Expected Exception** | **Info** | `50/50` children (`<parent>-SPLIT-<451..500>`) resolve to `46` root parents, inherit `product_id`/`mfg_date`/`exp_date`, and satisfy `parent_init - parent_curr == sum(child_init)` (`500/500`). | Enforce self-referencing FK `Batches.parent_batch_id -> Batches.batch_id` and quantity-split conservation in stored procedures. |
| **`FIND-08`** | Sec 4.5 / Temporal Causality | Exposure and co-location timestamps must occur on/after batch `manufactured_date` | `BRPE_Results.exposure_start`, `BRPE_Synthetic_Evidence.occupancy_start`, `Batches.manufactured_date` | `6,448` (`1,638` evidence) | `941` BRPE (`14.59%`); `1,252` evidence (`76.43%`) | **A. Confirmed Integrity Violation** | **High** | `819/819` `co_located` rows (`assessment_id 452..`), `119/119` `path_length=2` `split_child` rows (`assessment_id 478..`), and `3/4,996` `direct` rows (`assessment_id 1484, 2328, 2827`) have `exposure_start < assessed_batch.manufactured_date`. | Document synthetic co-location pairing artifact; design SQL triggers/constraints to validate new records without breaking historical synthetic loads. |
| **`FIND-09`** | Sec 4.5 / Shipment Trajectory | Multi-shipment trajectory continuity and non-overlapping transit windows per batch | `Shipments.batch_id`, `origin_location`, `destination_loc`, `departed_at`, `arrived_at` | `570` subsequent legs (`1,000` total) | `37` overlaps (`6.49%`); `570/570` static origin | **B. Potential Integrity Issue** | **Medium** | `1,000/1,000` shipments originate at `Batches.current_location`; `37` same-batch shipment pairs overlap in time (e.g., `BATCH-BCG-202401-0336` shipments `745` & `420`). | Clarify in `TASK-003` (preprocessing) and `TASK-004` (conceptual modelling) whether `Shipments` represents partial sub-batch consignments from a fixed base facility. |
| **`FIND-10`** | Sec 4.1 / Composite FK | `(facility_id, storage_zone_id)` alignment with `Storage_Zones(location_id, zone_id)` | `BRPE_Results.source_facility_id`, `dest_facility_id`, `storage_zone_id` | `6,448` | `0` (`0.0%` when role-partitioned) | **C. Valid / Expected Exception** | **Info** | `storage_zone_id == assessed_batch.current_zone_id` (`6,448/6,448`): pairs with `source_facility_id` in `5,815/5,815` `direct`+`co_located` rows and with `dest_facility_id` in `633/633` `split_child` rows. | Reference `storage_zone_id -> Storage_Zones.zone_id` in 3NF design rather than a single composite `(source_facility_id, storage_zone_id)` FK. |
| **`FIND-11`** | Sec 4.1 / Device Namespaces | `Master_Observations.device_id` vs. `Sensor_Events.device_id` & missing `Devices` sheet | `Master_Observations.device_id` (`12`), `Sensor_Events.device_id` (`183`) | `195` distinct IDs | `0` (`0` overlap by design) | **C. Valid Exception / D. Doc Inconsistency** | **Low** | `Master_Observations` uses `DEV-TEL-02` facility telemetry IDs (`12`); `Sensor_Events` uses `DEV-LOGGER-04-0001` logger serials (`183`); `Data_Dictionary` marks both `Key_Type=FK` with no `Devices` sheet. | Document separate device namespaces in `TASK-003` or introduce a `Devices` reference table in `TASK-004` only if required. |
| **`FIND-12`** | Sec 4.4 / Denormalized Consistency | Cross-sheet and intra-sheet equivalence of repeated/cached attributes | `Master_Observations`, `Batches`, `Products`, `Facilities`, `CPIS_Results`, `ERSL_Results`, `MKT_Results`, `BRPE_Results` | `16,948` | `0` (`0.0%`) | **C. Valid / Expected Exception** | **Info** | `100.0%` agreement across all `18` repeated columns in `Master_Observations`, cached `cpis_current`/`ersl_days` in `Batches`, `mkt_activation_energy` (`83144` for BCG), and duplicate BRPE columns (`source_event_id==origin_incident_id`, `path_length==propagation_depth`). | Use verified 100% functional equivalences as empirical foundation for key analysis and functional dependencies in `TASK-005` and 3NF normalization in `TASK-006`. |
| **`FIND-13`** | Sec 4.4 & 4.6 / Metadata Accuracy | `Data_Dictionary` `Key_Type`, `Data_Type`, and `Nullable` tags vs. workbook | `Data_Dictionary` (`220` rows) | `220` | `14` (`6.36%`) | **D. Documentation Inconsistency** | **Low** | `4` non-keys marked `FK` (`humidity_max_pct`, `humidity_stress`, `rule_id`, `evidence_status`), `2` PK/FK tags swapped (`weight_config_id`, `assessment_id`), `4` actual FKs marked `NONE`, `4` metadata columns with NULLs marked `Nullable=NO`. | Use empirically audited key and nullability definitions from Prompt 2B rather than raw `Data_Dictionary` tags. |
| **`FIND-14`** | Sec 4.1 & 4.4 / Unverifiable Rules | External MongoDB document resolution, live SQL RBAC/triggers, and exact `penalty_days` formula | `Shipments.mongo_gps_ref` (`1,000`), `Sensor_Events.mongo_raw_ref` (`183`), `ERSL_Results.penalty_days` (`500`) | `1,683` | `0` (Unverifiable from workbook) | **E. Unverifiable Rule** | **Info** | `1,000` `mongo_gps_ref` (`0000..0001`..`03e8`) and `183` `mongo_raw_ref` (`0000..0001`..`00b7`) are valid 24-hex ObjectIds, but external MongoDB collections and SQL DDL triggers are outside the Excel workbook. | Seed MongoDB `gps_traces` and `sensor_readings` with matching 24-hex `_id` values during hybrid database implementation. |

---

## 7.6 Priority Findings for Downstream Modelling

The following findings have direct implications for subsequent project phases (without performing those tasks here), structured strictly per the approved project roadmap:

1. **For Data Quality Assessment & Preprocessing Decisions (`TASK-003`):**
   - **Pre-Manufacturing BRPE Timestamps (`FIND-08`) and Post-`2024-06-30` Events (`FIND-02`):** Formulate explicit data quality assessment policies and preprocessing/quarantine rules for the `941` synthetic pre-manufacturing BRPE rows (`819` `co_located`, `119` `path_length=2` `split_child`, `3` `direct`) and `7` July 2024 sensor events without modifying the raw immutable source file.
   - **Mixed Timestamp Cell Types (`FIND-03`) & `Vehicles.contact_phone` (`int64` vs. `VARCHAR`):** Establish preprocessing and ETL type-standardization specifications (`DATETIME` for BRPE timestamps, `VARCHAR` for contact phone).
   - **Shipment Overlaps (`FIND-09`):** Clarify whether same-batch overlapping shipment legs represent partial sub-batch dispatches from a base depot or require staging resolution.

2. **For Conceptual Database Modelling (`TASK-004`):**
   - **Manufacturer Entity Resolution (`FIND-01`):** Decide whether to model `Manufacturer` as a dedicated entity (`manufacturer_id` `1..8`, matching [FROSTGUARD_Report_Part2.docx (1).PDF](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/docs/reports/FROSTGUARD_Report_Part2.docx%20(1).PDF) DDL and resolving `manufacturer_id` `7` and `8`) or as a subtype of `Facility` (`location_type = 'manufacturer'`).
   - **Device Entity Representation (`FIND-11`):** Decide whether `device_id` (`12` facility telemetry gateways in `Master_Observations` vs. `183` event loggers in `Sensor_Events`) remains a descriptive attribute or references a `Devices` entity.
   - **Role-Dependent Location/Zone Alignment (`FIND-10`):** Model role-dependent `(facility_id, storage_zone_id)` relationships so that child batch destination storage is distinguished from event origination storage.

3. **For Key Analysis and Functional Dependency Analysis (`TASK-005`):**
   - 34/34 tested candidate-key candidates passed empirical uniqueness and non-null checks (`03_candidate_key_uniqueness.csv`). Formal key status, semantic validity, and minimality remain subject to downstream key analysis in `TASK-005`.
   - Correct the `10` mislabelled `Key_Type` entries in `Data_Dictionary` (`FIND-13`): promote `BRPE_Results.assessment_id` to `PK`, recognize `Batches.current_location`, `Shipments.origin_location`, `Shipments.destination_loc`, and `CPIS_Results.triggered_by_event` as foreign keys, and remove false `FK` tags from `Products.humidity_max_pct`, `CPIS_Results.humidity_stress`, `BRPE_Results.rule_id`, and `BRPE_Results.evidence_status`.
   - Use verified `100%` attribute equivalences (`FIND-12`) as the empirical basis for determining functional dependencies and non-trivial candidate keys.

4. **For Formal Normalization (`TASK-006`):**
   - Decompose relations to Third Normal Form (3NF) based on functional dependencies established in `TASK-005`, eliminating redundancies while justifying deliberate operational caches (`Batches.cpis_current`, `Batches.ersl_days`).

---

## 7.7 Unresolved Questions

The following rules and interpretations cannot be settled from the V3 Excel workbook and existing documentation alone:
1. **Missing `Manufacturers` Worksheet (`FIND-01`):** What are the intended manufacturer names and attributes for `manufacturer_id = 7` (`Oxytocin Injection`) and `manufacturer_id = 8` (`Insugen-R`, `Basalog`—manufactured in reality by Biocon Biologics, which sits at `Facilities.location_id = 5`) in the 8-manufacturer domain `[1, 8]`?
2. **Scope of the `2024-06-30` Reference Date (`FIND-02`):** Were the `7` July 2024 `Sensor_Events` (`2024-07-01` to `2024-07-14`) intentionally included after the `2024-06-30` ERSL snapshot date, or should all operational events have been bounded by `2024-06-30`?
3. **Exact `ERSL_Results.penalty_days` Generator Formula (`FIND-14`):** While `ersl_days == max(0, original_remaining_days - penalty_days)` holds `500 / 500` and `penalty_days > 0 iff incident_count > 0` holds `500 / 500`, the exact formula mapping individual sensor events/CPIS stress scores to `incident_count` and `penalty_days` is not documented in `Data_Dictionary` (`Formula = NaN`).
4. **External MongoDB Collections (`FIND-14`):** The `1,000` `Shipments.mongo_gps_ref` and `183` `Sensor_Events.mongo_raw_ref` ObjectIds reference external MongoDB collections (`gps_traces` and `sensor_readings`) that are not bundled inside the Excel workbook.

---

## 7.8 Recommendations (For Future Stages Only — Not Implemented Here)

1. **Preserve the Raw V3 Workbook Immutable:** Keep [FROSTGUARD_Master_FINAL_v3 (1).xlsx](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3%20(1).xlsx) strictly untouched (`a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d`) as the auditable baseline source of truth.
2. **Proceed to `TASK-003` (Data Quality Assessment & Preprocessing Decisions):** Formulate explicit data quality handling rules, ETL transformations, and exception policies for the identified synthetic anomalies (`FIND-01`, `FIND-02`, `FIND-03`, `FIND-08`, `FIND-09`, `FIND-13`) without modifying the raw source file.
3. **Execute Conceptual Database Modelling in `TASK-004`:** Model the 16 core entities and 4 AI entities, resolving the `Manufacturer` entity vs. `Facility` relationship and multi-tier device representation.
4. **Conduct Key & Functional Dependency Analysis in `TASK-005`:** Formally establish minimal candidate keys and functional dependency sets from the empirically audited candidate keys and attribute equivalences.
5. **Execute Formal Normalization in `TASK-006`:** Perform 1NF–3NF decomposition proofs with justified denormalizations for dashboard caches.

---

## 7.9 Conclusion

The **FROSTGUARD V3** synthetic dataset is **referentially complete across core entities, candidate-key unique across tested candidates (`34 / 34` tested candidate-key candidates passed empirical uniqueness and non-null checks; formal key status subject to downstream analysis in `TASK-005`), arithmetically and logically consistent across all denormalized attributes (`100.0%`), and exact in its parent-child batch lineage and vial quantity conservation (`500 / 500`)**. Among the seven observations carried forward from Prompt 2A:
- **Three observations (`Obs 4`, `Obs 5`, `Obs 7`)** are **100% valid, internally consistent design patterns** (`C. Valid / Expected Exception`).
- **Two observations (`Obs 3`, `Obs 6`)** are **benign serialization or documentation omissions** (`D. Documentation Inconsistency`) with **100% semantic and numerical consistency**.
- **Two observations (`Obs 1`, `Obs 2`)** represent **genuine domain/reference or temporal boundary inconsistencies** (`B. Potential Integrity Issue / D. Documentation Inconsistency`) resulting from the omission of the dedicated `Manufacturers` table (`manufacturer_id` `7` and `8` colliding with `hub` facilities in `Facilities`) and `7` July 2024 `Sensor_Events` (`235` BRPE rows, `3` CPIS rows) extending past the `2024-06-30` reference date.
- Additionally, our systematic temporal and trajectory checks discovered **one major synthetic generator violation (`FIND-08`: `941` BRPE rows and `1,252` co-location evidence rows where `exposure_start < manufactured_date`)** and **one shipment trajectory anomaly (`FIND-09`: static shipment origins equal to `Batches.current_location` with `37` overlapping transit windows)**, along with **`14` `Data_Dictionary` metadata tag discrepancies (`FIND-13`)**.

With Prompt 1 (Inventory & Understanding), Prompt 2A (Detailed Statistical Profiling), and Prompt 2B (Logical & Relational Integrity Audit) complete, reconciled, and verified, the empirical foundation for **TASK-002** is fully established, and the project is ready for **TASK-003 (Data Quality Assessment & Preprocessing Decisions)** upon review and approval.

