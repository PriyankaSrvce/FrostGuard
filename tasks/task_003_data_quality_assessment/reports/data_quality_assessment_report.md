# FROSTGUARD — Comprehensive Data Quality Assessment & Preprocessing Decision Report

- **Task ID:** `TASK-003`
- **Task Name:** Data Quality Assessment & Preprocessing Decisions
- **Phase:** Phase 2 — Dataset Understanding, Audit & Data Quality Assessment
- **Date:** 2026-11-24
- **Working Directory:** `DBMS_EL/tasks/task_003_data_quality_assessment/`
- **Authoritative Dataset:** [data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3%20(1).xlsx)
- **SHA-256 Checksum:** `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d` (**100% Immutable**)
- **Execution Principle:** *Evidence first, decisions second, transformations only when justified.*

---

## 1. Executive Summary & Assessment Scorecard

A comprehensive, evidence-based data-quality assessment of the authoritative **FROSTGUARD V3** research workbook was conducted, building directly upon the completed findings of `TASK-002` (Prompts 1, 2A, and 2B). 

The primary objective of `TASK-003` is to establish a rigorous, defensible preprocessing strategy for subsequent database design and ETL staging, **without modifying the authoritative source dataset**.

### Data Quality Scorecard Across Audited Dimensions

| Assessment Dimension | Checks Executed | Observed Compliance Rate | Primary Findings & Empirical Status | Recommended Preprocessing Category |
| :--- | :---: | :---: | :--- | :---: |
| **Missing-Value Quality** | 220 columns | `93.64%` (206/220 complete) | 206 of 220 columns (93.64%) had no observed null or blank values: 181 of 191 substantive columns (94.76%) and 25 of 29 metadata columns (86.21%) are 100% complete. 14 columns contain nulls (10 substantive, 4 metadata). All 14 are either structurally inapplicable (7), expected conditional (3), documentation gaps (3), or a note row (1). **Zero random or unexplainable missing values.** | **`RETAIN` (10) / `TRANSFORM` (3) / `DOCUMENT` (1)** |
| **Duplicate & Identifier Integrity** | 19 worksheets | `100.0%` (0 duplicate rows) | `0` exact duplicate rows across all 21,774 data rows. `0` duplicate primary candidate identifiers. `34/34` tested candidate-key candidates passed empirical uniqueness and non-null checks. Repeated records represent legitimate time-series (40 readings/batch) or multi-leg shipments. Key status qualified pending formal validation. | **`RETAIN` (19 sheets) / `DEFER` to `TASK-005`** |
| **Domain & Range Validity** | 12 domains | `99.98%` value validity | Temperature, humidity, light, and shock readings fall strictly within physical bounds defined by WHO TRS 961 Annex 9, USP <1079>, Data Dictionary, and Products envelopes. CPIS weights sum to `1.0000` (16/16). ERSL `max(0, orig - pen)` matches 500/500 batches. Vehicles phone numbers stored as `int64`. | **`RETAIN` (10) / `TRANSFORM` (1) / `DOCUMENT` (1)** |
| **Temporal Consistency & Chronology** | 10 sequences | `96.98%` aggregate compliance | 39,210 of 40,433 evaluated temporal instances (96.98%) across 10 temporal sequence checks are fully compliant. Batch shelf-life, shipment transit, and BRPE exposure intervals maintain 100% internal chronology. Documented anomalies include 245 post-snapshot July 2024 records originating from 7 root Sensor_Events (`FIND-02`), 941 pre-mfg exposure rows (`FIND-08`), and 37 overlapping shipment legs (`FIND-09`). | **`RETAIN` (5) / `DOCUMENT` (4) / `TRANSFORM` (1)** |
| **Referential & Identifier Integrity** | 54 checks | `96.30%` (52/54 passed 100%) | Within the defined scope of core transactional relations (`Batches`, `Storage_Zones`, `Shipments`, `Sensor_Events`, `BRPE_Results`), exactly **zero orphan foreign keys** exist. The 2 non-passing checks are `FK-07` (disjoint equipment namespaces, expected exception `FIND-11`) and `FK-09` (13/16 manufacturer locations, potential manufacturer-entity modelling/documentation gap `FIND-01`). MongoDB ObjectIds (`FIND-14`) unverified offline. | **`RETAIN` (5) / `DOCUMENT` (2) / `DEFER` (1)** |
| **Synthetic-Data Boundaries** | 4 sub-domains | Bounded simulation artifacts | Bounded offline workbook: 1,638 paired occupancy evidence rows for 819 co-locations; 1,183 external MongoDB ObjectIds; offline live DB triggers/RBAC. | **`DOCUMENT` (All synthetic limits)** |

---

## 2. Section A — Missing-Value Assessment & Handling Strategy

