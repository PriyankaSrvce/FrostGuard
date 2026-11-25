# FROSTGUARD — Synthetic-Data & Methodology Limitations Assessment

- **Task ID:** `TASK-003`
- **Deliverable:** `reports/synthetic_data_limitations.md`
- **Phase:** Phase 2 — Data Quality Assessment & Preprocessing Decisions
- **Authoritative Dataset:** `data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx`
- **Reference Date:** `2024-06-30`

---

## 1. Executive Overview

The **FROSTGUARD V3** dataset is a synthetic-inspired research and demonstration dataset designed to simulate complex multi-factor cold-chain pharmaceutical logistics across India. While the dataset exhibits high internal consistency, rigorous mathematical structure, and realistic physical bounds, it incorporates several intentional synthetic artifacts, generator defects, and boundary conditions that must be transparently understood and preserved rather than mistaken for real-world empirical data or arbitrarily altered.

This document details the synthetic data characteristics, their root causes, and explicit guidance for downstream database design (`TASK-004`), key analysis (`TASK-005`), and normalization (`TASK-006`).

---

## 2. Key Synthetic Data Limitations

### 2.1 Simulated Co-Location & Exposure Evidence (`BRPE_Synthetic_Evidence`)
- **Nature of Evidence:** Worksheet `BRPE_Synthetic_Evidence` contains `1,638` rows generated to provide supporting interval evidence for the `819` co-location risk propagation scenarios in `BRPE_Results`.
- **Structural Pairing:** Each co-location assessment is supported by exactly two evidence rows:
  - Row 1: The breach-originating batch (`batch_role = 'origin'`).
  - Row 2: The co-located at-risk batch (`batch_role = 'assessed'`).
- **Limitation:** These occupancy records were generated backwards by the simulation engine to satisfy the rule condition `exposure_overlap_min >= 30` minutes inside a shared `(facility_id, storage_zone_id)`. They do not represent physical RFID badge scans or IoT warehouse presence logs from an operational facility.
- **Modelling Guidance:** In `TASK-004`, model `BRPE_Synthetic_Evidence` as an analytical supporting audit table linked via `FOREIGN KEY (assessment_id) REFERENCES BRPE_Results(assessment_id) ON DELETE CASCADE`.

### 2.2 Temporal Simulation Flaws & Chronology Artifacts

#### A. Pre-Manufacturing Exposure Timestamps (`FIND-08`)
- **Observed Anomaly:** In `941` out of `6,448` `BRPE_Results` rows (`14.59%`) and `1,252` out of `1,638` `BRPE_Synthetic_Evidence` rows (`76.43%`), the recorded `exposure_start` timestamp occurs **before** the batch's `manufactured_date`.
  - Exactly `819 / 819` co-located assessments exhibit this condition.
  - Exactly `119 / 119` depth-2 split-child assessments exhibit this condition.
  - Exactly `3 / 4,996` direct exposure assessments exhibit this condition.
- **Root Cause:** The synthetic data generator sampled breach event timestamps from a global time distribution (May–July 2024) and assigned co-located batches without enforcing a temporal constraint against individual batch production dates.
- **Handling Rule:** **`DOCUMENT` / `RETAIN`**. Modifying raw exposure dates would distort the duration calculations (`exposure_overlap_min`), invalidate evidence pairing, and alter calculated CPIS/ERSL scores. In downstream Phase 4 analytical views, apply a risk calculation clamping filter:
  $$\text{effective\_exposure\_start} = \max(\text{exposure\_start}, \text{manufactured\_date})$$

#### B. Post-Snapshot Reference Date Leakage (`FIND-02`)
- **Observed Anomaly:** While the dataset's declared snapshot reference date is `2024-06-30`, exactly `245` records occur in July 2024 (up to `2024-07-15`), directly originating from `7` root breach events:
  - `7` `Sensor_Events` (`event_id` 3, 22, 31, 84, 96, 153, 154) occurring between 2024-07-01 and 2024-07-14.
  - `235` derived `BRPE_Results` risk propagation assessments cascading from those 7 root events.
  - `3` derived `CPIS_Results` evaluations (`cpis_id` 24, 314, 421) triggered by those events.
  - Total: $7 + 235 + 3 = 245$ records across the 3 tables.
