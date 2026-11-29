# FROSTGUARD — Comprehensive Candidate Key and Functional Dependency Analysis Report
## Master Technical Synthesis, Relational Foundations, and Targeted Reconciliation

- **Task ID:** `TASK-005`
- **Task Name:** Candidate Key & Functional Dependency Analysis
- **Phase:** Phase 3 — Candidate Keys & Functional Dependency Analysis
- **Date:** 2026-11-24 (Targeted Reconciliation Edition)
- **Working Directory:** [tasks/task_005_key_fd_analysis/reports/](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_005_key_fd_analysis/reports/)
- **Authoritative Source Dataset:** [data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3%20(1).xlsx)
- **SHA-256 Checksum:** `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d` (**100% Immutable**)
- **Execution Principle:** *Rigorous reconciliation against approved conceptual models, empirical audit preservation, mathematical minimality, and transparent provenance.*

---

## 1. Executive Summary & Reconciliation Objective

The primary objective of **TASK-005** is to establish the formal mathematical, relational, and functional dependency foundations for the **FROSTGUARD** database system (*Hybrid SQL–NoSQL Multi-Factor Cold-Chain Batch Integrity and Risk Propagation Intelligence System*).

Following a targeted reconciliation pass, this report aligns all candidate key definitions, primary key selections, foreign key mappings, and functional dependency closures directly with the **approved TASK-004 conceptual data model** and earlier audit findings from **TASK-002** and **TASK-003**:
1. **Reconciled Entity Scope:** Evaluates the exact **18 approved conceptual entities** from TASK-004, removing non-approved substitutions (`Product_Configuration`, `Excursion_Incident`, `CAPA_Action`, `Stability_Rule`) and restoring complete formal analyses for `Manufacturer`, `Shipment`, `CPIS_Weight_Configuration`, and `ERSL_Result`.
2. **Reconciled Foreign Key Mappings:** Maps relationships **REL-01 through REL-32** strictly according to the approved TASK-004 relationship catalogue, restoring the correct historical contexts for **FK-07** (telemetry gateway vs incident logger namespace separation) and **FK-09** (manufacturer facility domain check).
3. **Evidence-Graded Key Designations:** Reassesses all candidate keys, distinguishing strictly between observed uniqueness in this dataset, business-guaranteed keys, provisional keys, and surrogate primary keys.
4. **Canonical Minimal Covers ($F_c$):** Derives irreducible minimal covers using the 3-step canonical reduction algorithm, proving attribute closure ($PK^+ = R$) across all entities.
5. **Downstream Normalization Bridge:** Formulates an authoritative handoff for **TASK-006**, identifying 2NF partial dependencies and 3NF transitive dependencies without performing premature table decomposition.

### 1.1 Strict Governance Boundaries Maintained
- **Zero Premature Decomposition:** No 1NF, 2NF, 3NF, or BCNF decomposition has been applied. All relations remain in their conceptual schemas.
- **Source Dataset Immutability (Rule J):** The authoritative workbook remains **100% immutable** (`SHA-256: a1c0579a...`). Zero bytes have been altered.
- **Preserved Unresolved Decisions:**
  - `FK-09` Manufacturer representation retains both Option A (dedicated Manufacturer entity) and Option B (Facility location role) under documented business decision ownership (Decision D-01).
  - `Storage_Zone` empirical global uniqueness ($102/102$) is documented, while preserving its conceptual dependent entity status (Decision D-03).
  - `Equipment` supertype key inheritance is formally established across 195 hardware monitoring units (Decision D-02).
- **Git State (Rule G):** Clean staging area; zero staging, zero commits, zero pushes.

---

## 2. Reconciled Scope & Approved Entity Coverage

The approved TASK-004 model defines exactly 18 conceptual entities across the cold-chain domain. The table below summarizes their physical backing, row counts, and primary key designations:

| # | Conceptual Entity | Underlying Sheet / Provenance | Physical Row Count | Primary Key (PK) | PK Key Type | Alternate Key(s) (AK) & Classification |
| :-: | :--- | :--- | :-: | :--- | :--- | :--- |
| **1** | **Product** | `Products` | 16 | `product_id` | Surrogate INT | `name` (*Observed Unique in Catalogue*) |
| **2** | **Facility** | `Facilities` | 50 | `location_id` | Surrogate INT | `name` (*Observed*), `{gps_lat, gps_lng}` (*Observed Survey Pair*) |
| **3** | **Manufacturer** | *Unresolved Entity / Role (D-01)* | 6 referenced | `mfg_id` / `loc_id` | Provisional PK | `name` (*Provisional Natural Key*) |
| **4** | **Storage_Zone** | `Storage_Zones` | 102 | `zone_id` | Natural/Surrogate INT | `{location_id, zone_label}` (*Business Guaranteed Composite*) |
| **5** | **Vehicle** | `Vehicles` | 50 | `vehicle_id` | Surrogate INT | `registration` (*Observed Unique License Plate*) |
| **6** | **Batch** | `Batches` | 500 | `batch_id` | Surrogate INT | None (*parent_batch_id is a Recursive Lineage FK, not an AK*) |
| **7** | **Shipment** | `Shipments` | 1,000 | `shipment_id` | Surrogate INT | None (*Composite batch/departed pair non-unique: 995/1000*) |
| **8** | **Equipment** | *Abstract Supertype Root* | 195 assets | `device_id` | Surrogate String | None (*Supertype Root Identifier*) |
| **9** | **Telemetry_Gateway** | `Master_Observations` | 12 units | `device_id` | Inherited PK/FK | `mac_address` (*Provisional Hardware AK*) |
| **10**| **Incident_Logger** | `Sensor_Events` | 183 units | `device_id` | Inherited PK/FK | `logger_serial` (*Provisional Hardware AK*) |
| **11**| **Master_Telemetry_Observation** | `Master_Observations` | 10,000 | `observation_id` | Surrogate INT | `{batch_id, timestamp}` (*Business Guaranteed Composite*) |
| **12**| **Sensor_Breach_Event** | `Sensor_Events` | 183 | `event_id` | Surrogate INT | `{device_id, detected_at}` (*Observed Unique Composite*) |
| **13**| **CPIS_Weight_Configuration** | `CPIS_Weight_Config` | 16 | `weight_config_id` | Surrogate INT | `product_id` (*Business Guaranteed 1:1 Alternate Key*) |
| **14**| **CPIS_Result** | `CPIS_Results` | 500 | `cpis_id` | Surrogate INT | `batch_id` (*Business Guaranteed 1:1 Alternate Key*) |
| **15**| **ERSL_Result** | `ERSL_Results` | 500 | `batch_id` | Inherited PK/FK | None (*1:1 Derived Extension referencing Batches*) |
| **16**| **MKT_Result** | `MKT_Results` | 500 | `batch_id` | Inherited PK/FK | None (*1:1 Derived Extension referencing Batches*) |
| **17**| **BRPE_Result** | `BRPE_Results` | 6,448 | `assessment_id` | Surrogate INT | `{source_event_id, assessed_batch_id}` (*Guaranteed Composite*) |
| **18**| **BRPE_Synthetic_Evidence** | `BRPE_Synthetic_Evidence` | 1,638 | `synthetic_evidence_id` | Surrogate INT | `{assessment_id, batch_role}` (*Guaranteed Composite, Rule BR-15*) |

### 2.1 Clarification on Non-Approved Nomenclature
In earlier exploratory summaries, several non-approved terms appeared:
- **`Product_Configuration`:** Mistaken substitution for `CPIS_Weight_Configuration` (`CPIS_Weight_Config` worksheet, 16 rows).
- **`Excursion_Incident`:** Mistaken splitting of `Sensor_Breach_Event` (`Sensor_Events` worksheet, 183 rows). In the authoritative schema, cold-chain breach incidents are recorded in `Sensor_Events` with primary key `event_id`.
- **`CAPA_Action`:** Implementation-level quality assurance concept with no standalone worksheet or approved conceptual entity status in TASK-004.
- **`Stability_Rule`:** Mistaken substitution for stability limits embedded in `Products` and algorithmically referenced in `BRPE_Results.rule_id`.