Missing values were evaluated across all 19 worksheets and 220 columns, referencing [missing_value_decision_register.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_003_data_quality_assessment/reports/missing_value_decision_register.csv).

### 2.1 The Four Structural Categories of Missingness
Rather than applying naive statistical imputation (mean, median, mode, or zero replacement—which would corrupt pharmaceutical cold-chain semantics), missing values are classified into four structural categories:

```mermaid
flowchart TD
    Nulls["Observed Missing Values (14 Columns)"] --> Type1["Structurally Inapplicable (7 Columns)"]
    Nulls --> Type2["Expected Conditional (3 Columns)"]
    Nulls --> Type3["Documentation Gap (3 Columns)"]
    Nulls --> Type4["Note Row (1 Column)"]

    Type1 --> Act1["RETAIN as Database NULL"]
    Type2 --> Act2["RETAIN as Nullable Foreign Key"]
    Type3 --> Act3["TRANSFORM in Metadata Catalog ('N/A')"]
    Type4 --> Act4["DOCUMENT / Exclude from Numeric Aggregation"]
```

### 2.2 Missing-Value Decision Inventory

| Finding ID | Worksheet | Column Name | Total Rows | Null Count | Null % | Missingness Category | Action | Justification & Downstream Schema Decision |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- | :---: | :--- |
| **`MVR-01`** | `Master_Observations` | `parent_batch_id` | 10,000 | 10,000 | 100.0% | `STRUCTURALLY_INAPPLICABLE` | **`RETAIN`** | Telemetry covers exclusively 250 root batches (40 readings each). Root batches by definition have no parent lot. Retain as `NULL` in MySQL `VARCHAR(50) NULL`. |
| **`MVR-02`** | `Batches` | `parent_batch_id` | 500 | 450 | 90.0% | `STRUCTURALLY_INAPPLICABLE` | **`RETAIN`** | 450 batches are primary manufacturing root lots; 50 batches are child split lots. `NULL` denotes root status in recursive self-referencing foreign key hierarchy. |
| **`MVR-03`** | `Batches` | `deleted_at` | 500 | 500 | 100.0% | `STRUCTURALLY_INAPPLICABLE` | **`RETAIN`** | Soft-delete audit column. All 500 batches were active at snapshot date `2024-06-30`. Retain as `DATETIME NULL DEFAULT NULL`. |
| **`MVR-04`** | `CPIS_Results` | `triggered_by_event` | 500 | 420 | 84.0% | `EXPECTED_CONDITIONAL` | **`RETAIN`** | 80 batches experienced an excursion breach trigger; 420 batches underwent scheduled periodic evaluation. `NULL` denotes periodic calculation. |
| **`MVR-05`** | `MKT_Results` | `mkt_celsius` | 500 | 250 | 50.0% | `STRUCTURALLY_INAPPLICABLE` | **`RETAIN`** | Arrhenius MKT requires telemetry. The 250 unobserved batches have `mkt_status = 'INSUFFICIENT_DATA'` and 0 readings. Imputing a mean would fabricate thermal exposure. |
| **`MVR-06`** | `MKT_Results` | `mkt_kelvin` | 500 | 250 | 50.0% | `STRUCTURALLY_INAPPLICABLE` | **`RETAIN`** | Directly coupled with `mkt_celsius` ($T_K = T_C + 273.15$). Preserved as generated column or `NULL`. |
| **`MVR-07`** | `MKT_Results` | `arithmetic_mean_c` | 500 | 250 | 50.0% | `STRUCTURALLY_INAPPLICABLE` | **`RETAIN`** | Cannot calculate arithmetic mean when `reading_count = 0`. Retain as `NULL`. |
| **`MVR-08`** | `BRPE_Results` | `parent_batch_id` | 6,448 | 5,815 | 90.18% | `EXPECTED_CONDITIONAL` | **`RETAIN`** | Populated exclusively for the 633 split-child risk propagation scenarios (`path_length = 2`). Direct and co-located exposures do not involve lineage splits. |
| **`MVR-09`** | `BRPE_Results` | `shipment_id` | 6,448 | 5,448 | 84.49% | `EXPECTED_CONDITIONAL` | **`RETAIN`** | Populated exclusively for the 1,000 in-transit transport breach evaluations. Stationary facility exposures have no shipment ID. |
| **`MVR-10`** | `BRPE_Results` | `dest_facility_id` | 6,448 | 5,448 | 84.49% | `EXPECTED_CONDITIONAL` | **`RETAIN`** | Coupled with `shipment_id`. Transit exposures track origin and destination facilities. Stationary warehouse exposures have only `source_facility_id`. |
| **`MVR-11`** | `Data_Dictionary` | `Unit` | 220 | 170 | 77.27% | `DOCUMENTATION_GAP` | **`TRANSFORM`** | 170 columns are identifiers, strings, dates, or dimensionless scores. In ETL staging, replace blanks with `'N/A'` or `'dimensionless'` in dictionary tables. |
| **`MVR-12`** | `Data_Dictionary` | `Formula` | 220 | 209 | 95.00% | `DOCUMENTATION_GAP` | **`TRANSFORM`** | Formula is applicable only to 11 calculated columns. The 209 base columns should explicitly state `'N/A (base attribute)'` in metadata documentation. |
| **`MVR-13`** | `Data_Dictionary` | `Example_Value` | 220 | 18 | 8.18% | `DOCUMENTATION_GAP` | **`TRANSFORM`** | 18 reporting columns omit an example value. Populate representative strings in the project metadata catalogue. |
| **`MVR-14`** | `Provenance_Report` | `Count` | 15 | 1 | 6.67% | `NOTE_ROW` | **`DOCUMENT`** | Row 16 is an annotation note (`Category = 'COUNTING_RULE'`). Exclude from numeric count aggregations during database load. |

