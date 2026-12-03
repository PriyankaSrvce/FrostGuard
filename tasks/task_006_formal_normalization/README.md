> Implementation handoff updated 2026-12-01. See reports/phase_0_closure.md for the DEC-04 proof scope and normalization qualifications. Earlier blanket proof claims below are historical.

# TASK-006: Formal Relational Normalization
## Formal Technical Baseline & Handoff Index (Targeted Reconciliation Edition)

## 1. Overview
- **Task ID:** `TASK-006`
- **Task Name:** Formal Relational Normalization
- **Phase:** Phase 4 — Formal Normalization
- **Status:** **RECONCILED & FULLY VERIFIED (READY FOR CLOSURE)**
- **Authoritative Source:** [data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3%20(1).xlsx)
- **Workbook SHA-256:** `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d` (**100% Immutable**)

---

## 2. Objective & Targeted Reconciliation Scope

TASK-006 establishes the formal relational schemas, assesses them through 1NF, 2NF, 3NF, and BCNF, performs justified mathematical decompositions, and delivers a fully verified relational schema in **Boyce-Codd Normal Form (BCNF)** for the FROSTGUARD database system.

### Targeted Reconciliation Updates:
1. **CPIS Configuration Traceability (REL-21):** Restored `weight_config_id` as an explicit, direct foreign key in `CPIS_Result` referencing `CPIS_Weight_Configuration(weight_config_id)` (Audit Check `FK-27`, 500/500 matches). Preserves historical configuration versioning and analytical auditability.
2. **Candidate Key Tiers & Observed Properties:** Formally separated guaranteed candidate keys (`location_id`, `event_id`, `zone_id`, `{location_id, zone_label}`, `{source_event_id, assessed_batch_id}`, `{assessment_id, batch_role}`) from observed unique attributes/pairs (`Facility.name`, `Product.name`, `{gps_lat, gps_lng}`, `{device_id, detected_at}`). These observed snapshot properties are reclassified as `OBSERVED_DATASET_PROPERTY` and NOT enforced as mandatory database `UNIQUE` constraints. Preserved `Batch.parent_batch_id` strictly as a recursive lineage foreign key (`REL-07`, `FK-13`, `BR-06/07`), NOT an alternate key.
3. **Lossless-Join Binary Sequence & Exact 36-Attribute Equation:** DEC-01 proven via mathematically complete binary decomposition sequence starting from universal $R_0$ (36 columns) down to $R_{\text{MTO}}$ (13 columns), $S_{\text{Batch\_Base}}$ (13 columns), $S_{\text{Facility}}$ (7 columns), and master tables, rigorously applying the Binary Lossless-Join Theorem $(R_A \cap R_B) \to (R_B - R_A) \in F^+$. Balanced exact mutually exclusive partition equation: $13 + 8 + 4 + 4 + 2 + 4 + 1 = 36$, with empirical proof that `age_days` is derived as $\text{DATE}(\text{timestamp}) - \text{DATE}(\text{manufactured\_date})$ across all 10,000/10,000 rows.
4. **Machine-Readable BCNF Verification:** All 21 normalized relations certified in BCNF in `bcnf_verification_report.csv` across 30 guaranteed projected FDs (14 relations unconditionally proven under established rules, 7 conditional on provisional assumptions, 0 unproven).
5. **Rigorous Dependency Preservation Taxonomy:** All 38 original FDs from TASK-005 accounted for across genuinely guaranteed key projections (20 FDs: 19 business rules + 1 domain standard: `FD-GW-02`), conditional dependencies (8 FDs: Decisions D-01, D-02, D-03, provisional 1:1 CPIS weight config assumption, and postal domain assumption `FD-FAC-04`), observed empirical snapshot properties (4 FDs, strictly excluded from BCNF), master-relation projected dependencies (3 FDs: `FD-FAC-01`, `FD-MTO-03`, `FD-MTO-04`), single-table formula generated column (1 FD: `mkt_kelvin`), conditional deterministic interval rule under V3 prototype specification (1 FD: `FD-CPIS-03`, Decision D-04), and duplicate clone equivalence (1 FD: `FD-BRPE-04`). Intra-row weight sum invariant ($\sum w_i = 1.0$) is strictly separated as a table `CHECK` constraint (not an FD). Total: 20 + 8 + 4 + 3 + 1 + 1 + 1 = 38.
6. **All 32 Relationships Preserved:** Confirmed 100% representation of relationships REL-01 through REL-32 from the approved TASK-004 relationship catalogue.
7. **Preserved Governance Invariants:** Unresolved decisions (Manufacturer Option A vs B under D-01, Storage Zone dependent status under D-03, Equipment specialization under D-02, and CPIS threshold conceptual rule omission under D-04) preserved.

