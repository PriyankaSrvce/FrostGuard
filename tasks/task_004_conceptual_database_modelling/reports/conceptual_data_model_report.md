# FROSTGUARD — Comprehensive Conceptual Data Model Report
## (Final Conceptual Consistency Reconciled Edition)

- **Task ID:** `TASK-004`
- **Task Name:** Conceptual Database Modelling
- **Phase:** Phase 2 — Conceptual Database Modelling
- **Date:** 2026-11-24 (Final Consistency Reconciled)
- **Working Directory:** `DBMS_EL/tasks/task_004_conceptual_database_modelling/`
- **Authoritative Source Dataset:** [data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3%20(1).xlsx)
- **SHA-256 Checksum:** `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d` (**100% Immutable**)
- **Execution Principle:** *Evidence-grounded conceptualization, rigorous separation of facts vs assumptions, clear real-world semantics, and explicit preservation of design alternatives.*

---

## 1. Executive Summary & Modelling Objective

The primary objective of **TASK-004** is to develop a defensible, mathematically grounded conceptual database model for the **FROSTGUARD** system (*Hybrid SQL–NoSQL Multi-Factor Cold-Chain Batch Integrity and Risk Propagation Intelligence System*).

Building upon the dataset inventory and statistical profiling from **TASK-002** and the data-quality assessment framework from **TASK-003**, this report establishes the formal conceptual entities, semantic relationships, operational business rules, and participation constraints governing the cold chain domain.

### 1.1 Strict Governance & Task Boundaries
In accordance with the project roadmap and permanent working rules:
- **Scope Limit:** This task establishes **entities, relationships, business rules, and conceptual cardinalities only**.
- **Deferred to TASK-005:** Formal candidate-key identification, alternate keys, functional dependency analysis, key minimality, and identification dependency of dependent entities (e.g. `Storage_Zone`).
- **Deferred to TASK-006:** Relational table normalization (1NF, 2NF, 3NF, BCNF) and decomposition of the 18 redundant cached attributes in `Master_Observations`.
- **Deferred to Phase 4:** Physical MySQL DDL generation, column data types, storage engines, indexing, and MongoDB collection definitions.
- **Data Immutability (Rule J):** The authoritative source Excel workbook remains **100% immutable** (`SHA-256: a1c0579a...`). Zero cells or bytes have been altered.

---

## 2. Source Evidence and Audit Foundations

The conceptual model is synthesized directly from verified empirical audit evidence:

```mermaid
flowchart LR
    WB["Authoritative V3 Workbook
(19 Sheets, 21,774 Rows)"] --> T02["TASK-002 Audit
(14 Findings, 54 Planned FK Checks)"]
    T02 --> T03["TASK-003 Quality Assessment
(15 Reconciled Decisions)"]
    T03 --> T04["TASK-004 Conceptual Model
(18 Entities, 30 Domain + 2 IS-A Rel.)"]
    T04 -.-> T05["TASK-005 Keys & FDs
(Next Authorized Stage)"]
```

### Primary Audit Inputs Utilized:
1. **Authoritative Row Reconciliation:** Verified 19 worksheets and 220 columns spanning **21,503 substantive data rows** and **271 system metadata rows** (summing to 21,774 total physical rows, excluding headers).
2. **Referential Integrity Audit:** 52 fully passing referential checks ($100.0\%$), with exactly two documented structural exceptions:
   - `FK-07`: Disjoint device hardware namespaces ($0 / 195$ distinct device identifiers, $0.0\%$ match, `FIND-11`).
   - `FK-09`: Manufacturer location mapping via Facilities ($13 / 16$ products match, $81.25\%$, `FIND-01`).
3. **Confirmed Relational Integrity Scope:** Zero orphan foreign keys confirmed across the defined scope of core transactional entities (`Batches`, `Storage_Zones`, `Shipments`, `Sensor_Events`, `BRPE_Results`, `BRPE_Synthetic_Evidence`).
4. **Physical Measurement Boundaries:** Validated cold-chain sensor distributions across 10,000 observations adhering to WHO TRS 961 Annex 9 and USP <1079>.
5. **Pre-Manufacturing Exposure Timestamps (`FIND-08`):** Identified 941 synthetic exposure assessments preceding batch manufacturing dates, informing the non-imputation rule.
6. **Post-Snapshot Chronology (`FIND-02`):** Identified 245 records occurring in July 2024 past the nominal `2024-06-30` reference date, tracing back to 7 root `Sensor_Events`.