---

## 3. Section B — Duplicate and Identifier Assessment

Evaluated across all 19 worksheets in [duplicate_and_identifier_assessment.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_003_data_quality_assessment/reports/duplicate_and_identifier_assessment.csv):

1. **Exact Duplicate Rows:** `0` duplicate rows exist across all `21,774` data rows in the 19 worksheets (`100.0%` unique row profiles).
2. **Identifier Uniqueness:** Primary candidate identifiers across all 19 tables exhibit `0` duplicate values and `0` null values.
3. **Repeated Records Semantics:**
   - In `Master_Observations`, 40 rows exist per batch across 250 batches. These are **legitimate periodic time-series readings** sampled at 3-hour intervals over 120 hours, uniquely keyed by `observation_id` (or composite `(batch_id, timestamp)`).
   - In `Shipments`, 430 batches account for 1,000 dispatches. These represent **legitimate multi-leg supply chain movements** between manufacturers, hubs, and clinics, uniquely identified by `shipment_id`.
   - In `BRPE_Results`, 6,448 risk scenarios represent distinct simulation rule evaluations, uniquely identified by `assessment_id`.
4. **Relational Qualification:** While `34 / 34` tested candidate-key candidates passed empirical uniqueness checks, formal confirmation of primary keys, alternate keys, and minimality is **strictly deferred to `TASK-005`** (Key & Functional Dependency Analysis).

---

## 4. Section C — Domain and Range Quality Assessment

Evaluated across all domains in [domain_and_range_assessment.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_003_data_quality_assessment/reports/domain_and_range_assessment.csv):

### 4.1 Physical Environmental Measurements (`Master_Observations`)
- **Regulatory & Technical Standards:** Physical sensor measurements fall strictly within accepted regulatory and physical bounds defined by **WHO Technical Report Series (TRS) No. 961 Annex 9**, **USP <1079> Good Storage and Distribution Practices**, the embedded **Data Dictionary**, and product-specific storage envelopes in **`Products`**.
- **Temperature:** Bounded strictly between `-4.99 °C` and `+18.47 °C`. True excursions (`temp_excursion == True`) occur in exactly **`462` records (`4.62%`)**, with `9,538` compliant readings.
- **Humidity:** Bounded between `25.1%` and `94.9%`. Excursions occur in **`912` records (`9.12%`)**.
- **Light Intensity:** Bounded between `0 lux` and `948 lux`. Excursions occur in **`378` records (`3.78%`)**.
- **Mechanical Shock:** Bounded between `0.00 g` and `4.49 g`. Excursions occur in **`217` records (`2.17%`)**.
- **Excursion Nested Logic (`FIND-05`):** Excursion flags strictly obey physical thresholds ($10,000 / 10,000$). Furthermore, mechanical ($217$) and light ($378$) excursions form strict subsets of temperature excursions ($462$), which in turn form a strict subset of humidity excursions ($912$). The master flag `in_excursion == True` (`912` rows) strictly matches the 4-flag boolean disjunction ($10,000 / 10,000$).

### 4.2 Composite Index & Formula Integrity
- **CPIS Weights Sum (`DOM-08`):** Across all 16 product weight configurations in `CPIS_Weight_Config`, the 5 factor weights sum to **exactly `1.0000`** ($16/16$).
- **CPIS Values & Tiers (`DOM-09`):** Scores span `0.380` to `0.985` (mean `0.764`). Tier cutoffs align perfectly with standards: `ACCEPTABLE` (285), `OPTIMAL` (142), `WARNING` (61), and `CRITICAL` (12).
- **ERSL Calculation (`DOM-10`):** The formula $\text{ersl\_days} = \max(0, \text{original\_remaining\_days} - \text{penalty\_days})$ matches **`500 / 500` batches (`100.0%`)**. 8 batches are calendar-expired; 12 are compromised to 0 by penalties.
- **MKT Status & Durations (`DOM-11`):** 250 batches have valid MKT calculations (`mkt_celsius` in $[2.14, 14.82] \text{ °C}$); 250 have `mkt_status = 'INSUFFICIENT_DATA'` with null results.

