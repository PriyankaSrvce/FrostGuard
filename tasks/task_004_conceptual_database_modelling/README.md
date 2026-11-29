# TASK-004 — Conceptual Database Modelling
## FROSTGUARD DBMS PBL Project
### (Final Conceptual Consistency Edition)

- **Task ID:** `TASK-004`
- **Phase:** Phase 2 — Conceptual Database Modelling
- **Status:** **COMPLETED & RECONCILED (AWAITING FORMAL USER REVIEW)**
- **Authoritative Dataset:** `FROSTGUARD_Master_FINAL_v3 (1).xlsx` (`SHA-256: a1c0579a...`)

---

## 1. Executive Summary

This directory contains the complete set of reconciled deliverables for **TASK-004: Conceptual Database Modelling**.
The task has formalized:
- **18 Conceptual Domain Entities** (including the abstract `Equipment` supertype, `Storage_Zone` dependent entity, and `Manufacturer` unresolved alternative).
- **30 Domain Relationships + 2 Generalization Relationships** evaluated across observed vs. proposed conceptual cardinalities, business rule grounding, and provisional participation flags.
- **17 Fundamental Business Rules** spanning physical environmental bounds, supply chain integrity, hardware namespace separation, and risk propagation.
- **8 Unresolved Design Decisions** with detailed trade-off analyses, explicitly designating decision ownership of Manufacturer (`FK-09`) to business authorization, qualifying `Storage_Zone` identification dependency, and explaining BRPE in-transit assessment counts (1,488 shipment-linked in-transit assessments; 3,508 direct not shipment-linked assessments).
- **Comprehensive Entity-Relationship Diagrams (ERD)** in Mermaid notation, featuring a Global ERD and 3 Sub-Domain ERDs.

---

## 2. Directory Structure & Deliverables

```
tasks/task_004_conceptual_database_modelling/
├── README.md                                 # This summary document
├── diagrams/
│   └── frostguard_conceptual_erd.md          # Global ERD + 3 Sub-Domain Mermaid ERDs
├── reports/
│   ├── business_rules_register.csv           # 17 formal business rules (BR-01..BR-17)
│   ├── conceptual_data_model_report.md       # Comprehensive conceptual modelling report
│   ├── entity_catalogue.csv                  # 18 domain entities with fact/assumption taxonomy
│   ├── relationship_catalogue.csv            # 32 relationships with 4-part cardinality reassessment
│   └── unresolved_design_decisions.md        # 8 in-depth unresolved design decisions (D-01..D-08)
└── verification/
    └── task_004_verification.md              # Cross-deliverable verification & reconciliation report
```

---

## 3. Governance and Roadmap Status

- **TASK-002 (Audit):** Completed, reconciled, and closed.
- **TASK-003 (Quality Assessment):** Completed, reconciled, and closed.
- **TASK-004 (Conceptual Modelling):** Completed, reconciled, and halted awaiting review.
- **TASK-005 (Keys & FDs):** **NOT STARTED**. Deferred until TASK-004 review is approved.
- **TASK-006 (Normalization):** **NOT STARTED**. Deferred to Phase 3.