---

## 3. Entity Identification and Structural Classification

Candidate concepts were systematically evaluated against cold-chain domain semantics, referencing [entity_catalogue.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_004_conceptual_database_modelling/reports/entity_catalogue.csv). Exactly **18 domain entities** (including the abstract `Equipment` supertype) are formally recognized.

### 3.1 Fact vs. Assumption Separation Taxonomy
To ensure scientific rigor, descriptions across all entities strictly separate:
- **Documented Facts:** Explicit parameters, counts, or schemas directly recorded in the workbook.
- **Observed Properties:** Empirically verified behaviors, distributions, or referential patterns.
- **Conceptual Inferences:** Logical deductions linking observed data to real-world cold-chain operations.
- **Unverified Assumptions:** Hypotheses or design conventions preserved as open alternatives.

### 3.2 Master Entity Inventory

| Entity Name | Structural Classification | Source Sheet(s) | Business Meaning & Role | Key Attributes | Evidence & Audit Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **`Product`** | `INDEPENDENT_MASTER` | `Products` | Pharmaceutical formulation subject to strict storage temperature and environmental envelopes. | `product_id, name, product_type, nominal_shelf_days, temp_min_celsius, temp_max_celsius, humidity_max_pct, light_max_lux, vibration_max_g, mkt_activation_energy` | `CONFIRMED` (16 products) |
| **`Facility`** | `INDEPENDENT_MASTER` | `Facilities` | Fixed geographic node in the cold-chain distribution network across India (plants, hubs, regional stores, district stores, clinics). | `location_id, name, location_type, state, city, gps_lat, gps_lng, operating_status` | `CONFIRMED` (50 facilities) |
| **`Manufacturer`** | `UNRESOLVED_ENTITY_OR_ROLE` | `Products`, `Facilities` | Commercial or sovereign licensed pharmaceutical entity. Subject to `FK-09` design resolution. | `manufacturer_id, name, corporate_headquarters, operating_facility_id` | `UNRESOLVED_ALTERNATIVE` (Option A Recommendation; decision ownership retained) |
| **`Storage_Zone`** | `DEPENDENT_ENTITY` | `Storage_Zones` | Specific conditioned physical room, chamber, or appliance within a facility (WIC, DF, Cold Room). | `zone_id, facility_id, zone_name, zone_type, temp_range_min, temp_range_max, capacity_liters, status` | `CONFIRMED` (102 zones; dependent entity; identifying status reserved for TASK-005) |
| **`Vehicle`** | `INDEPENDENT_MASTER` | `Vehicles` | Mobile refrigerated transport asset (reefer truck, delivery van) moving shipments between facilities. | `vehicle_id, registration_number, vehicle_type, capacity_vials, temp_control_active, contact_phone` | `CONFIRMED` (50 vehicles) |
| **`Batch`** | `CORE_TRANSACTIONAL` | `Batches` | Distinct manufactured production lot of a drug formulation with defined shelf life and vial quantity. | `batch_id, product_id, manufactured_date, expiry_date, quantity_initial, quantity_current, current_location, current_zone_id, parent_batch_id, batch_status` | `CONFIRMED` (500 lots: 450 root, 50 split) |
| **`Shipment`** | `ASSOCIATIVE_OPERATIONAL` | `Shipments` | Discrete logistics transport movement transferring a batch between origin and destination facility zones. | `shipment_id, batch_id, origin_location, destination_loc, origin_zone_id, dest_zone_id, vehicle_id, departed_at, arrived_at, shipment_status, mongo_gps_ref` | `CONFIRMED` (1,000 transit legs) |
| **`Equipment`** | `ABSTRACT_SUPERTYPE` | `Master_Observations`, `Sensor_Events` | Generalized physical electronic monitoring hardware asset deployed across the cold-chain network. | `device_id, equipment_type, hardware_model, operating_status, calibration_date` | `CONCEPTUAL_SUPERTYPE` (Disjoint, Partial; 0/195 distinct IDs overlap) |
| **`Telemetry_Gateway`** | `HARDWARE_SUBTYPE` | `Master_Observations` | IoT gateway hardware unit associated with a facility storage zone streaming continuous telemetry. | `device_id, gateway_model, installed_facility_id, installed_zone_id, gateway_status` | `CONFIRMED` (12 gateways: `DEV-TEL-*`) |
| **`Incident_Logger`** | `HARDWARE_SUBTYPE` | `Sensor_Events` | Digital parameter data logger hardware unit linked to cold-chain excursion alarms and breach recording. | `device_id, logger_serial, logger_model, calibration_date, logger_status` | `CONFIRMED` (183 loggers: `DEV-LOGGER-*`) |
| **`Master_Telemetry_Observation`** | `TIME_SERIES_OBSERVATION` | `Master_Observations` | Periodic physical sensor reading captured every 180 minutes monitoring batch ambient environment. | `observation_id, timestamp, batch_id, location_id, zone_id, device_id, temperature_c, humidity_pct, light_lux, shock_g, excursion flags` | `CONFIRMED` (10,000 readings across 250 batches) |
| **`Sensor_Breach_Event`** | `OPERATIONAL_INCIDENT` | `Sensor_Events` | Detected environmental excursion incident where physical parameters breached safety limits in a zone. | `event_id, device_id, location_id, zone_id, event_type, detected_at, resolved_at, duration_minutes, peak_value, severity_level, mongo_raw_ref` | `CONFIRMED` (183 breach incidents) |
| **`CPIS_Weight_Configuration`** | `CONFIGURATION_REFERENCE` | `CPIS_Weight_Config` | Product-specific factor stress weighting coefficients utilized to compute composite integrity scores. | `weight_config_id, product_id, thermal_weight, humidity_weight, light_weight, mechanical_weight, age_weight, formula_version` | `CONFIRMED` (16 configs; weights sum to 1) |
| **`CPIS_Result`** | `DERIVED_ANALYTICAL_RESULT` | `CPIS_Results` | Evaluated Composite Product Integrity Score for a batch at reference snapshot date (`2024-06-30`). | `cpis_id, batch_id, product_id, weight_config_id, stress scores, cpis_value, cpis_tier, recommendation, triggered_by_event, computed_at` | `CONFIRMED` (500 evaluations; formula verified) |
| **`ERSL_Result`** | `DERIVED_ANALYTICAL_RESULT` | `ERSL_Results` | Computed Effective Remaining Shelf Life for a batch, penalizing shelf days based on accumulated stress. | `batch_id, product_id, manufactured_date, expiry_date, original_remaining_days, penalty_days, ersl_days, batch_status` | `CONFIRMED` (500 evaluations; 100% verified) |
| **`MKT_Result`** | `DERIVED_ANALYTICAL_RESULT` | `MKT_Results` | Mean Kinetic Temperature integrated across time-series telemetry for batches with digital sensor logs. | `batch_id, product_id, mkt_celsius, mkt_kelvin, arithmetic_mean_c, reading_count, duration_hours, mkt_status` | `CONFIRMED` (250 VALID, 250 INSUFFICIENT) |
| **`BRPE_Result`** | `DERIVED_ASSESSMENT` | `BRPE_Results` | Evaluated risk propagation assessment estimating breach impact from an incident on target batches. | `assessment_id, source_event_id, origin_incident_id, origin_batch_id, assessed_batch_id, parent_batch_id, shipment_id, facility/zone IDs, relationship_type, path_length, risk_score` | `CONFIRMED` (6,448 assessments; 1,488 in-transit) |
| **`BRPE_Synthetic_Evidence`** | `EVIDENCE_PROVENANCE` | `BRPE_Synthetic_Evidence` | Simulated paired occupancy interval logs demonstrating temporal co-presence in a shared zone. | `synthetic_evidence_id, assessment_id, source_event_id, batch_id, facility_id, storage_zone_id, batch_role, occupancy_start, occupancy_end, overlap_minutes` | `CONFIRMED` (1,638 rows; 819 pairs) |