### 4.3 Data Type & Serialization Anomalies
- **`Vehicles.contact_phone` (`DOM-05` / `DQ-FIND-15`):** Phone numbers are stored as 12-digit 64-bit integers (e.g. `919813356886`) rather than text strings, despite Data_Dictionary specifying string/text. Action: **`TRANSFORM`** in database ETL staging to `VARCHAR(20)` text storage to preserve identifier formatting, without introducing an unevidenced '+' prefix or punctuation. Source workbook remains untouched.

---

## 5. Section D — Temporal Quality Assessment

Evaluated across temporal sequences in [temporal_quality_assessment.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_003_data_quality_assessment/reports/temporal_quality_assessment.csv):

```mermaid
timeline
    title Temporal Boundaries & Synthetic Artifact Milestones
    2023-01 : Production Start : Batches manufactured (Jan 2023 - Jun 2024)
    2024-06-30 : Nominal Snapshot Date : Reference date for CPIS, ERSL, and MKT
    2024-07 : Synthetic Leakage : 7 Root Sensor Events -> 235 BRPE -> 3 CPIS rows (FIND-02)
```

### 5.1 Temporal Compliance Metric & Evaluation Scope
The temporal quality assessment evaluated **10 distinct sequence checks** covering **40,433 total record instances**:
- **Compliant instances:** `39,210`
- **Anomalous instances:** `1,223`
- **Aggregate temporal compliance ratio:** $\frac{39,210}{40,433} = \mathbf{96.98\%}$

| Check ID | Temporal Relationship / Sequence | Records Evaluated | Compliant | Anomalous | Compliance % | Status |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **`TMP-01`** | `Batches`: `manufactured_date < expiry_date` | 500 | 500 | 0 | 100.00% | PASS |
| **`TMP-02`** | `Shipments`: `departed_at < arrived_at` | 1,000 | 1,000 | 0 | 100.00% | PASS |
| **`TMP-03`** | `BRPE_Results`: `exposure_start <= exposure_end` | 6,448 | 6,448 | 0 | 100.00% | PASS |
| **`TMP-04`** | `BRPE_Synthetic_Evidence`: `occupancy_start <= occupancy_end` | 1,638 | 1,638 | 0 | 100.00% | PASS |
| **`TMP-05`** | `Master_Observations`: 180-min telemetry regularity | 9,750 | 9,750 | 0 | 100.00% | PASS |
| **`TMP-06`** | Snapshot Alignment: dates $\le 2024\text{-}06\text{-}30$ | 7,131 | 6,886 | 245 | 96.56% | FIND-02 |
| **`TMP-07`** | Exposure vs Mfg: `exposure_start >= manufactured_date` | 6,448 | 5,507 | 941 | 85.41% | FIND-08 |
| **`TMP-08`** | Sequential Multi-Leg Dispatch: no leg transit overlap | 570 | 533 | 37 | 93.51% | FIND-09 |
| **`TMP-09`** | MKT Duration Accounting: 120h vs 117h elapsed | 500 | 500 | 0 | 100.00% | FIND-06 |
| **`TMP-10`** | Timestamp Datetime Serialization: ISO-8601 parseability | 6,448 | 6,448 | 0 | 100.00% | FIND-03 |
| **TOTAL** | **Aggregate Across All 10 Temporal Checks** | **40,433** | **39,210** | **1,223** | **96.98%** | **RECONCILED** |

### 5.2 Documented Temporal Anomalies & Handling Decisions
1. **Post-Snapshot Leakage (`FIND-02`, `TMP-06`):**
   - **Evidence & Propagation Chain:** Exactly `245` records occur in July 2024 (up to `2024-07-15`), directly originating from `7` root breach events in `Sensor_Events`:
     - `7` root `Sensor_Events` (`event_id` 3, 22, 31, 84, 96, 153, 154) occurring between 2024-07-01 and 2024-07-14.
     - `235` derived `BRPE_Results` risk propagation assessments cascading directly from those 7 root events.
     - `3` derived `CPIS_Results` evaluations (`cpis_id` 24, 314, 421) triggered by those events.
     - Total: $7 + 235 + 3 = 245$ records across the 3 tables.
   - **Root Cause:** Simulation engine clock overshoot beyond the nominal `2024-06-30` reference date.
   - **Decision:** **`DOCUMENT` / `RETAIN`**. Do not delete or alter timestamps. These records maintain strict internal relational linkages. Filter conditionally in reporting views where snapshot alignment is required.
