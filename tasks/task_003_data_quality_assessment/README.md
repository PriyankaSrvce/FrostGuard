# TASK-003: Data Quality Assessment & Preprocessing Decisions

- **Task ID:** `TASK-003`
- **Task Name:** Data Quality Assessment & Preprocessing Decisions
- **Phase:** Phase 2 — Dataset Understanding, Audit & Data Quality Assessment
- **Status:** **COMPLETED, EVIDENCE-BACKED & VERIFIED — READY FOR CLOSURE**
- **Task Workspace:** `tasks/task_003_data_quality_assessment/`
- **Date:** 2026-11-24
- **Kernel / Environment:** `frostguard` specification (`Python 3.10.11` runtime on Windows 11 host; notebook verified with full outputs)
- **Authoritative Dataset:** [data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3%20(1).xlsx)
- **Dataset SHA-256:** `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d` (**100% Immutable**)

---

## 1. Objective & Scope

Perform a systematic, evidence-based data-quality assessment across all 19 worksheets and 220 columns of the authoritative **FROSTGUARD V3** workbook, utilizing the findings of `TASK-002`.

Develop an actionable preprocessing decision framework that establishes:
- Which issues represent genuine data-quality problems requiring ETL transformation.
- Which issues represent structurally valid features that must be retained as-is.
- Which issues represent synthetic simulation artifacts that should be documented and preserved.
- Which decisions must be deferred to conceptual database modelling (`TASK-004`), key analysis (`TASK-005`), or formal normalization (`TASK-006`).

**Boundary Rule:** Strictly zero modifications to the raw source workbook.

---

## 2. Workspace Deliverables

```text
tasks/task_003_data_quality_assessment/
├── README.md
├── notebooks/
│   └── 01_data_quality_assessment.ipynb          # Executable Jupyter Notebook with complete analysis and outputs
├── reports/
│   ├── data_quality_assessment_report.md         # Comprehensive analytical report across all 6 dimensions
│   ├── missing_value_decision_register.csv       # Strategy for all 14 columns with observed nulls
│   ├── duplicate_and_identifier_assessment.csv   # Duplicate, key uniqueness, and repeated event audit (19 sheets)
│   ├── domain_and_range_assessment.csv           # Physical sensor, product envelope, and enum boundary audits
│   ├── temporal_quality_assessment.csv           # Chronology, July 2024 leakage, and pre-mfg exposure audit
│   ├── referential_integrity_decision_register.csv # Foreign key decisions, FK-07, and FK-09 handling
│   ├── preprocessing_decision_register.csv       # Master synthesis register for all 14 findings
│   └── synthetic_data_limitations.md             # In-depth analysis of simulation artifacts and boundaries
└── verification/
    └── task_003_verification.md                  # Comprehensive verification audit and traceability matrix
```

---

## 3. Summary of Preprocessing Decisions

Decisions are partitioned into distinct, defensible action categories across the 14 original `TASK-002` master findings (`FIND-01` to `FIND-14`) and 1 additional `TASK-003` observation (`DQ-FIND-15`):

### A. Across 14 Original `TASK-002` Findings
1. **`DOCUMENT` (6 Findings):**
   - `FIND-02`: July 2024 post-snapshot reference date leakage (245 records cascading from 7 root Sensor_Events preserved; snapshot filter documented).
   - `FIND-06`: MKT duration 120.0 h slot coverage vs. 117.0 h elapsed span (integration methodology documented).
   - `FIND-08`: Pre-manufacturing exposure timestamps in 941 BRPE rows (simulation generator flaw; clamped in risk scoring).
   - `FIND-09`: 37 overlapping subsequent shipment transit intervals (dispatch trigger in Phase 4).
   - `FIND-11`: Disjoint device ID namespaces between stationary gateways and trip loggers (`FK-07`).
   - `FIND-14`: 1,183 external MongoDB 24-character hexadecimal ObjectIds (`CHAR(24)` in MySQL).
2. **`RETAIN` (4 Findings):**
   - `FIND-04`: 250 observed vs. 250 unobserved batches (valid supply chain sampling).
   - `FIND-05`: 100% excursion flag physical threshold adherence (nested subset logic).
   - `FIND-07`: Parent-child recursive batch lineage and 100% vial quantity conservation.
   - `FIND-10`: Role-dependent storage zone alignment (transit vs. stationary exposure).
3. **`TRANSFORM` (2 Findings):**
   - `FIND-03`: Mixed string vs. datetime serialization in `BRPE_Results` (standardize to uniform timezone-naive `DATETIME` in ETL staging).
   - `FIND-13`: Embedded `Data_Dictionary` metadata anomalies (deploy corrected system metadata table).
4. **`DEFER` (2 Findings):**
   - `FIND-01`: Potential manufacturer-entity modelling/documentation gap (`FK-09`). The workbook does not contain a dedicated Manufacturers worksheet; the intended entity structure remains unresolved $\rightarrow$ **Deferred to `TASK-004` / `TASK-005`** (preserving Option A: dedicated table vs Option B: facilities mapping).
   - `FIND-12`: 100% attribute consistency across 18 cached columns $\rightarrow$ **Deferred to `TASK-006` (Normalization)**.

### B. Additional `TASK-003` Observation
- **`TRANSFORM` (1 Finding):**
  - `DQ-FIND-15` / `DOM-05`: `Vehicles.contact_phone` stored as 12-digit `int64` rather than text (cast to `VARCHAR(20)` text representation in ETL staging without unevidenced '+' prefix).

### C. Consolidated 15-Item Register Breakdown
- **`DOCUMENT`:** `6` items (40.00%)
- **`RETAIN`:** `4` items (26.67%)
- **`TRANSFORM`:** `3` items (20.00%)
- **`DEFER`:** `2` items (13.33%)
- **Total Register Items:** `15` items (100.0%)

---

## 4. Downstream Approved Roadmap

$$\text{TASK-001 (Setup)} \longrightarrow \text{TASK-002 (Audit)} \longrightarrow \mathbf{TASK\text{-}003\text{ (Data Quality)}} \longrightarrow \text{TASK-004 (Conceptual ER)} \longrightarrow \text{TASK-005 (Keys \& FDs)} \longrightarrow \text{TASK-006 (Normalization)}$$

- **Current Task:** `TASK-003` is complete and verified.
- **Next Stage:** Await user authorization before initiating **`TASK-004: Conceptual Database Modelling`**.