---

## 4. Relationship Analysis & Semantic Mappings

Relationships were systematically catalogued from empirical foreign keys, business associations, and structural hierarchies in [relationship_catalogue.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_004_conceptual_database_modelling/reports/relationship_catalogue.csv).

### 4.1 Cardinality & Participation Reassessment
To avoid confusing observed dataset properties with permanent conceptual database constraints:
- **Observed Cardinality:** The empirical relationship ratio detected in the authoritative V3 workbook.
- **Proposed Conceptual Cardinality:** The generalized real-world domain cardinality.
- **Participation Status:**
  - `CONFIRMED`: Backed by structural invariants, composite identifiers, or explicit business rules.
  - `INFERRED`: Derived from operational supply chain logic where observed data represents a fully utilized snapshot (e.g. all vehicles dispatched, all products batched).
  - `PROVISIONAL`: Designated where snapshot evaluations or specific propagation subtypes constrain participation (e.g. Batch-to-Results 1:1, BRPE-to-Shipment 0..1).

### 4.2 Comprehensive Relationship Catalogue

| Rel ID | Relationship Name | Entity A | Entity B | Observed Card. | Proposed Conceptual Card. | Explicit Rule? | Participation Status | Provisional? | Semantic Meaning & Governance Notes |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`REL-01`** | `Product_Manufactured_By` | Product | Manufacturer | Many-to-One (16:6) | Many-to-One (N:1) | YES (`BR-17`) | `INFERRED` | **YES** | Product formulated by licensed manufacturer. Decision ownership requires business confirmation. |
| **`REL-02`** | `Product_Has_CPIS_Config` | Product | CPIS_Weight_Configuration | One-to-One (16:16) | One-to-One (1:1) | YES (`BR-12`) | `CONFIRMED` | NO | Bijective 1:1 configuration profile defining factor stress weights per formulation. |
| **`REL-03`** | `Product_Produced_As_Batch` | Product | Batch | One-to-Many (16:500) | One-to-Many (1:N) | YES (`BR-07`) | `INFERRED` | **YES** | Product manufactured as lots. Conceptual min participation for Product is 0 (unbatched). |
| **`REL-04`** | `Facility_Houses_Zones` | Facility | Storage_Zone | One-to-Many (50:102) | One-to-Many (1:N) | YES (`BR-11`) | `CONFIRMED` | NO | Facility contains 1..N conditioned zones. Identifying relationship status reserved for TASK-005. |
| **`REL-05`** | `Batch_Stored_At_Facility` | Facility | Batch | One-to-Many (50:500) | One-to-Many (1:N) | YES (`BR-11`) | `CONFIRMED` | NO | Facility currently houses 0..N batches; batch currently resides at 1 location. |
| **`REL-06`** | `Batch_Assigned_To_Zone` | Storage_Zone | Batch | One-to-Many (102:500) | One-to-Many (1:N) | YES (`BR-11`) | `CONFIRMED` | NO | Storage zone currently holds 0..N batches; batch occupies 1 conditioned zone. |
| **`REL-07`** | `Batch_Recursive_Lineage` | Batch | Batch | One-to-Many (46:50) | One-to-Many (1:N) | YES (`BR-06`) | `CONFIRMED` | NO | Parent lot partitions into 0..N child lots with vial quantity conservation. |
| **`REL-08`** | `Shipment_Transports_Batch` | Batch | Shipment | One-to-Many (430:1000) | One-to-Many (1:N) | YES (`BR-08`) | `CONFIRMED` | NO | Batch transported across 0..N shipment legs; shipment moves 1 batch lot. |
| **`REL-09`** | `Shipment_Originates_At_Facility` | Facility | Shipment | One-to-Many (50:1000) | One-to-Many (1:N) | YES (`BR-08`) | `CONFIRMED` | NO | Shipment departs from exactly 1 dispatching origin facility. |
| **`REL-10`** | `Shipment_Delivers_To_Facility` | Facility | Shipment | One-to-Many (50:1000) | One-to-Many (1:N) | YES (`BR-08`) | `CONFIRMED` | NO | Shipment arrives at exactly 1 receiving destination facility. |
| **`REL-11`** | `Shipment_Originates_At_Zone` | Storage_Zone | Shipment | One-to-Many (102:1000) | One-to-Many (1:N) | YES (`BR-11`) | `CONFIRMED` | NO | Shipment loaded from exactly 1 origin storage zone. |
| **`REL-12`** | `Shipment_Delivers_To_Zone` | Storage_Zone | Shipment | One-to-Many (102:1000) | One-to-Many (1:N) | YES (`BR-11`) | `CONFIRMED` | NO | Shipment unloaded into exactly 1 receiving storage zone. |
| **`REL-13`** | `Shipment_Transported_By_Vehicle` | Vehicle | Shipment | One-to-Many (50:1000) | One-to-Many (1:N) | YES (`BR-08`) | `INFERRED` | **YES** | Vehicle executes dispatches. Conceptual min participation for Vehicle is 0 (idle vehicle). |
| **`REL-14`** | `Gateway_Stationed_At_Zone` | Storage_Zone | Telemetry_Gateway | One-to-Many (12:12) | One-to-Many (1:N) | YES (`BR-10`) | `CONFIRMED` | NO | Storage zone houses 0..N telemetry gateways; gateway assigned to 1 zone. |
| **`REL-15`** | `Observation_Monitors_Batch` | Batch | Master_Telemetry_Observation | One-to-Many (250:10000) | One-to-Many (1:N) | YES (`BR-14`) | `CONFIRMED` | NO | Telemetry monitors active batch; 250 batches monitored (40 readings each). |
| **`REL-16`** | `Observation_Streamed_By_Gateway` | Telemetry_Gateway | Master_Telemetry_Observation | One-to-Many (12:10000) | One-to-Many (1:N) | YES (`BR-10`) | `CONFIRMED` | NO | Reading streamed by stationary gateway unit (DEV-TEL-01..12). |
| **`REL-17`** | `Observation_Occurs_At_Zone` | Storage_Zone | Master_Telemetry_Observation | One-to-Many (12:10000) | One-to-Many (1:N) | YES (`BR-11`) | `CONFIRMED` | NO | Reading records physical ambient context of storage zone. |
| **`REL-18`** | `Event_Recorded_By_Logger` | Incident_Logger | Sensor_Breach_Event | One-to-One (183:183) | One-to-Many (1:N) | YES (`BR-10`) | `INFERRED` | **YES** | Breach recorded by digital logger. Conceptual cardinality is 1:N over device lifecycle. |
| **`REL-19`** | `Event_Occurs_At_Zone` | Storage_Zone | Sensor_Breach_Event | One-to-Many (102:183) | One-to-Many (1:N) | YES (`BR-11`) | `CONFIRMED` | NO | Excursion incident takes place within designated facility storage zone. |
| **`REL-20`** | `Batch_Evaluated_In_CPIS` | Batch | CPIS_Result | One-to-One (500:500) | One-to-One (1:1) / (1:N) | YES (`BR-12`) | `PROVISIONAL` | **YES** | Snapshot integrity score evaluation. Provisional 0..1 min participation for Batch. |
| **`REL-21`** | `CPIS_Result_Uses_Config` | CPIS_Weight_Configuration | CPIS_Result | One-to-Many (16:500) | One-to-Many (1:N) | YES (`BR-12`) | `CONFIRMED` | NO | Evaluation applies product-specific factor stress weighting coefficients. |
| **`REL-22`** | `CPIS_Triggered_By_Event` | Sensor_Breach_Event | CPIS_Result | One-to-Many (183:80) | One-to-Many (1:N) | NO (Heuristic) | `INFERRED` | NO | Score recalculation triggered by breach event (80 batches) or scheduled periodic run. |
| **`REL-23`** | `Batch_Evaluated_In_ERSL` | Batch | ERSL_Result | One-to-One (500:500) | One-to-One (1:1) / (1:N) | YES (`BR-13`) | `PROVISIONAL` | **YES** | Effective remaining shelf life assessment. Provisional 0..1 min participation for Batch. |
| **`REL-24`** | `Batch_Evaluated_In_MKT` | Batch | MKT_Result | One-to-One (500:500) | One-to-One (1:1) / (1:N) | YES (`BR-14`) | `PROVISIONAL` | **YES** | Arrhenius kinetic temperature evaluation (250 VALID, 250 INSUFFICIENT_DATA). |
| **`REL-25`** | `BRPE_Evaluates_Breach_Event` | Sensor_Breach_Event | BRPE_Result | One-to-Many (183:6448) | One-to-Many (1:N) | YES (`BR-15`) | `CONFIRMED` | NO | Root breach event initiating risk propagation assessment graph. |
| **`REL-26`** | `BRPE_Assesses_Target_Batch` | Batch | BRPE_Result | One-to-Many (500:6448) | One-to-Many (1:N) | YES (`BR-15`) | `CONFIRMED` | NO | Assesses resulting risk score for target exposed batch lot. |
| **`REL-27`** | `BRPE_Identifies_Origin_Batch` | Batch | BRPE_Result | One-to-Many (500:6448) | One-to-Many (1:N) | YES (`BR-15`) | `CONFIRMED` | NO | Traces back to primary catalyst batch initiating breach excursion. |
| **`REL-28`** | `BRPE_Linked_To_Shipment` | Shipment | BRPE_Result | One-to-Many (461:1488) | One-to-Many (1:N) | YES (`BR-08`) | `CONDITIONAL` | **YES** | Shipment-linked in-transit breach assessments (1,488 rows, 461 shipments) link to active transport shipment leg; 3,508 direct assessments with null shipment_id are not shipment-linked. |
| **`REL-29`** | `BRPE_Occurs_At_Facility_Zone` | Storage_Zone | BRPE_Result | One-to-Many (102:6448) | One-to-Many (1:N) | YES (`BR-11`) | `CONFIRMED` | NO | Exposure assessment occurred within designated facility storage zone. |
| **`REL-30`** | `BRPE_Supported_By_Evidence` | BRPE_Result | BRPE_Synthetic_Evidence | One-to-Two (819:1638) | One-to-Many (1:2) | YES (`BR-15`) | `CONDITIONAL` | **YES** | Supported strictly and exclusively for co-located assessments (819 pairs); 0 for direct/split. |
| **`REL-31`** | `Equipment_Specializes_As_Gateway` | Equipment | Telemetry_Gateway | One-to-One (12:12) | IS-A Specialization | YES (`BR-10`) | `CONFIRMED` | NO | Disjoint, partial generalization hierarchy from Equipment supertype to Gateway. |
| **`REL-32`** | `Equipment_Specializes_As_Logger` | Equipment | Incident_Logger | One-to-One (183:183) | IS-A Specialization | YES (`BR-10`) | `CONFIRMED` | NO | Disjoint, partial generalization hierarchy from Equipment supertype to Logger. |

