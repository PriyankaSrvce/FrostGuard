# FROSTGUARD — Register of Unresolved Design Decisions & Modelling Alternatives
## (Final Conceptual Consistency Edition)

- **Task ID:** `TASK-004`
- **Deliverable:** `reports/unresolved_design_decisions.md`
- **Phase:** Phase 2 — Conceptual Database Modelling
- **Date:** 2026-11-24 (Final Consistency Reconciled)
- **Working Directory:** `DBMS_EL/tasks/task_004_conceptual_database_modelling/`

---

## 1. Executive Summary

During the conceptual database modelling phase of **FROSTGUARD**, design choices were evaluated against the authoritative V3 workbook (`FROSTGUARD_Master_FINAL_v3 (1).xlsx`), prior TASK-002 audit evidence, and TASK-003 preprocessing decisions.

In accordance with **Rule J** (Verification & Transparency) and the **Final Conceptual Model Consistency Check**, this register:
1. Distinguishes explicitly documented facts from conceptual inferences and unverified assumptions.
2. Formally evaluates alternative design paths for unresolved structures while preserving decision ownership.
3. Explicitly affirms that **Decision Ownership for Manufacturer (FK-09)** rests with business/domain confirmation and conceptual design approval. TASK-005 may analyze keys under the working structure, but must not silently decide the business meaning of `Manufacturer`.
4. Evaluates the **Equipment Supertype** hierarchy using distinct device identifier metrics ($0/195$ distinct devices, $0.0\%$), noting that observed namespace separation does not by itself establish a universal hardware classification rule.
5. Clarifies that **Storage_Zone** is classified as a `DEPENDENT_ENTITY`, reserving formal identification dependency and weak entity status for candidate key analysis in `TASK-005`.
6. Reconciles **BRPE In-Transit Shipment Counts** ($1,488$ direct shipment-linked in-transit assessments referencing $461$ unique shipments; $4,960$ assessments with null `shipment_id` classified as not shipment-linked), explaining the origin of the earlier $1,000$ count.

---

## 2. Decision Register

### Decision D-01: Manufacturer Entity Resolution (`FK-09` / `FIND-01`)

#### 1. Problem Statement & Empirical Facts
The authoritative V3 workbook does not contain a dedicated `Manufacturers` worksheet. In `Products`, the column `manufacturer_id` contains values $\{1, 2, 3, 4, 7, 8\}$. When evaluated against `Facilities` filtered by `location_type == 'manufacturer'` (location IDs $1..5$), only **$13 / 16$ products match ($81.25\%$, check `FK-09`)**:
- Products 1–11, 15, 16 map to manufacturer facilities 1–4.
- Product 14 (`Oxytocin Injection`, `manufacturer_id = 7`) maps to `GMSD Mumbai Depot` (`location_type = 'hub'`).
- Products 12 and 13 (`Insugen-R`, `Basalog`, `manufacturer_id = 8`) map to `GMSD Kolkata Central` (`location_type = 'hub'`).
- Facility 5 (`Biocon Biologics Park`, `location_type = 'manufacturer'`) is unreferenced.
- Raw set inclusion check `FK-08` against all `Facilities.location_id` ($1..50$) passed $100.0\%$ ($16 / 16$).

#### 2. Evaluation of Alternatives

| Dimension | Option A: Dedicated `Manufacturer` Entity (Recommended) | Option B: `Facility` Role / Subtype (Implementation Alternative) |
| :--- | :--- | :--- |
| **Conceptual Model** | Introduce a distinct entity `Manufacturer` representing the legal pharmaceutical corporation/licensee, possessing a 1:N relationship with `Facility` (manufacturing plants) and 1:N with `Product`. | Model `Facility` as the sole universal location entity. `Manufacturer` is treated as a specialized role or subtype of `Facility`, allowing products to reference facilities directly. |
| **Real-World Semantics** | High fidelity: separates corporate entities (e.g., Serum Institute, Bharat Biotech, Biocon) from physical manufacturing physical plants or depot packaging suites. | Pragmatic: reflects the empirical workbook structure where location IDs 7 and 8 (Government Medical Stores Depots) operate licensed vaccine repackaging/distribution units. |
| **Downstream Impact** | Requires introducing a 6- or 8-row `Manufacturers` table in MySQL (`manufacturer_id, name, corporate_headquarters, operating_facility_id`) during Phase 4 implementation. | Requires relaxing the foreign key in MySQL: `Products(manufacturer_id) REFERENCES Facilities(location_id)` without a `CHECK (location_type = 'manufacturer')`. |
| **Governance & Decision Ownership** | **REQUIRES BUSINESS/DOMAIN CONFIRMATION & CONCEPTUAL DESIGN APPROVAL**. TASK-005 may use the selected conceptual structure for key analysis, but must not silently decide the business meaning of Manufacturer. | **FULLY DOCUMENTED IMPLEMENTATION FALLBACK**. Remains intact if business stakeholders reject introducing a separate entity. |