- **Root Cause:** Simulation engine clock drift that generated 7 root events up to 15 days past the nominal evaluation milestone, which automatically propagated through the downstream risk and scoring pipelines.
- **Handling Rule:** **`DOCUMENT` / `RETAIN`**. Retain all 245 records to preserve relational linkages across events, BRPE assessments, and CPIS scores. In reporting dashboards, parameterize the snapshot window to either include July records or filter strictly to `<= 2024-06-30`.

#### C. Multi-Leg Shipment Dispatch Overlap (`FIND-09`)
- **Observed Anomaly:** For batches undergoing multiple shipment legs, `37` subsequent legs depart before the previous leg has arrived. Furthermore, all `1,000` shipments originate at `Batches.current_location`.
- **Root Cause:** Unconstrained dispatch generator that simulated independent shipment legs without chaining the departure time of Leg $N+1$ to the arrival time of Leg $N$.
- **Handling Rule:** **`DOCUMENT` / `RETAIN`**. Retain historical dispatches as-is. In Phase 4 transactional APIs, enforce sequential dispatch validation via SQL triggers.

#### D. Operational Status Homogeneity
- **Shipment Status:** 100% of shipments (`1,000 / 1,000`) have `shipment_status = 'delivered'`. Zero active dispatches exist in transit, delayed, or cancelled states.
- **Propagation Status:** 100% of risk assessments (`6,448 / 6,448`) have `propagation_status = 'PROPAGATED'`. Zero records represent mitigated or contained incidents.
- **Handling Rule:** **`DOCUMENT`**. In database schema design (`TASK-004`), define flexible MySQL `ENUM` values to accommodate operational workflows during live simulation.

---

## 3. External References & Offline Boundaries

### 3.1 External MongoDB Hex ObjectIds (`FIND-14`)
- **Observed Fields:**
  - `Shipments.mongo_gps_ref`: 1,000 24-character hexadecimal strings (e.g. `6661a1b2c3d4e5f6a7b8c9d0`).
  - `Sensor_Events.mongo_raw_ref`: 183 24-character hexadecimal strings.
- **Boundary Condition:** These values are syntactically valid BSON `ObjectId` representations intended to reference unstructured breadcrumb GPS streams and high-frequency IoT payload logs in an external MongoDB instance. The underlying documents are not bundled inside the Excel file.
- **Handling Rule:** In MySQL relational schema design, store these references as `CHAR(24) NULL`. In Phase 4 Hybrid DBMS implementation, populate mock MongoDB collections matching these keys.

### 3.2 Unverifiable Live DBMS Features
- Worksheet `Data_Quality_Report` asserts live database security features (MySQL Role-Based Access Control, audit logging triggers, write restrictions).
- These features represent architectural specifications for Phase 4 deployment, not properties that can be verified within an offline Excel file.

---

## 4. Formula Reproducibility Assumptions

### 4.1 Arrhenius Mean Kinetic Temperature (MKT)
- Arrhenius MKT calculations in `MKT_Results` rely on the standard activation energy formula:
  $$T_{\text{MKT}} = \frac{-\frac{\Delta H}{R}}{\ln\left(\frac{1}{n} \sum_{i=1}^n e^{-\frac{\Delta H}{R \cdot T_i}}\right)}$$
- The activation energies ($\Delta H$) in `Products` (65.0 to 120.0 kJ/mol) are assumed standard values. While the mathematical implementation matches `100.0%` for all 250 observed batches, the 120-hour duration reflects 40 3-hour reading slots rather than 117 hours of point-to-point elapsed time (`FIND-06`).

### 4.2 Composite Product Integrity Score (CPIS)
- Factor stress calculations (thermal, humidity, light, mechanical, age) use normalized weight profiles. In `Methodology_Notes`, it is explicitly documented that weight configurations represent illustrative mathematical normalizations rather than clinically validated pharmacokinetic models.

---

## 5. Summary Guidelines for Downstream Phases

1. **Rule of Preservation:** Never clean, truncate, or overwrite raw source values to force artificial real-world conformity.
2. **Rule of Traceability:** Every downstream transformation or clamping filter must explicitly cite the corresponding Finding ID (`FIND-01` to `FIND-14`).
3. **Rule of Separation:** Maintain a strict separation between core relational master data (SQL) and unstructured or synthetic evidence (NoSQL/Audit tables).