---

## 5. Business Rules Register & System Invariants

The conceptual data model formally enforces **17 fundamental business rules** documented in [business_rules_register.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_004_conceptual_database_modelling/reports/business_rules_register.csv):

```mermaid
mindmap
  root((FROSTGUARD Business Rules))
    Physical Envelopes
      BR-01 Storage Temperature Bounds
      BR-02 Relative Humidity Upper Bound
      BR-03 Ambient Light Protection
      BR-04 Mechanical Shock Limits
      BR-05 Master Excursion Disjunction
    Supply Chain Logistics
      BR-06 Batch Vial Conservation
      BR-07 Shelf-Life Precedence
      BR-08 Shipment Precedence
      BR-09 Sequential Transit Integrity
      BR-11 Facility Zone Structural Coupling
    Hardware & Architecture
      BR-10 Hardware Namespace Separation
      BR-16 External MongoDB Loose Coupling
      BR-17 Manufacturer Policy
    Quality & Stability Algorithms
      BR-12 CPIS Weight Sum Normalization
      BR-13 ERSL Non-Negativity
      BR-14 Arrhenius MKT Availability
      BR-15 Synthetic Co-Location Pairing
```

---

## 6. Deep-Dive Resolution of Mandatory Modelling Issues

### 6.1 Manufacturer Modelling & FK-09 Resolution
- **Observed Discrepancy:** In `Products`, `manufacturer_id` contains values $\{1, 2, 3, 4, 7, 8\}$. While IDs 1–4 map to facilities with `location_type = 'manufacturer'`, IDs 7 and 8 resolve to hub depots (`GMSD Mumbai Depot`, `GMSD Kolkata Central`), and facility 5 (`Biocon Biologics Park`) is unreferenced.
- **Evaluation of Alternatives:**
  - **Option A (Dedicated `Manufacturer` Entity — Recommended):** Models a distinct legal entity representing the pharmaceutical corporation, possessing a 1:N relationship with `Facility` (manufacturing plants) and 1:N with `Product`.
  - **Option B (Facility Subtype / Role — Implementation Fallback):** Avoids adding a new table; allows `Products.manufacturer_id` to reference `Facilities.location_id` directly, recognizing that Indian GMSD depots house state packaging/distribution suites.
