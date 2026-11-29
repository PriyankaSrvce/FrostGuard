# FROSTGUARD — TASK-005 Task Execution Summary
## Candidate Key Identification, Primary Key Selection, Foreign Key Mapping, and Functional Dependency Analysis (Reconciled Baseline)

- **Task ID:** `TASK-005`
- **Task Name:** Candidate Key & Functional Dependency Analysis
- **Phase:** Phase 3 — Candidate Keys & Functional Dependency Analysis
- **Date Completed:** 2026-11-24 (Targeted Reconciliation Edition)
- **Branch:** `pavan` @ `909b7fb`
- **Working Directory:** [tasks/task_005_key_fd_analysis/](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_005_key_fd_analysis/)
- **Authoritative Dataset:** [data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3%20(1).xlsx)
- **SHA-256 Checksum:** `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d` (**100% Immutable**)

---

## 1. Executive Summary

TASK-005 has undergone targeted reconciliation and final technical verification, establishing the mathematical, relational, and functional dependency foundations for the FROSTGUARD database system strictly aligned with the approved TASK-004 conceptual data model.

### Key Deliverables Reconciled & Produced:
1. `reports/candidate_key_analysis.csv`: 37 analyzed candidate keys, superkeys, and rejected non-keys across the exact 18 approved entities with formal minimality proofs and 4-tier evidence grading (explicitly confirming `Batch.parent_batch_id` as a recursive FK, not an AK).
2. `reports/primary_alternate_key_register.csv`: Primary Key and Alternate Key designations for all 18 approved entities.
3. `reports/foreign_key_mapping.csv`: Complete mapping of relationships REL-01 through REL-32 against the approved TASK-004 relationship catalogue, preserving historical referential exceptions (FK-07 and FK-09).
4. `reports/functional_dependency_register.csv`: 38 formal functional dependencies classified by provenance (`BUSINESS_RULE`, `EMPIRICALLY_OBSERVED`, `DOMAIN_CONSTRAINT`).
5. `reports/minimal_cover_analysis.md`: Formal canonical cover derivations ($F_c$), attribute closure proofs ($PK^+ = R$), and identification of 2NF partial dependencies and 3NF transitive dependencies.
6. `reports/key_fd_analysis_report.md`: Master technical synthesis report and governance framework.
7. `diagrams/frostguard_functional_dependencies.md`: Mermaid architecture diagrams illustrating the 18 approved entities, key hierarchies, supertype specialization, and observation denormalization.
8. `verification/task_005_verification.md`: Complete verification audit pass verifying all 12 project compliance checkpoints.
9. `README.md`: Task directory guide and index.

---

## 2. Core Technical Findings & Reconciled Architectural Decisions

1. **Approved Entity Coverage (18/18 Entities):**
   - Corrected earlier casual nomenclature (`Product_Configuration`, `Excursion_Incident`, `CAPA_Action`, `Stability_Rule`) to restore the exact approved TASK-004 conceptual entities:
     `Product`, `Facility`, `Manufacturer`, `Storage_Zone`, `Vehicle`, `Batch`, `Shipment`, `Equipment`, `Telemetry_Gateway`, `Incident_Logger`, `Master_Telemetry_Observation`, `Sensor_Breach_Event`, `CPIS_Weight_Configuration`, `CPIS_Result`, `ERSL_Result`, `MKT_Result`, `BRPE_Result`, `BRPE_Synthetic_Evidence`.

2. **Foreign Key Mapping & Historical Exception Preservation:**
   - Mapped all 32 relationships (REL-01 through REL-32) from the approved TASK-004 relationship catalogue.
   - Preserved historical audit outcome: **52 of 54 checks demonstrated 100% matching records**.
   - Preserved **FK-07** as an expected device namespace separation exception (`DEV-TEL-*` gateways vs `DEV-LOGGER-*` loggers; 0/195 distinct ID intersection (12 gateways vs 183 loggers; Rule BR-10)), supporting Equipment specialization (REL-31, REL-32).
   - Preserved **FK-09** as a semantic manufacturer check (13/16 matches), supporting Decision D-01 (Option A dedicated Manufacturer vs Option B facility role).

3. **Storage_Zone Dependent Entity Status & Key Minimality:**
   - Empirical analysis of `Storage_Zones` proved that `zone_id` is globally unique across all 102 rows (1..102, 0 nulls).
   - Minimal natural composite alternate key: `{ location_id, zone_label }` (102/102 unique).
   - Superkey `{ location_id, zone_id }` was rejected as non-minimal.
   - Conceptual dependent status is preserved; empirical uniqueness in this synthetic dataset does not settle the weak-entity question beyond this dataset.

4. **Equipment Supertype Specialization Hierarchy:**
   - Abstract `Equipment` entity primary key is `device_id` (spans 195 units: 12 gateways + 183 loggers).
   - Subtypes `Telemetry_Gateway` and `Incident_Logger` inherit `device_id` as both PK and FK referencing `Equipment(device_id)`.
   - Provisional hardware alternate keys: `mac_address` for Gateways, `logger_serial` for Loggers.

5. **Downstream Normalization Roadmap for TASK-006:**
   - **`Master_Telemetry_Observation`:** 14 cached columns cause 2NF partial dependencies ($\text{batch\_id} \to \text{product\_name}, \dots$) and 3NF transitive dependencies ($\text{location\_id} \to \text{location\_name}, \dots$).
   - **`Facilities`:** Transitive dependency $\text{pincode} \to \text{district} \to \text{state}$ violates 3NF.
   - **`CPIS_Results`:** Transitive dependency $\text{cpis\_value} \to \text{cpis\_tier}, \text{recommendation}$ violates 3NF.
   - **`MKT_Results`:** Formulaic transitive dependency $\text{mkt\_celsius} \to \text{mkt\_kelvin}$.
   - **`BRPE_Results`:** Transitive dependency $\text{rule\_id} \to \text{relationship\_type}$ and redundant clone column $\text{origin\_incident\_id} = \text{source\_event\_id}$.

---

## 3. Strict Boundary Compliance
- Zero table decomposition (1NF, 2NF, 3NF, BCNF) was performed in this task.
- Source workbook checksum verified immutable: `a1c0579a...`.
- Git status: clean staging area; zero staging, zero commits, zero pushes.

---

## 4. Next Phase Authorization
TASK-005 is reconciled, fully verified, and ready for formal closure. The downstream phase is **TASK-006: Relational Database Normalization**.