#### 3. Recommendation & Preservation
- **Recommendation:** Maintain Option A as the preferred conceptual proposal while preserving Option B. Both alternatives remain fully documented.
- **Decision Ownership:** The final choice requires business/domain confirmation. TASK-005 is authorized to perform functional dependency and key analysis under the working conceptual model, but cannot alter or finalize the real-world organizational meaning of `Manufacturer`.
- **Status:** **UNRESOLVED — PRESERVED FOR BUSINESS CONFIRMATION / TASK-005 REVIEW**.

---

### Decision D-02: Equipment Hardware Architecture & Namespace Separation (`FK-07` / `FIND-11`)

#### 1. Problem Statement & Recalculated Identifier Overlap
The audit established that two completely disjoint equipment ID namespaces exist across the dataset:
- `Master_Observations.device_id`: **12 distinct identifiers** (`DEV-TEL-01` to `DEV-TEL-12`).
- `Sensor_Events.device_id`: **183 distinct serial identifiers** (`DEV-LOGGER-01-0001` to `DEV-LOGGER-12-0018`).
- **Namespace Overlap Calculation:**
  - Intersection of the two identifier sets: **0 device identifiers**.
  - Total distinct device identifiers compared (Union): **195 distinct device identifiers**.
  - Overlap rate: **$0 / 195 = 0.0\%$**.
  - *(Note: Earlier reports cited $0 / 10,000$ using observation rows as the denominator; the correct metric evaluates distinct physical hardware units).*

#### 2. Supertype Architecture Evaluation
- **Supertype:** Abstract entity `Equipment`, generalizing physical electronic monitoring hardware.
- **Subtypes:**
  - `Telemetry_Gateway`: Associated with stationary warehouse zones, streaming ambient multi-sensor readings at regular 180-minute intervals.
  - `Incident_Logger`: Associated with discrete breach events, recording thermal excursion parameters.
- **Disjointness Analysis:**
  - *Empirically:* 100% disjoint in the current dataset ($0 / 195$ distinct device identifiers).
  - *Conceptually:* Modeled as **Disjoint (`d`)**, as gateway units and event loggers perform distinct hardware roles in the current architecture.
  - *Qualification:* **Observed namespace separation does not by itself establish a universal hardware classification rule.** In broader industrial IoT practice, multi-role devices or hybrid gateway-loggers could exist.
- **Completeness Analysis:**
  - Modeled as **Partial Specialization (`p`)**, NOT Total Specialization.
  - *Rationale:* We cannot assume total completeness because other cold-chain equipment categories (e.g., vehicle GPS transponders, mobile dry-ice dataloggers, handheld inspection scanners) may be introduced without belonging to either `Telemetry_Gateway` or `Incident_Logger`.
- **Status:** **INCORPORATED AS ABSTRACT SUPERTYPE WITH PARTIAL DISJOINT SPECIALIZATION**.

---

### Decision D-03: Representation of Periodic Telemetry vs. Sensor Breach Incidents