- **Decision Ownership Clarification:** **The final choice requires business/domain confirmation and conceptual design approval.** TASK-005 may use the selected conceptual structure for candidate key and functional dependency analysis, but must not silently decide or finalize the business meaning of `Manufacturer`.

### 6.2 Equipment Supertype Architecture (`FK-07` / `FIND-11`)
- **Observed Separation:** `DEV-TEL-*` (12 distinct gateways) vs. `DEV-LOGGER-*` (183 distinct loggers).
  - Identifier intersection: **0 device identifiers**.
  - Total distinct devices compared (union): **195 device identifiers**.
  - Namespace overlap rate: **$0 / 195 = 0.0\%$**.
  - *(Corrected from the 10,000 observation rows denominator).*
- **Supertype Hierarchy:**
  - Abstract entity **`Equipment`** generalizes monitoring hardware.
  - Subtypes **`Telemetry_Gateway`** and **`Incident_Logger`** specialize the entity.
- **Disjointness & Completeness:**
  - Modeled as **Disjoint (`d`)**: Empirically 100% disjoint in the dataset ($0/195$).
  - **Qualification:** Observed namespace separation does not by itself establish a universal hardware classification rule; hardware convergence remains possible in broader industry deployments.
  - Modeled as **Partial Specialization (`p`)**: Allows future equipment categories (e.g., vehicle GPS transponders, dry-ice dataloggers) without forcing them into gateway or logger subtypes.