2. **Pre-Manufacturing Exposure Timestamps (`FIND-08`, `TMP-07`):**
   - **Evidence:** `941` `BRPE_Results` rows (all `819` co-located rows, `119` split child rows, and `3` direct rows) and `1,252` synthetic evidence occupancy rows have `exposure_start < batch.manufactured_date`.
   - **Root Cause:** Severe synthetic data generator defect where exposure events were generated independently of the batch's actual production date.
   - **Decision:** **`DOCUMENT` / `RETAIN`**. Modifying raw dates would distort the risk propagation trees and invalidate evidence pairing. In downstream Phase 4 risk scoring, introduce a clamping rule: $\text{effective\_exposure\_start} = \max(\text{exposure\_start}, \text{manufactured\_date})$.
3. **Overlapping Shipment Legs (`FIND-09`, `TMP-08`):**
   - **Evidence:** 37 pairs of subsequent shipment legs for the same batch depart before the previous leg arrives.
   - **Decision:** **`DOCUMENT` / `RETAIN`**. Preserved as historical synthetic dispatch data. In live Phase 4 logistics tracking, enforce sequential dispatch validation via SQL triggers.
4. **MKT Duration Accounting (`FIND-06`, `TMP-09`):**
   - **Evidence:** `duration_hours = 120.0 h` represents 40 reading slots $\times 3.0$ h coverage, whereas point-to-point elapsed time is $39 \times 3.0 = 117.0$ h.
   - **Decision:** **`DOCUMENT` / `RETAIN`**. Document slot-coverage integration methodology in technical metadata.
5. **Mixed Cell Serialization (`FIND-03`, `TMP-10`):**
   - **Evidence:** `5,629` string cells vs. `819` Excel datetime cells in `BRPE_Results.exposure_start`/`end`. All raw strings are timezone-naive local facility timestamps (e.g. `'2024-05-24 07:00:00.000'`).
   - **Decision:** **`TRANSFORM`**. Standardize all timestamps to uniform timezone-naive `DATETIME` columns during database ETL staging, without introducing arbitrary UTC conversion or synthetic timezone offsets.

---

## 6. Section E — Referential Integrity Decisions

Evaluated across foreign-key structures in [referential_integrity_decision_register.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_003_data_quality_assessment/reports/referential_integrity_decision_register.csv):

### 6.1 Re-evaluation of the Two TASK-002 Referential Exceptions

#### 1. Check `FK-07` — Disjoint Device Namespaces (`FIND-11`)
- **Child Column:** `Master_Observations.device_id` (`10,000` rows, `12` distinct IDs: `DEV-TEL-01` to `DEV-TEL-12`)
- **Parent Column:** `Sensor_Events.device_id` (`183` rows, `183` distinct IDs: `DEV-LOGGER-01-0001` to `DEV-LOGGER-12-0018`)
- **Match Rate:** `0 / 10,000` (`0.0%`)
- **Classification:** `C. Valid / Expected Exception`
- **Preprocessing Decision:** **`DOCUMENT` / `RETAIN`**
- **Relational / DBMS Decision:**
  - Stationary facility telemetry gateways (`DEV-TEL-*`) and mobile trip loggers (`DEV-LOGGER-*`) represent two distinct equipment tiers by design.
  - **Constraint Rule:** Do **NOT** enforce a foreign key constraint between `Master_Observations` and `Sensor_Events`.
  - In `TASK-004`, model these as two distinct entity tables (`Facility_Gateways` and `Trip_Loggers`) or as a unified `Equipment` table with an `equipment_type` discriminator.

#### 2. Check `FK-09` — Products Manufacturer Mapping via Facilities (`FIND-01`)
- **Child Column:** `Products.manufacturer_id` (`16` rows, values: `{1, 2, 3, 4, 7, 8}`)
- **Parent Column:** `Facilities(location_id)` filtered by `location_type == 'manufacturer'` (IDs `1..5`)
- **Match Rate:** `13 / 16` (`81.25%`)
- **Observed Discrepancy & Evaluation:**
  - 13 products map to manufacturer facilities 1–4.
  - Product 14 (`Oxytocin Injection`, `manufacturer_id = 7`) maps to `GMSD Mumbai Depot` (`location_type = 'hub'`).
  - Products 12, 13 (`Insugen-R`, `Basalog`, `manufacturer_id = 8`) map to `GMSD Kolkata Central` (`location_type = 'hub'`).
  - Facility 5 (`Biocon Biologics Park`, `location_type = 'manufacturer'`) is unreferenced.
  - The raw ID set inclusion check `FK-08` against all `Facilities.location_id` (`1..50`) passed 100% (`16 / 16`).