#### 1. Problem Statement & Empirical Distinctions
Are `Master_Observations` (10,000 readings) and `Sensor_Events` (183 incidents) two views of the same phenomenon, or distinct operational entities?
- **Sampling Frequency:** `Master_Observations` has a rigid 180-minute regular sampling interval (40 readings per batch). `Sensor_Events` records asynchronous breach events with variable durations (15 to 480 minutes).
- **Batch Coverage:** Telemetry monitors 250 root batches (50.0% of batches). Sensor breach events cover incident locations affecting batches dynamically.
- **Chronology:** `Sensor_Events` contains 7 events occurring in July 2024 past the nominal June 30 snapshot (`FIND-02`), whereas `Master_Observations` terminates at `2024-06-30`.

#### 2. Conceptual Resolution
- Model **`Master_Telemetry_Observation`** as a time-series operational sensing entity capturing background environmental conditions for Arrhenius MKT calculations.
- Model **`Sensor_Breach_Event`** as an asynchronous operational incident entity capturing environmental alarms and acting as the root catalyst for risk propagation (`BRPE_Result`).
- **Status:** **CONFIRMED & RESOLVED**.

---

### Decision D-04: Batch Movement Lifecycle vs. Multi-Leg Transit Overlap (`FIND-09`)

#### 1. Problem Statement & Empirical Facts
In `Shipments`, 430 batches account for 1,000 transit legs. For 37 pairs of subsequent shipment legs, the departure timestamp of Leg $N+1$ precedes the arrival timestamp of Leg $N$ (`FIND-09`). Furthermore, all 1,000 shipment rows record `origin_location = Batches.current_location`.

#### 2. Conceptual Resolution
- Model `Shipment` as an associative operational movement entity linking `Batch`, `Origin Facility/Zone`, `Destination Facility/Zone`, and `Vehicle`.
- Formulate Business Rule **`BR-09` (Sequential Transit Integrity)**: In a live physical supply chain, transit legs must be strictly sequential. The 37 historical overlapping intervals are classified as synthetic simulation artifacts and preserved as immutable historical data.
- **Status:** **CONFIRMED & RESOLVED**.

---

### Decision D-05: BRPE Relationship Specificity & In-Transit Shipment Reconciliation

#### 1. Problem Statement & Definitive Empirical Audit
`BRPE_Results` contains 6,448 propagation assessments. Prior documentation contained conflicting references to "1,000 in-transit assessments" vs. 1,488 non-null shipment assessments.
Direct inspection of `BRPE_Results`, `Shipments`, and TASK-002 referential check `FK-38` definitively establishes:
1. **Total Non-Null `shipment_id` Rows:** Exactly **1,488 rows** in `BRPE_Results`.
2. **Total Null `shipment_id` Rows:** Exactly **4,960 rows** in `BRPE_Results` ($76.92\%$).
3. **Distribution by `relationship_type`:**
   - **`direct` ($4,996$ total rows):**
     - **Shipment-Linked In-Transit Assessments:** **1,488 rows** have non-null `shipment_id`. These reference **461 distinct shipments** out of the 1,000 shipments in `Shipments`.
     - **Direct Not Shipment-Linked Assessments:** **3,508 rows** have `shipment_id IS NULL` (described strictly as not shipment-linked; null shipment references must not be automatically classified as stationary exposure).
     - **Synthetic Evidence:** Exactly **0 rows** in `BRPE_Synthetic_Evidence`.
   - **`co_located` ($819$ total rows):**
     - **In-Transit Assessments:** Exactly **0 rows** have non-null `shipment_id` ($100\%$ null).
     - **Not Shipment-Linked:** All **819 rows** have `shipment_id IS NULL`.
     - **Synthetic Evidence:** Supported strictly and exclusively by `BRPE_Synthetic_Evidence` ($819 	imes 2 = 1,638$ rows).
   - **`split_child` ($633$ total rows):**
     - **In-Transit Assessments:** Exactly **0 rows** have non-null `shipment_id` ($100\%$ null).
     - **Not Shipment-Linked:** All **633 rows** have `shipment_id IS NULL`.
     - **Synthetic Evidence:** Exactly **0 rows** in `BRPE_Synthetic_Evidence`.