### 6.3 Storage_Zone Classification Qualification
- `Storage_Zone` is classified as a **`DEPENDENT_ENTITY`**, acknowledging its operational and locational containment within a parent `Facility` (102 zones across 50 facilities; 100% composite foreign key inclusion).
- **Boundary Restriction:** It is **NOT formally designated as a weak entity** at the conceptual modelling stage because identification dependency (whether a zone requires `facility_id` as part of its primary key or possesses a standalone surrogate key) has not been formally analyzed.
- **Reservation for TASK-005:** The determination of whether `Storage_Zone` is an identified weak entity, its candidate key structure (`(facility_id, zone_id)` vs `zone_id`), and identifying relationship status are **strictly reserved for TASK-005**.

### 6.4 Telemetry Observations vs. Sensor Breach Incidents
- **Distinct Phenomena:** Periodic scheduled telemetry (`Master_Telemetry_Observation`, 10,000 readings at 180-min intervals) represents continuous background monitoring across 250 batches. In contrast, `Sensor_Breach_Event` (183 records) represents discrete alarm excursions.
- **Resolution:** Modeled as separate operational entities. `Sensor_Breach_Event` acts as the root catalyst for `BRPE_Result` risk evaluations, while `Master_Telemetry_Observation` provides the time series for `MKT_Result`.