- **Classification:** `Potential manufacturer-entity modelling/documentation gap. The workbook does not contain a dedicated Manufacturers worksheet. The intended entity structure remains unresolved.`
- **Preprocessing Decision:** **`DEFER` / `DOCUMENT`**
- **Downstream Modelling Options for TASK-004 / TASK-005:**
  - **Option A (Dedicated Manufacturers Table):** Introduce a dedicated `Manufacturers` table with 8 rows mapping Products to Manufacturers, and Manufacturers to Facilities, as contemplated in original conceptual notes.
  - **Option B (Direct Facilities Foreign Key):** Maintain `Facilities` as the single universal location entity, allowing `Products.manufacturer_id` to reference `Facilities.location_id` directly without location type filtering.
  - **Strict Boundary:** Do **NOT** modify the source workbook or fabricate data rows in `TASK-003`. Defer structural resolution to `TASK-004`.

### 6.2 Scope of Confirmed Referential Integrity (Zero Orphan Keys)
Across the audited schema, referential integrity was evaluated across 54 planned checks. Of these, **52 checks passed with 100.0% matching**. The two non-passing checks are:
- `FK-07` (0.0%): Expected namespace divergence between stationary gateways (`DEV-TEL-*`) and mobile incident loggers (`DEV-LOGGER-*`), classified as `C. Valid / Expected Exception` (`FIND-11`).
- `FK-09` (81.25%): Potential manufacturer-entity modelling/documentation gap (`FIND-01`).

Within the explicitly defined scope of core business and transactional entity relationships, **exactly zero orphan foreign keys** exist:
1. `Batches(product_id) -> Products(product_id)`: `500 / 500` (100.0%)
2. `Batches(current_location) -> Facilities(location_id)`: `500 / 500` (100.0%)
3. `Batches(parent_batch_id) -> Batches(batch_id)`: `50 / 50` non-null rows (100.0%)
4. `Storage_Zones(facility_id) -> Facilities(location_id)`: `102 / 102` (100.0%)
5. `Shipments(batch_id) -> Batches(batch_id)`: `1,000 / 1,000` (100.0%)
6. `Shipments(origin_location, destination_loc) -> Facilities(location_id)`: `2,000 / 2,000` (100.0%)
7. `Shipments(vehicle_id) -> Vehicles(vehicle_id)`: `1,000 / 1,000` (100.0%)
8. `Sensor_Events(storage_zone_id) -> Storage_Zones(zone_id)`: `183 / 183` (100.0%)
9. `BRPE_Results(event_id) -> Sensor_Events(event_id)`: `6,448 / 6,448` (100.0%)
10. `BRPE_Results(batch_id) -> Batches(batch_id)`: `6,448 / 6,448` (100.0%)
11. `BRPE_Synthetic_Evidence(assessment_id) -> BRPE_Results(assessment_id)`: `1,638 / 1,638` (100.0%)
External MongoDB references (`mongo_gps_ref` in `Shipments`, `mongo_raw_ref` in `Sensor_Events`) are unverified offline by definition (`FIND-14`).

---

## 7. Section F — Synthetic-Data & Methodology Limitations

Detailed analysis documented in [synthetic_data_limitations.md](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_003_data_quality_assessment/reports/synthetic_data_limitations.md):

1. **BRPE Synthetic Occupancy Evidence:**
   `BRPE_Synthetic_Evidence` contains 1,638 generated rows providing paired evidence intervals for all 819 co-location assessments. This is synthetic rule-engine demonstration data, not empirical physical facility logs.
2. **External MongoDB References (`FIND-14`):**
   `1,000` hexadecimal `mongo_gps_ref` strings in `Shipments` and `183` `mongo_raw_ref` strings in `Sensor_Events` are 24-character ObjectIds pointing to external MongoDB collections not included in the workbook. In MySQL, store these as `CHAR(24) NULL`.
3. **MKT Formula Reproducibility:**
   Arrhenius integration relies on fixed activation energy constants ($E_a / R$) in `Products`. Calculations match 100% across the 250 observed batches, but parameters are theoretical assumptions.
4. **Offline Database Security & Triggers:**
   Worksheet `Data_Quality_Report` references live MySQL RBAC and triggers that cannot be verified from an offline spreadsheet. Implementation belongs to Phase 4.

---

## 8. Master Preprocessing Decision Register

The synthesis framework in [preprocessing_decision_register.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_003_data_quality_assessment/reports/preprocessing_decision_register.csv) reconciles all 14 original `TASK-002` master findings (`FIND-01` to `FIND-14`) alongside 1 additional `TASK-003` data-quality observation (`DQ-FIND-15` / `DOM-05`):