All 18 entities are now completely reconciled against the TASK-004 entity catalogue.

---

## 3. Candidate Key Analysis & Evidence Classification

In accordance with relational database theory and project working rules, candidate keys are evaluated under two strict axioms:
1. **Uniqueness:** For all distinct tuples $t_1, t_2$, $t_1[K] \ne t_2[K]$.
2. **Minimality:** No proper subset $K' \subset K$ is a superkey.

### 3.1 Candidate Key Register Summary
As documented in [candidate_key_analysis.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_005_key_fd_analysis/reports/candidate_key_analysis.csv), 36 candidate keys, alternate keys, and potential superkeys were empirically tested:

```mermaid
pie title Candidate Key Evaluation Outcomes
    "Primary Keys Selected" : 18
    "Alternate Keys Designated" : 13
    "Non-Minimal Superkeys Rejected" : 4
    "Non-Unique Candidates Rejected" : 1
```

### 3.2 Evidence-Graded Key Classifications
To avoid overclaiming synthetic properties as universal business laws, keys are explicitly classified:
1. **`Product.name` (*Observed Unique in Catalogue*):** While unique across the 16 products in this workbook (16/16), commercial drug brand names can be reused across different dosage strengths, packaging types, or delivery mechanisms. It is retained as an observed natural alternate key, not an unconditional universal guarantee.
2. **`Facility({ gps_lat, gps_lng })` (*Observed Unique Survey Pair*):** Coordinates uniquely identify all 50 physical depots in this dataset (50/50). However, GPS coordinates are subject to survey precision limits, drift, or shared compound gates. Classified as an observed geographic alternate key.
3. **`Storage_Zone.zone_id` (*Observed Unique in Dataset*):** `zone_id` takes distinct integers 1..102 across all 102 rows in `Storage_Zones`. However, in standard warehouse operations, room numbering is location-scoped (e.g. 'Zone 1' at Facility A, 'Zone 1' at Facility B). While `zone_id` serves as a practical PK in this dataset, `{location_id, zone_label}` represents the robust, business-guaranteed natural composite alternate key. The conceptual dependent status is preserved.
4. **Hardware MAC Addresses & Serial Numbers (*Provisional Conceptual Keys*):** Conceptual hardware identifiers (`mac_address` for gateways, `logger_serial` for loggers) are recognized industry standards for hardware identity, but are not populated as physical columns in the raw workbook sheets. They are catalogued as provisional alternate keys for physical schema implementation.

### 3.3 Superkey Rejection Proofs
- **`Product({ product_id, name })`:** Both `{product_id}` and `{name}` are independently unique (16/16). The composite pair contains extraneous attributes and is rejected as a non-minimal superkey.
- **`Storage_Zones({ location_id, zone_id })`:** Since `{zone_id}` is already unique (102/102), `{location_id}` is extraneous. Rejected as a non-minimal superkey.
- **`Facilities({ location_id, name })`:** Both are independently unique (50/50). Rejected.
- **`Shipments({ batch_id, departed_at })`:** Tested for candidate key viability; yielded 995 unique pairs across 1,000 rows (5 collisions due to simultaneous split batch dispatches). Formally rejected due to lack of uniqueness.
- **`Batch(parent_batch_id)`:** Evaluated for candidate key viability; 450 of 500 rows are null (90.0% nullability) and the 50 populated values span only 46 distinct parents (4 duplicate parent references). Formally rejected as a candidate key; classified strictly as a recursive self-referencing foreign key (`REL-07`, `FK-13`, `Rule BR-06`, `BR-07`), confirming that `Batch` has zero alternate keys.

---

## 4. Foreign Key & Relationship Mapping (REL-01 through REL-32)