### 6.5 Batch Lifecycle, Multi-Leg Shipments & Dispatch Overlap (`FIND-09`)
- **Observed Anomaly:** 37 pairs of subsequent shipment legs depart before the previous leg arrives in the synthetic dataset.
- **Resolution:** Model `Shipment` as an associative operational movement entity. Preserve historical synthetic overlaps in the raw dataset, while defining Business Rule `BR-09` to enforce sequential dispatch validation on new transactions in live deployments.

### 6.6 BRPE In-Transit Shipment Reconciliation & Evidence Scoping
- **Empirical Audit Breakdown:**
  1. *Total Non-Null `shipment_id` in BRPE_Results:* Exactly **1,488 rows** (referencing **461 distinct shipments** out of 1,000 in `Shipments`).
  2. *Total Null `shipment_id` in BRPE_Results:* Exactly **4,960 rows** ($76.92\%$).
  3. *Breakdown by Propagation Type:*
     - **Direct Exposure ($4,996$ rows):** Exactly **1,488 shipment-linked in-transit assessments** (`shipment_id IS NOT NULL`) and **3,508 assessments not shipment-linked** (`shipment_id IS NULL`). Null shipment references are not automatically classified as stationary exposure. Exactly **0 synthetic evidence records**.
     - **Co-Location Exposure ($819$ rows):** Exactly **0 in-transit assessments** ($100\%$ null shipments). Supported strictly and exclusively by `BRPE_Synthetic_Evidence` ($819 	imes 2 = 1,638$ rows).
     - **Lineage / Split-Child Exposure ($633$ rows):** Exactly **0 in-transit assessments** ($100\%$ null shipments). Exactly **0 synthetic evidence records**.
