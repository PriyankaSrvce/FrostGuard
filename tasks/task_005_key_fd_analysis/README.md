# TASK-005: Candidate Key & Functional Dependency Analysis
## Formal Technical Baseline & Handoff Index (Reconciled Baseline)

## Overview
- **Task ID:** `TASK-005`
- **Phase:** Phase 3 — Candidate Keys & Functional Dependency Analysis
- **Status:** **RECONCILED & FULLY VERIFIED**
- **Authoritative Source:** [data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3%20(1).xlsx)
- **Workbook SHA-256:** `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d` (**100% Immutable**)

## Objective & Governance Boundaries
TASK-005 establishes the mathematical and formal relational foundations for the FROSTGUARD database system by executing:
1. Systematic identification and minimality testing of all candidate keys across the **18 approved conceptual entities** from TASK-004.
2. Defensible primary key selection and alternate key designation with strict empirical vs business qualification.
3. Complete foreign key mapping corresponding to TASK-004 relationships **REL-01 through REL-32**, preserving historical exceptions (`FK-07` device namespace mismatch, `FK-09` manufacturer facility mapping).
4. Comprehensive functional dependency identification and classification (`BUSINESS_RULE`, `EMPIRICALLY_OBSERVED`, `DOMAIN_CONSTRAINT`).
5. Canonical / Minimal Cover derivation ($F_c$) using the formal 3-step reduction algorithm with attribute closure verification ($X^+ = R$).
6. Downstream normalization roadmap identifying 2NF and 3NF violations for resolution in TASK-006.

> [!IMPORTANT]
> **Strict Governance Boundaries Maintained:**
> - Zero table decomposition (1NF, 2NF, 3NF, BCNF) was performed in this task.
> - Source workbook remains completely untouched.
> - Preserved unresolved architectural decisions (`FK-09` Manufacturer Option A vs Option B; `Storage_Zone` dependent entity status preserved).
> - Zero Git staging, commits, or pushes.

## Deliverables Directory Structure
```
tasks/task_005_key_fd_analysis/
├── README.md                                          # This task guide & index
├── reports/
│   ├── candidate_key_analysis.csv                     # 37 evaluated candidate keys, superkeys, and rejected non-keys
│   ├── primary_alternate_key_register.csv             # PK & AK decisions for all 18 approved entities
│   ├── foreign_key_mapping.csv                        # Complete mapping of REL-01 through REL-32
│   ├── functional_dependency_register.csv             # 38 formal functional dependencies
│   ├── minimal_cover_analysis.md                      # Formal canonical cover derivations & closure proofs
│   └── key_fd_analysis_report.md                      # Master synthesis and technical baseline report
├── diagrams/
│   └── frostguard_functional_dependencies.md          # Mermaid architecture and dependency diagrams
└── verification/
    └── task_005_verification.md                       # Comprehensive verification matrix & audit pass
```

## Upstream & Downstream Dependencies
- **Upstream Inputs:**
  - `tasks/task_002_dataset_understanding_audit/` (Empirical dataset audit & 54 referential checks)
  - `tasks/task_003_data_quality_assessment/` (Data quality framework & preprocessing register)
  - `tasks/task_004_conceptual_database_modelling/` (18 approved entities, 32 relationships, business rules)
- **Downstream Successor:**
  - `tasks/task_006_relational_normalization/` (1NF, 2NF, 3NF, BCNF decomposition of flagged partial/transitive FDs)