All **32 conceptual relationships** from TASK-004 have been rigorously mapped to their relational foreign key counterparts in [foreign_key_mapping.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_005_key_fd_analysis/reports/foreign_key_mapping.csv).

```mermaid
flowchart TD
    subgraph Master Entities
        P["Product (product_id)"]
        CPISW["CPIS_Weight_Config (weight_config_id)"]
        B["Batch (batch_id)"]
        F["Facility (location_id)"]
        SZ["Storage_Zone (zone_id)"]
        V["Vehicle (vehicle_id)"]
        SH["Shipment (shipment_id)"]
        EQ["Equipment (device_id)"]
        TG["Telemetry_Gateway (device_id)"]
        IL["Incident_Logger (device_id)"]
    end

    subgraph Time-Series & Events
        MTO["Master_Telemetry_Observation (observation_id)"]
        SBE["Sensor_Breach_Event (event_id)"]
    end

    subgraph Analytics & Propagation
        CPISR["CPIS_Result (cpis_id)"]
        ERSL["ERSL_Result (batch_id)"]
        MKTR["MKT_Result (batch_id)"]
        BRPE["BRPE_Result (assessment_id)"]
        SYNE["BRPE_Synthetic_Evidence (synthetic_evidence_id)"]
    end

    CPISW -->|REL-02: product_id| P
    B -->|REL-03: product_id| P
    SZ -->|REL-04: location_id| F
    B -->|REL-05: current_location| F
    B -->|REL-06: (current_location, current_zone_id)| SZ
    B -->|REL-07: parent_batch_id| B
    SH -->|REL-08: batch_id| B
    SH -->|REL-09: origin_location| F
    SH -->|REL-10: destination_loc| F
    SH -->|REL-11: (origin_location, origin_zone_id)| SZ
    SH -->|REL-12: (destination_loc, dest_zone_id)| SZ
    SH -->|REL-13: vehicle_id| V

    TG -->|REL-31: IS-A device_id| EQ
    IL -->|REL-32: IS-A device_id| EQ
    TG -->|REL-14: (location_id, zone_id)| SZ

    MTO -->|REL-15: batch_id| B
    MTO -->|REL-16: device_id (DEV-TEL-*)| TG
    MTO -->|REL-17: (location_id, zone_id)| SZ

    SBE -->|REL-18: device_id (DEV-LOGGER-*)| IL
    SBE -->|REL-19: (location_id, zone_id)| SZ

    CPISR -->|REL-20: batch_id| B
    CPISR -->|REL-21: weight_config_id| CPISW
    CPISR -->|REL-22: triggered_by_event| SBE
    ERSL -->|REL-23: batch_id| B
    MKTR -->|REL-24: batch_id| B

    BRPE -->|REL-25: source_event_id| SBE
    BRPE -->|REL-26: assessed_batch_id| B
    BRPE -->|REL-27: origin_batch_id| B
    BRPE -->|REL-28: shipment_id| SH
    BRPE -->|REL-29: (facility_id, storage_zone_id)| SZ
    SYNE -->|REL-30: assessment_id (1:2)| BRPE
```

### 4.1 Historical Referential Audit Context (52/54 Checks)
The TASK-002 referential integrity audit executed **54 planned checks** (46 single-column checks `FK-01..46` + 8 composite checks `CFK-01..08`):
- **52 Checks Passed with 100.0% Matching Records:** Zero orphaned foreign key records were detected across standard operational entities.
- **FK-07 (Expected Device Namespace Exception):** `Master_Observations.device_id` vs `Sensor_Events.device_id` yielded **0/195 distinct ID intersection (12 gateways vs 183 loggers; 0.0% overlap; Rule BR-10)**. This is an expected architectural exception confirming hardware namespace separation between fixed telemetry gateways (`DEV-TEL-*`) and in-transit incident loggers (`DEV-LOGGER-*`). It is not a valid direct foreign key. In TASK-005, this exception directly supports the specialization hierarchy where gateways and loggers inherit from `Equipment` (REL-31, REL-32).
- **FK-09 (Manufacturer Semantic Exception):** `Products.manufacturer_id` vs `Facilities(location_type=='manufacturer').location_id` yielded **13 / 16 matches (81.25%)**. Products 1..4 reference manufacturer facilities, products 7 and 8 reference hub facilities, and 3 products reference external manufacturers not present in the facilities directory. This preserves Decision D-01 (Option A dedicated Manufacturer entity vs Option B facility role).
- **Audit Summary:** Exactly 52 of 54 planned checks demonstrated complete set inclusion; the 2 exceptions represent documented architectural boundaries rather than data corruption.