- **Explanation of Earlier "1,000" Count:**
  The figure 1,000 originated from conflation with the **1,000 total dispatch rows in the `Shipments` worksheet**. The true number of in-transit assessments in `BRPE_Results` is **1,488**.
- **Precise Definition of In-Transit Assessment:**
  An assessment in `BRPE_Results` where cold-chain breach exposure occurred while the batch was in physical transit between an origin and destination facility, formally identified by having a non-null `shipment_id` referencing `Shipments.shipment_id` under `rule_id == 'BRPE-DIR-01'` and `relationship_type == 'direct'`.

---

## 7. Hybrid Architecture & Polyglot Storage Boundaries (`FIND-14`)

The conceptual model establishes a clean architectural boundary between structured relational entities and unstructured document stores:

```mermaid
flowchart LR
    subgraph Relational Master & Transactional Core
        Batch["Batch"]
        Shipment["Shipment
(mongo_gps_ref CHAR 24)"]
        Event["Sensor_Breach_Event
(mongo_raw_ref CHAR 24)"]
        BRPE["BRPE_Result"]
    end

    subgraph NoSQL Document Store (MongoDB)
        GPS["gps_breadcrumbs Collection
(High-Frequency Telemetry Stream)"]
        RawEvents["raw_sensor_events Collection
(IoT Payload JSON Dumps)"]
    end

    Shipment -.->|Loose Pointer| GPS
    Event -.->|Loose Pointer| RawEvents
```

- **Relational Implementation (MySQL):** Hexadecimal strings are stored as `CHAR(24) NULL` attributes. Zero relational foreign key constraints are enforced against offline documents.
- **Document Implementation (MongoDB):** Unstructured breadcrumb streams and raw IoT payload dumps are ingested directly into document collections in Phase 4.

---

## 8. Summary of Deliverables & Downstream Roadmap

### 8.1 Deliverables Inventory in `tasks/task_004_conceptual_database_modelling/`
1. [README.md](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_004_conceptual_database_modelling/README.md)
2. [reports/conceptual_data_model_report.md](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_004_conceptual_database_modelling/reports/conceptual_data_model_report.md)
3. [reports/entity_catalogue.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_004_conceptual_database_modelling/reports/entity_catalogue.csv) (**18 domain entities**)
4. [reports/relationship_catalogue.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_004_conceptual_database_modelling/reports/relationship_catalogue.csv) (**30 domain + 2 IS-A relationships**)
5. [reports/business_rules_register.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_004_conceptual_database_modelling/reports/business_rules_register.csv) (**17 business rules**)
6. [reports/unresolved_design_decisions.md](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_004_conceptual_database_modelling/reports/unresolved_design_decisions.md) (**8 formal decisions**)
7. [diagrams/frostguard_conceptual_erd.md](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_004_conceptual_database_modelling/diagrams/frostguard_conceptual_erd.md) (Global ERD + 3 Sub-Domain ERDs)
8. [verification/task_004_verification.md](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_004_conceptual_database_modelling/verification/task_004_verification.md)

### 8.2 Downstream Roadmap
$$	ext{TASK-001 (Setup)} \longrightarrow 	ext{TASK-002 (Audit)} \longrightarrow 	ext{TASK-003 (Quality)} \longrightarrow \mathbf{TASK	ext{-}004	ext{ (Conceptual ER)}} \longrightarrow 	ext{TASK-005 (Keys \& FDs)} \longrightarrow 	ext{TASK-006 (Normalization)}$$

- **Current Task:** `TASK-004` is complete, reconciled, and halted awaiting formal review.
- **Next Stage:** Upon user authorization, proceed to **`TASK-005: Candidate Key & Functional Dependency Analysis`**.