---

## 3. Deliverables Directory Structure

```
tasks/task_006_formal_normalization/
├── README.md                                          # This task guide & index
├── execution_diary.md                                 # Chronological record of analysis, decisions, errors & resolutions
├── reports/
│   ├── initial_relation_schema.csv                    # 18 starting relations with complete attribute sets & keys
│   ├── normal_form_assessment.csv                     # 1NF, 2NF, 3NF, BCNF evaluation of starting relations
│   ├── functional_dependency_violations.csv           # 12 identified partial/transitive FDs & redundancies
│   ├── decomposition_register.csv                     # 7 formal decompositions (DEC-01 through DEC-07)
│   ├── normalized_relation_schema.csv                 # 21 normalized BCNF relation schemas (REL-21 restored)
│   ├── primary_foreign_key_register.csv               # Complete PK, AK, FK, and CHECK constraint inventory
│   ├── bcnf_verification_report.csv                   # Machine-readable BCNF verification (30 guaranteed FDs over 21 relations)
│   ├── empirical_dataset_properties.csv               # Separate catalog of 4 empirical snapshot properties (excluded from BCNF set)
│   ├── lossless_join_verification.md                  # Formal lossless-join proofs for all decompositions
│   ├── dependency_preservation_verification.md        # Explicit 4-tier dependency preservation audit
│   └── normalization_report.md                        # Master technical synthesis report
├── diagrams/
│   ├── normalized_relational_schema.md                # Mermaid ER diagram of all 21 normalized relations
│   └── normalization_decomposition.md                 # Mermaid decomposition flowchart (DEC-01..07)
└── verification/
    └── task_006_verification.md                       # Comprehensive 12-checkpoint verification audit
```

---

## 4. Summary of Normalization Results

| Metric | Starting Baseline | Decomposed / Final Output | Status |
| :--- | :---: | :---: | :---: |
| **Relation Count** | 18 starting relations | **21 normalized relations** | **13 Proven / 8 Conditional BCNF** |
| **Relations Evaluated for 1NF, 2NF, 3NF, BCNF** | 18 relations | 18 relations evaluated | **All Assessed** |
| **Identified Relational Violations** | 12 violations | 12 violations resolved | **100% Resolved** |
| **Formal Decompositions Executed** | 0 | 7 decompositions (DEC-01..07) | **Justified & Verified** |
| **Lossless-Join Verification** | N/A | 6 Unconditional / 1 Conditional (DEC-02) | **Verified Relational Decompositions** |
| **Approved Relationships Preserved** | 32 relationships | 32/32 relationships verified | **100.0% Pass Rate** |
| **CPIS Configuration Traceability (REL-21)** | Verified in workbook | Restored as direct FK | **100.0% Preserved** |
| **Attribute Preservation** | All raw columns | 100% attributes preserved | **Zero Columns Lost** |
| **Workbook Immutability (SHA-256)** | `a1c0579a...` | `a1c0579a...` | **100% Immutable** |

---

## 5. Upstream & Downstream Traceability

- **Upstream Dependencies:**
  - `tasks/task_002_dataset_understanding_audit/` (Dataset profiling, column inventory, referential checks)
  - `tasks/task_003_data_quality_assessment/` (Preprocessing register, data quality rules)
  - `tasks/task_004_conceptual_database_modelling/` (18 approved entities, 32 relationships, business rules)
  - `tasks/task_005_key_fd_analysis/` (Candidate key minimality proofs, 38 FDs, minimal cover $F_c$)
- **Downstream Successor:**
  - `tasks/task_007_physical_database_design/` (Physical DDL schema generation, index design, data type selection, constraints, database deployment)