---

## 5. Functional Dependency Register Synthesis

As catalogued in [functional_dependency_register.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_005_key_fd_analysis/reports/functional_dependency_register.csv), 38 functional dependencies have been formally defined across the 18 entities.

### 5.1 Distribution by Provenance Classification:
- **BUSINESS_RULE (29 FDs):** Enforced by domain operating procedures, pharmacopeial limits, equipment specifications, and regulatory standards (e.g. `product_id -> nominal_shelf_days`, `batch_id -> expiry_date`).
- **EMPIRICALLY_OBSERVED (6 FDs):** Observed from instance data in the workbook (e.g. GPS coordinates identifying facilities, observed unique formulation names, or duplicate clone columns like `source_event_id -> origin_incident_id`).
- **DOMAIN_CONSTRAINT (3 FDs):** Universal mathematical or physical constraints (e.g., Kelvin conversion $T_K = T_C + 273.15$, MAC address hardware uniqueness).

### 5.2 Canonical Cover ($F_c$) Verification
Applying the 3-step minimal cover algorithm:
1. Decomposed all right-hand sides into singleton attributes.
2. Proved all composite determinant attributes are strictly non-extraneous.
3. Eliminated redundant dependencies implied by transitive chains.
4. Calculated attribute closures, proving that for every chosen primary key, $PK^+ = R$.

Full mathematical derivations and closure steps are documented in [reports/minimal_cover_analysis.md](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_005_key_fd_analysis/reports/minimal_cover_analysis.md).

---

## 6. Downstream Normalization Roadmap (Handoff to TASK-006)

TASK-005 establishes the formal dependency foundation for **TASK-006: Relational Database Normalization**. The dependency analysis reveals specific normal form violations in the unnormalized relations:

### 6.1 Second Normal Form (2NF) Violations
- **`Master_Telemetry_Observation`:** Under the minimal natural composite candidate key $\{ \text{batch\_id}, \text{timestamp} \}$, non-key batch and product master data depend on a proper subset of the key:
  $$\text{batch\_id} \to \{ \text{product\_id}, \text{product\_name}, \text{product\_type}, \text{manufactured\_date}, \text{expiry\_date} \}$$
  Because $\text{batch\_id} \subset \{ \text{batch\_id}, \text{timestamp} \}$ and the dependents are non-prime attributes, this constitutes an explicit 2NF violation.
- **Decomposition Requirement in TASK-006:** All 14 cached batch/product/facility master columns must be decomposed out of `Master_Telemetry_Observation`, leaving only core environmental readings and normalized foreign keys.

### 6.2 Third Normal Form (3NF) Violations
- **`Facilities`:** Transitive dependency chain:
  $$\text{location\_id} \to \text{pincode} \to \{ \text{district}, \text{state} \}$$
  Non-key attribute `pincode` determines non-key attributes `district` and `state`. In TASK-006, this postal hierarchy should be decomposed into a normalized postal lookup table.
- **`CPIS_Results`:** Transitive dependency chain:
  $$\text{cpis\_id} \to \text{cpis\_value} \to \{ \text{cpis\_tier}, \text{recommendation} \}$$
  Numerical score determines risk tier and disposition. To be normalized into reference scoring bands.
- **`MKT_Results`:** Transitive formulaic dependency:
  $$\text{batch\_id} \to \text{mkt\_celsius} \to \text{mkt\_kelvin}$$
  Kelvin temperature is functionally determined by Celsius temperature ($T_K = T_C + 273.15$). In physical design, this will be represented via virtual/computed columns or views rather than redundant storage.