#### 2. Reconciliation of the Earlier "1,000" Count
- **Finding:** The number **1,000** represents the **total row count of the `Shipments` worksheet** (1,000 transit legs). An earlier draft mistakenly conflated the total number of shipments in the dataset with the number of in-transit assessments in `BRPE_Results`.
- **True In-Transit Count:** Exactly **1,488 assessments** in `BRPE_Results` are in-transit assessments, referencing 461 unique shipments (meaning multiple batch lots can be assessed against a single transport shipment leg).
- **Precise Definition of In-Transit Assessment:**
  An assessment record in `BRPE_Results` where cold-chain breach exposure occurred while the batch was in physical transit between an origin and destination facility, formally identified by having a non-null `shipment_id` referencing `Shipments.shipment_id` under `rule_id == 'BRPE-DIR-01'` and `relationship_type == 'direct'`.

#### 3. Conceptual Cardinality & Participation Rules
- **Shipment to BRPE_Result (`REL-28`):** Conditional/Optional. Applicable strictly to in-transit direct assessments (1,488 rows). Minimum participation is 0; maximum is 1.
- **BRPE_Result to BRPE_Synthetic_Evidence (`REL-30`):** Conditional/Optional. Applicable strictly and exclusively to co-located assessments (819 rows). Minimum participation is 0 (for direct and split-child); exact participation is 2 for co-located assessments.
- **Core Entities (`Storage_Zone`, `Sensor_Breach_Event`, `assessed_batch_id`, `origin_batch_id`):** 100% Mandatory across all 6,448 assessments.
- **Status:** **CONFIRMED & FORMALIZED**.

---

### Decision D-06: Storage_Zone Conceptual Classification & Key Reservation

#### 1. Problem Statement
Should `Storage_Zone` be formally designated as a "weak entity" at the conceptual level?

#### 2. Conceptual Resolution & Boundaries
- `Storage_Zone` is classified as a **`DEPENDENT_ENTITY`**, acknowledging its operational and locational containment within a parent `Facility` (102 zones across 50 facilities; 100% composite foreign key inclusion).
- **Boundary Restriction:** It is **NOT formally designated as a weak entity** at the conceptual modelling stage because identification dependency (whether a zone requires `facility_id` as part of its primary key or possesses a standalone surrogate key) has not been formally analyzed.
- **Reservation for TASK-005:** The determination of whether `Storage_Zone` is an identified weak entity, its candidate key structure (`(facility_id, zone_id)` vs `zone_id`), and identifying relationship status are **strictly reserved for TASK-005**.
- **Status:** **CONFIRMED & BOUNDED**.

---

### Decision D-07: Classification of Derived Stability and Risk Results

#### 1. Problem Statement
Should derived metrics (`CPIS_Results`, `ERSL_Results`, `MKT_Results`, `BRPE_Results`) be modeled as attributes of `Batch` or as distinct conceptual entities?

#### 2. Conceptual Evaluation
- **1-to-1 Snapshot Results (`CPIS_Results`, `ERSL_Results`, `MKT_Results`):**
  - While each batch currently has exactly one row in each table (500 rows each), merging them into `Batch` would violate point-in-time snapshot evaluation semantics (evaluated as of historical date `2024-06-30`).
  - Freshly manufactured batches or operational systems would have 0 results prior to engine execution (provisional 0..1 participation).
  - Furthermore, `MKT_Results` has 250 unobserved batches with null metrics (`mkt_status = 'INSUFFICIENT_DATA'`), and `CPIS_Results` relies on `CPIS_Weight_Configuration`.
- **Conceptual Resolution:** Model all four as distinct **Derived Analytical Result Entities**, clearly separated from core transactional master data.
- **Status:** **CONFIRMED & RESOLVED**.

---

### Decision D-08: Offline MongoDB Document Linkages (`FIND-14`)

#### 1. Problem Statement
`Shipments.mongo_gps_ref` (1,000 rows) and `Sensor_Events.mongo_raw_ref` (183 rows) contain 24-character hexadecimal BSON ObjectIds referencing external MongoDB collections not bundled in the Excel workbook.

#### 2. Conceptual Resolution
- Model these references as **Loose Cross-Database Polyglot Attributes** (`CHAR(24)` strings) rather than relational foreign keys.
- Establish the architectural boundary between relational structured data (MySQL) and unstructured telemetry/breadcrumb logs (MongoDB) for Phase 4.
- **Status:** **CONFIRMED & RESOLVED**.