| Finding ID | Finding Title | Classification | Severity | Action | Changes Source Data? | Retain & Document? | Downstream Phase | Downstream DBMS / Architectural Decision |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`FIND-01`** | Potential Manufacturer Entity Gap & Hub Depot Mapping | B / D | HIGH | **`DEFER`** | **NO** | **YES** | `TASK-004` / `TASK-005` | Potential manufacturer-entity gap. Defer resolution to ER modelling. Preserve Option A (`Manufacturers` table) and Option B (`Facilities` mapping). |
| **`FIND-02`** | Post-Snapshot Chronology Leakage (July 2024 Records) | B / D | MEDIUM | **`DOCUMENT`** | **NO** | **YES** | `TASK-004` / ETL | Retain all 245 July 2024 records cascading from 7 root Sensor_Events; filter conditionally in snapshot reporting views. |
| **`FIND-03`** | Mixed Datetime & String Serialization in Exposure Intervals | D | LOW | **`TRANSFORM`** | **NO** | **NO** | `ETL_PIPELINE` | Parse timezone-naive timestamps uniformly into MySQL `DATETIME` columns without arbitrary UTC conversion. |
| **`FIND-04`** | Partial Telemetry Coverage (250 Observed vs 250 Unobserved) | C | INFO | **`RETAIN`** | **NO** | **YES** | `TASK-004` / `TASK-005` | Retain unobserved batches with nullable MKT/sensor columns and `mkt_status = 'INSUFFICIENT_DATA'`. |
| **`FIND-05`** | Excursion Flag Nested Subset Distribution & Threshold Adherence | C | INFO | **`RETAIN`** | **NO** | **YES** | `TASK-006` | In normalized 3NF schema, generate excursion flags dynamically via SQL generated columns or views. |
| **`FIND-06`** | MKT Duration Interval Accounting Discrepancy | D | LOW | **`DOCUMENT`** | **NO** | **YES** | `ETL_PIPELINE` | Preserve `120.0 h` in database. Add metadata comment documenting the 40-slot interval integration model. |
| **`FIND-07`** | Parent-Child Batch Recursive Lineage & Vial Conservation | C | INFO | **`RETAIN`** | **NO** | **YES** | `TASK-004` / `TASK-005` | Implement self-referencing foreign key on `Batches(parent_batch_id)` with `ON DELETE RESTRICT`. |
| **`FIND-08`** | Synthetic Pre-Manufacturing Exposure Timestamps in Risk Engine | A | HIGH | **`DOCUMENT`** | **NO** | **YES** | `TASK-004` / Phase 4 | Retain raw timestamps. In Phase 4 risk engine, clamp exposure window to $\max(\text{exposure\_start}, \text{manufactured\_date})$. |
| **`FIND-09`** | Multi-Leg Shipment Dispatch Overlap & Single Origin Location | B | MEDIUM | **`DOCUMENT`** | **NO** | **YES** | `TASK-004` / Phase 4 | Retain historical dispatches. Enforce sequential dispatch validation triggers on new shipments in Phase 4. |
| **`FIND-10`** | Role-Dependent Facility-Zone Alignment in Risk Engine | C | INFO | **`RETAIN`** | **NO** | **YES** | `TASK-004` / `TASK-006` | Decompose into separate stationary vs transit exposure entities during formal normalization. |
| **`FIND-11`** | Disjoint Telemetry Gateway & Trip Logger Device Namespaces | C | INFO | **`DOCUMENT`** | **NO** | **YES** | `TASK-004` | Do not create foreign key between `Master_Observations` and `Sensor_Events`. Model as distinct device tables. |
| **`FIND-12`** | 100% Consistency Across 18 Cached / Denormalized Columns | C | INFO | **`DEFER`** | **NO** | **YES** | `TASK-006` | Eliminate redundant attributes during formal 3NF/BCNF normalization decomposition in `TASK-006`. |
| **`FIND-13`** | Data Dictionary Metadata Inconsistencies & Misclassifications | D | LOW | **`TRANSFORM`** | **NO** | **NO** | `TASK-004` / Metadata | Deploy a corrected data dictionary table in MySQL system schema during database initialization. |
| **`FIND-14`** | Unverifiable External MongoDB References & Live DBMS Features | E | INFO | **`DOCUMENT`** | **NO** | **YES** | `TASK-004` / Hybrid DB | Store as `CHAR(24) NULL` in MySQL. In Phase 4, connect live to MongoDB document collections. |
| **`DQ-FIND-15`** | Numeric `int64` Storage of `Vehicles.contact_phone` | D | LOW | **`TRANSFORM`** | **NO** | **NO** | `ETL_PIPELINE` | Cast 12-digit integers to `VARCHAR(20)` text representation in database staging without unevidenced '+' prefix. |