- **`BRPE_Results`:** Transitive rule mapping $\text{rule\_id} \to \text{relationship\_type}$, and redundant clone attribute $\text{source\_event\_id} \leftrightarrow \text{origin\_incident\_id}$ (100% duplicate).

> [!IMPORTANT]
> **Boundary Confirmation:** None of these table decompositions have been performed in TASK-005. They are formally documented herein to provide the authoritative technical roadmap for TASK-006.

---

## 7. Verification Audit Results

As documented in [task_005_verification.md](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_005_key_fd_analysis/verification/task_005_verification.md), all verification criteria pass unconditionally:

| # | Verification Area | Prescribed Standard | Observed Outcome | Status |
| :-: | :--- | :--- | :--- | :---: |
| **1** | **Entity Coverage** | Exact 18 approved entities from TASK-004 | 18 / 18 approved entities analyzed | **PASS** |
| **2** | **Nomenclature Alignment** | No non-approved entities silently analyzed | Substitutions reconciled; approved entities restored | **PASS** |
| **3** | **Key Minimality** | No proper subset of any candidate key is a superkey | 36 keys evaluated; superkeys formally rejected | **PASS** |
| **4** | **Key Classification** | Distinguish observed vs guaranteed vs provisional | Strict 4-tier evidence grading applied | **PASS** |
| **5** | **Relationship Mapping** | Complete mapping of REL-01 through REL-32 | 32 / 32 relationships mapped | **PASS** |
| **6** | **Historical Exceptions** | FK-07 and FK-09 preserved with original meanings | FK-07 (device namespace) and FK-09 (mfg facility) preserved | **PASS** |
| **7** | **Audit Alignment** | 52/54 full matches documented | 52 passing checks + 2 expected exceptions preserved | **PASS** |
| **8** | **Minimal Cover Derivations**| 3-step reduction algorithm executed | Formal proofs for all 18 entities ($PK^+ = R$) | **PASS** |
| **9** | **Governance Boundaries** | No table decomposition in TASK-005 | Zero tables decomposed; issues flagged for TASK-006 | **PASS** |
| **10**| **Workbook Immutability** | SHA-256: `a1c0579a...` | `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d` | **PASS** |
| **11**| **Git Preservation State** | Clean staging area; zero commits, zero pushes | `git diff --cached` is empty; 0 commits, 0 pushes | **PASS** |

### Execution Environment Audit:
- **Operating System:** Windows 11
- **Host Python Runtime:** Python `3.10.1` (`sys.executable = C:\Users\Priyanka S\AppData\Local\Programs\Python\Python310\python.exe`)
- **Virtual Environment:** `CONDA_PREFIX = None` (Host Python environment utilized per prompt instruction to transparently document runtime deviations; do not claim `frostguard` conda was used).

---

## 8. Source Checksum and Git Preservation Confirmation

- **Authoritative Source Dataset:** [FROSTGUARD_Master_FINAL_v3 (1).xlsx](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3%20(1).xlsx)
- **Verified SHA-256 Checksum:** `A1C0579A44773806F101E0B9C43DA7A5E37D81CEDC0A55D466F026CB09F26F5D` (**100% Immutable**)
- **Git Repository State:**
  - Working Directory: `C:/Users/Priyanka S/desktop/DBMS_EL/DBMS_EL`
  - Active Branch: `pavan` @ `909b7fb`
  - Staging Area: Clean (`git diff --cached` returns 0 changes)
  - Commits & Pushes: Zero commits or pushes performed.

---

## 9. Conclusion and Next Steps

The targeted reconciliation of **TASK-005: Candidate Key & Functional Dependency Analysis** is complete, mathematically verified, and fully aligned with the approved TASK-004 conceptual model and earlier audit evidence.

**Recommendation:** **READY FOR FORMAL TASK-005 CLOSURE AND AUTHORIZATION TO PROCEED TO TASK-006: RELATIONAL DATABASE NORMALIZATION.**