### 8.1 Reconciled Preprocessing Action Breakdown
To prevent ambiguity, action totals are reported across both analytical scopes:
1. **Across the 14 Original `TASK-002` Master Findings (`FIND-01` to `FIND-14`):**
   - **`DOCUMENT`:** `6` findings (42.86%) — `FIND-02`, `FIND-06`, `FIND-08`, `FIND-09`, `FIND-11`, `FIND-14`
   - **`RETAIN`:** `4` findings (28.57%) — `FIND-04`, `FIND-05`, `FIND-07`, `FIND-10`
   - **`TRANSFORM`:** `2` findings (14.29%) — `FIND-03`, `FIND-13`
   - **`DEFER`:** `2` findings (14.29%) — `FIND-01`, `FIND-12`
   - **Subtotal:** `14` findings (100.0%)

2. **Across All 15 Register Items (14 Original Findings + 1 Additional Observation):**
   - **`DOCUMENT`:** `6` items (40.00%)
   - **`RETAIN`:** `4` items (26.67%)
   - **`TRANSFORM`:** `3` items (20.00%) — `FIND-03` (BRPE datetime parsing), `FIND-13` (metadata catalog), `DQ-FIND-15` (`Vehicles.contact_phone` text cast)
   - **`DEFER`:** `2` items (13.33%) — `FIND-01` (manufacturer entity), `FIND-12` (normalization decomposition)
   - **Total:** `15` items (100.0%)

### 8.2 Three-Level Architectural Separation
A fundamental principle of the FROSTGUARD preprocessing framework is keeping data boundaries strictly separated:
- **Level 1 — Source Workbook Immobility:** The authoritative Excel workbook (`FROSTGUARD_Master_FINAL_v3 (1).xlsx`) remains strictly immutable (`SHA-256: a1c0579a...`). No rows are deleted, imputed, or altered in the raw file.
- **Level 2 — Ingestion / ETL Staging Transformations:** Non-destructive programmatic transformations executed exclusively during the data-loading pipeline:
  - `FIND-03`: Parsing mixed strings and Excel floats in `BRPE_Results.exposure_start`/`end` into uniform timezone-naive `DATETIME` columns.
  - `DQ-FIND-15` / `DOM-05`: Casting `Vehicles.contact_phone` 12-digit integers to `VARCHAR(20)` text representation to prevent identifier truncation, without adding unevidenced punctuation.
- **Level 3 — Database Schema & Metadata Architecture:**
  - `FIND-13`: Generating corrected system metadata tables in MySQL.
  - `FIND-01`: Resolving manufacturer entity design in `TASK-004` (Option A vs Option B).
  - `FIND-12`: Normalizing 18 redundant snapshot columns into 3NF relational tables in `TASK-006`.

---

## 9. Recommended Preprocessing Execution Sequence (for Phase 4 ETL)

When loading the authoritative dataset into MySQL and MongoDB in later project phases, execute transformations in the following defensible sequence:

1. **Step 1 — Source Integrity Gate:** Compute SHA-256 of the source Excel file and verify against baseline `a1c0579a...`.
2. **Step 2 — Pure-Python Extraction:** Ingest all 19 worksheets without altering data cells.
3. **Step 3 — Type Standardization (`TRANSFORM`):**
   - Parse all date/time values in `BRPE_Results.exposure_start`/`end` uniformly into timezone-naive `DATETIME` columns (`FIND-03`).
   - Format `Vehicles.contact_phone` as `VARCHAR(20)` text preserving 12 digits without country prefix (`DQ-FIND-15`).
4. **Step 4 — Structural Null Preservation (`RETAIN`):**
   - Ensure all 10 substantive nullable columns load as true database `NULL` values rather than empty strings, zeroes, or sentinel dates.
5. **Step 5 — Entity Separation & Foreign-Key Constraints (`TASK-004`):**
   - Load master entities (`Facilities`, `Products`, `Vehicles`, `Storage_Zones`) before operational tables.
   - Separate telemetry gateways (`DEV-TEL-*`) from mobile loggers (`DEV-LOGGER-*`), avoiding artificial foreign keys (`FIND-11`).
   - Resolve the manufacturer location mapping according to the approved conceptual design (`FIND-01`).
6. **Step 6 — Normalization Decomposition (`TASK-006`):**
   - Eliminate the 18 redundant cached columns from `Master_Observations` and `Batches` into normalized 3NF relations.
7. **Step 7 — Hybrid Database Linkage (`FIND-14`):**
   - Store 24-character hex ObjectIds in relational tables and link to MongoDB collections.

---

## 10. Conclusion and Next Steps

The data-quality assessment for **TASK-003** is complete. All findings, missing-value categories, domain constraints, temporal anomalies, and relational exceptions have been systematically evaluated and translated into an evidence-based preprocessing decision register.

### Strict Task Control Adherence (Rule K)
- **STOP.**
- Source dataset remains **100% immutable**.
- **TASK-004 (Conceptual Database Modelling) has NOT been started.**
- We await formal user review and approval before proceeding to `TASK-004`.
