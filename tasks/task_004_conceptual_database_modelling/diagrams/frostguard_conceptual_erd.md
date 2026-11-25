# FROSTGUARD — Conceptual Entity-Relationship Diagrams (ERD)
## (Final Conceptual Consistency Edition)

- **Task ID:** `TASK-004`
- **Deliverable:** `diagrams/frostguard_conceptual_erd.md`
- **Phase:** Phase 2 — Conceptual Database Modelling
- **Date:** 2026-11-24 (Final Consistency Reconciled)
- **Working Directory:** `DBMS_EL/tasks/task_004_conceptual_database_modelling/`

---

## 1. Overview and Diagramming Notation

This document provides the complete set of conceptual Entity-Relationship Diagrams (ERD) for the **FROSTGUARD** system.
In accordance with conceptual modelling best practices and the **TASK-004 Final Consistency Check**:
- Physical database types and SQL primary/foreign key syntax are excluded (deferred to `TASK-005` and `TASK-006`).
- The **`Equipment` Abstract Supertype** is formally represented, specializing into `Telemetry_Gateway` and `Incident_Logger` via disjoint, partial generalization.
- Semantic cardinalities ($1:1$, $1:N$) and participation optionality (`Mandatory`, `Optional`, `Conditional`) distinguish observed dataset patterns from provisional conceptual constraints.
- The **`Manufacturer`** entity is explicitly tagged as a conceptual recommendation requiring business confirmation (`FK-09`).
- **`Storage_Zone`** is classified as a `DEPENDENT_ENTITY` without premature weak entity designation (identifying relationships reserved for `TASK-005`).
- **`BRPE_Result`** in-transit shipment linkages ($1,488$ direct in-transit assessments) and paired synthetic evidence constraints are visually and textually delineated.

---

## 2. Global Conceptual ER Diagram

```mermaid
erDiagram
    %% Master & Logistics Infrastructure
    PRODUCT ||--o{ BATCH : "produced as (1:N, provisional min 0)"
    PRODUCT ||--|| CPIS_WEIGHT_CONFIG : "configured with (1:1)"
    PRODUCT }o--|| MANUFACTURER : "manufactured by (N:1, Option A Recommendation)"
    FACILITY ||--o{ STORAGE_ZONE : "houses (1:N, mandatory)"
    FACILITY ||--o{ BATCH : "currently stores (1:N)"
    STORAGE_ZONE ||--o{ BATCH : "currently assigns (1:N)"
    BATCH ||--o{ BATCH : "splits into (1:N recursive lineage)"

    %% Logistics Movements
    BATCH ||--o{ SHIPMENT : "transported in (1:N)"
    FACILITY ||--o{ SHIPMENT : "originates (1:N)"
    FACILITY ||--o{ SHIPMENT : "delivers to (1:N)"
    STORAGE_ZONE ||--o{ SHIPMENT : "dispatches from (1:N)"
    STORAGE_ZONE ||--o{ SHIPMENT : "receives into (1:N)"
    VEHICLE ||--o{ SHIPMENT : "executes (1:N, provisional min 0)"

    %% Equipment Hardware Supertype & Subtypes
    EQUIPMENT ||--o| TELEMETRY_GATEWAY : "specializes to (IS-A, disjoint)"
    EQUIPMENT ||--o| INCIDENT_LOGGER : "specializes to (IS-A, disjoint)"

    %% IoT Telemetry & Incident Entities
    STORAGE_ZONE ||--o{ TELEMETRY_GATEWAY : "stationed at (1:N)"
    TELEMETRY_GATEWAY ||--o{ TELEMETRY_OBSERVATION : "streams (1:N)"
    BATCH ||--o{ TELEMETRY_OBSERVATION : "monitored by (1:N, 250 batches)"
    STORAGE_ZONE ||--o{ TELEMETRY_OBSERVATION : "sensed at (1:N)"
    INCIDENT_LOGGER ||--o{ SENSOR_BREACH_EVENT : "logs (1:N, provisional 1:N)"
    STORAGE_ZONE ||--o{ SENSOR_BREACH_EVENT : "occurs in (1:N)"

    %% Derived Analytical Results
    BATCH ||--|| CPIS_RESULT : "evaluated in (1:1 snapshot, provisional)"
    CPIS_WEIGHT_CONFIG ||--o{ CPIS_RESULT : "weights applied to (1:N)"
    SENSOR_BREACH_EVENT ||--o{ CPIS_RESULT : "conditionally triggers (1:N)"
    BATCH ||--|| ERSL_RESULT : "evaluated in (1:1 snapshot, provisional)"
    BATCH ||--|| MKT_RESULT : "integrated into (1:1 snapshot, provisional)"

    %% Risk Propagation & Evidence
    SENSOR_BREACH_EVENT ||--o{ BRPE_RESULT : "propagates from (1:N)"
    BATCH ||--o{ BRPE_RESULT : "assesses risk for (1:N)"
    BATCH ||--o{ BRPE_RESULT : "traces origin batch for (1:N)"
    SHIPMENT ||--o{ BRPE_RESULT : "associated transit leg (1:N, 1488 in-transit assessments)"
    STORAGE_ZONE ||--o{ BRPE_RESULT : "exposure zone (1:N)"
    BRPE_RESULT ||--|{ BRPE_SYNTHETIC_EVIDENCE : "supported by (1:2, 819 co-located assessments)"
```

---

## 3. Sub-Domain ERD 1: Master Product & Cold-Chain Logistics

```mermaid
erDiagram
    MANUFACTURER {
        string manufacturer_id "PK (Option A Recommendation)"
        string name "Corporate Entity Name"
        string corporate_headquarters "Headquarters Location"
        string operating_facility_id "Linked Manufacturing Plant (Option A)"
    }

    PRODUCT {
        string product_id "Product Identifier"
        string name "Commercial Drug Name"
        string product_type "Vaccine | Biological | Therapeutic"
        int nominal_shelf_days "Standard Stability Span"
        float temp_min_celsius "Lower Temp Bound"
        float temp_max_celsius "Upper Temp Bound"
        float humidity_max_pct "Max Humidity Limit"
        float light_max_lux "Max Light Limit"
        float vibration_max_g "Max Vibration Limit"
        float mkt_activation_energy "Arrhenius Ea Parameter"
    }

    FACILITY {
        string location_id "Location Identifier"
        string name "Facility Name"
        string location_type "manufacturer | hub | regional | district | clinic"
        string state "Indian State / UT"
        string city "City / District"
        float gps_lat "Latitude"
        float gps_lng "Longitude"
        string operating_status "Operational State"
    }

    STORAGE_ZONE {
        string zone_id "Storage Zone Identifier"
        string facility_id "Parent Facility"
        string zone_name "Zone Description"
        string zone_type "WIC | DF | CR | Ambient"
        float temp_range_min "Configured Lower Temp"
        float temp_range_max "Configured Upper Temp"
        float capacity_liters "Volumetric Capacity"
        string status "Operational Status"
    }

    VEHICLE {
        string vehicle_id "Vehicle Identifier"
        string registration_number "State Registration Plate"
        string vehicle_type "Reefer Truck | Delivery Van"
        int capacity_vials "Carrying Capacity"
        bool temp_control_active "Active Cooling Unit Flag"
        string contact_phone "Driver / Carrier Contact Phone"
    }

    BATCH {
        string batch_id "Batch Lot Identifier"
        string product_id "Product Formulation"
        date manufactured_date "Production Date"
        date expiry_date "Calendar Expiry Date"
        int quantity_initial "Initial Manufactured Vials"
        int quantity_current "Current Available Vials"
        string current_location "Current Facility Location"
        string current_zone_id "Current Storage Zone"
        string parent_batch_id "Parent Batch Lot (if split)"
        string batch_status "ACTIVE | QUARANTINED | COMPROMISED"
    }

    SHIPMENT {
        string shipment_id "Shipment Movement Identifier"
        string batch_id "Transported Batch Lot"
        string origin_location "Dispatching Origin Facility"
        string destination_loc "Receiving Destination Facility"
        string origin_zone_id "Loading Storage Zone"
        string dest_zone_id "Unloading Storage Zone"
        string vehicle_id "Transport Vehicle Asset"
        datetime departed_at "Dispatch Timestamp"
        datetime arrived_at "Delivery Timestamp"
        string shipment_status "delivered"
        string mongo_gps_ref "MongoDB GPS Breadcrumb ObjectId"
    }

    PRODUCT }o--|| MANUFACTURER : "manufactured by (FK-09 Recommendation)"
    PRODUCT ||--o{ BATCH : "manufactured as (1:N, provisional min 0)"
    FACILITY ||--o{ STORAGE_ZONE : "houses (1:N, mandatory)"
    FACILITY ||--o{ BATCH : "currently houses (1:N)"
    STORAGE_ZONE ||--o{ BATCH : "currently stores (1:N)"
    BATCH ||--o{ BATCH : "splits into (1:N recursive parent-child)"
    BATCH ||--o{ SHIPMENT : "transported in (1:N)"
    FACILITY ||--o{ SHIPMENT : "originates (1:N)"
    FACILITY ||--o{ SHIPMENT : "receives (1:N)"
    STORAGE_ZONE ||--o{ SHIPMENT : "loaded at (1:N)"
    STORAGE_ZONE ||--o{ SHIPMENT : "unloaded at (1:N)"
    VEHICLE ||--o{ SHIPMENT : "transports (1:N, provisional min 0)"
```

---

## 4. Sub-Domain ERD 2: Equipment Hardware Hierarchy & IoT Sensing

```mermaid
erDiagram
    EQUIPMENT {
        string device_id "Equipment Identifier (PK)"
        string equipment_type "TELEMETRY_GATEWAY | INCIDENT_LOGGER"
        string hardware_model "Manufacturer Model"
        string operating_status "ONLINE | STANDBY | OFFLINE"
        date calibration_date "Last Calibration Date"
    }

    TELEMETRY_GATEWAY {
        string device_id "Gateway Identifier (DEV-TEL-*, FK to Equipment)"
        string gateway_model "Hardware Model"
        string installed_facility_id "Stationary Facility Location"
        string installed_zone_id "Stationary Storage Zone"
        string gateway_status "ONLINE | OFFLINE"
    }

    INCIDENT_LOGGER {
        string device_id "Logger Serial Identifier (DEV-LOGGER-*, FK to Equipment)"
        string logger_model "Hardware Model"
        date calibration_date "Calibration Timestamp"
        string logger_status "DEPLOYED | STANDBY"
    }

    STORAGE_ZONE {
        string zone_id "Storage Zone Identifier"
        string facility_id "Parent Facility Location"
    }

    BATCH {
        string batch_id "Batch Lot Identifier"
    }

    MASTER_TELEMETRY_OBSERVATION {
        int observation_id "Reading Identifier (1..10000)"
        datetime timestamp "180-min Regular Reading Time"
        string batch_id "Monitored Batch (250 root batches)"
        string location_id "Facility Location"
        string zone_id "Storage Zone"
        string device_id "Streaming Gateway (DEV-TEL-*)"
        float temperature_c "Temperature Reading (°C)"
        float humidity_pct "Humidity Reading (%)"
        float light_lux "Light Reading (lux)"
        float shock_g "Mechanical Shock Reading (g)"
        bool temp_excursion "Temperature Breach Flag"
        bool humidity_excursion "Humidity Breach Flag"
        bool light_excursion "Light Breach Flag"
        bool mechanical_excursion "Mechanical Breach Flag"
        bool in_excursion "Master Boolean OR Flag"
    }

    SENSOR_BREACH_EVENT {
        int event_id "Breach Incident Identifier (1..183)"
        string device_id "Digital Logger (DEV-LOGGER-*)"
        string location_id "Facility Location"
        string zone_id "Storage Zone"
        string event_type "temperature | humidity | combined"
        datetime detected_at "Incident Start Timestamp"
        datetime resolved_at "Incident Resolution Timestamp"
        int duration_minutes "Elapsed Breach Span"
        float peak_value "Maximum Recorded Breach Amplitude"
        string severity_level "LOW | MEDIUM | HIGH | CRITICAL"
        string mongo_raw_ref "MongoDB Raw Payload ObjectId"
    }

    EQUIPMENT ||--o| TELEMETRY_GATEWAY : "specializes as (IS-A, disjoint)"
    EQUIPMENT ||--o| INCIDENT_LOGGER : "specializes as (IS-A, disjoint)"
    STORAGE_ZONE ||--o{ TELEMETRY_GATEWAY : "houses (1:N)"
    TELEMETRY_GATEWAY ||--o{ MASTER_TELEMETRY_OBSERVATION : "captures (1:N)"
    BATCH ||--o{ MASTER_TELEMETRY_OBSERVATION : "monitored by (1:N, 40 readings/batch)"
    STORAGE_ZONE ||--o{ MASTER_TELEMETRY_OBSERVATION : "ambient zone context (1:N)"
    INCIDENT_LOGGER ||--o{ SENSOR_BREACH_EVENT : "logs incident (1:N, provisional)"
    STORAGE_ZONE ||--o{ SENSOR_BREACH_EVENT : "takes place in (1:N)"
```

---

## 5. Sub-Domain ERD 3: Pharmaceutical Stability Analytics & Risk Propagation

```mermaid
erDiagram
    PRODUCT {
        string product_id "Product Identifier"
        string name "Product Name"
    }

    CPIS_WEIGHT_CONFIGURATION {
        string weight_config_id "Weight Configuration Profile"
        string product_id "Target Product Formulation"
        float thermal_weight "Thermal Stress Weight"
        float humidity_weight "Humidity Stress Weight"
        float light_weight "Light Stress Weight"
        float mechanical_weight "Mechanical Stress Weight"
        float age_weight "Age Degradation Weight"
        string formula_version "Algorithm Version (1.0.0-PROTOTYPE)"
    }

    BATCH {
        string batch_id "Batch Lot Identifier"
    }

    SENSOR_BREACH_EVENT {
        int event_id "Root Breach Event Identifier"
    }

    SHIPMENT {
        string shipment_id "Associated In-Transit Shipment Leg"
    }

    STORAGE_ZONE {
        string zone_id "Storage Zone Context"
    }

    CPIS_RESULT {
        int cpis_id "CPIS Assessment Identifier (1..500)"
        string batch_id "Assessed Batch Lot"
        string product_id "Product Formulation"
        string weight_config_id "Applied Weight Profile"
        float thermal_stress "Thermal Stress Index (0..1)"
        float humidity_stress "Humidity Stress Index (0..1)"
        float light_stress "Light Stress Index (0..1)"
        float mechanical_stress "Mechanical Stress Index (0..1)"
        float age_stress "Age Stress Index (0..1)"
        float cpis_value "Composite Integrity Score (0..1)"
        string cpis_tier "OPTIMAL | ACCEPTABLE | WARNING | CRITICAL"
        string recommendation "Operational Disposition Guidance"
        int triggered_by_event "Event Trigger ID (Nullable)"
        datetime computed_at "Computation Timestamp"
    }

    ERSL_RESULT {
        string batch_id "Assessed Batch Lot"
        string product_id "Product Formulation"
        date manufactured_date "Production Date"
        date expiry_date "Nominal Expiry Date"
        int original_remaining_days "Nominal Remaining Shelf Days"
        int penalty_days "Stress Penalty Deduction Days"
        int ersl_days "Effective Remaining Shelf Days"
        string batch_status "ACTIVE | EXPIRED | COMPROMISED"
    }

    MKT_RESULT {
        string batch_id "Assessed Batch Lot"
        string product_id "Product Formulation"
        float mkt_celsius "Mean Kinetic Temperature (°C)"
        float mkt_kelvin "Mean Kinetic Temperature (K)"
        float arithmetic_mean_c "Simple Mean Temperature (°C)"
        int reading_count "Number of Readings (40 or 0)"
        float duration_hours "Observation Duration (120.0 or 0.0)"
        string mkt_status "VALID | INSUFFICIENT_DATA"
    }

    BRPE_RESULT {
        int assessment_id "Propagation Assessment Identifier (1..6448)"
        int source_event_id "Catalyst Breach Event"
        string origin_batch_id "Breach Origin Batch Lot"
        string assessed_batch_id "Impacted Target Batch Lot"
        string parent_batch_id "Lineage Parent Batch (Nullable)"
        string shipment_id "In-Transit Shipment (Nullable, 1488 rows)"
        string source_facility_id "Origin / Exposure Facility"
        string dest_facility_id "Destination Facility"
        string storage_zone_id "Exposure Storage Zone"
        string relationship_type "direct | co_located | split_child"
        int path_length "Propagation Depth (1 or 2)"
        datetime exposure_start "Exposure Start Timestamp"
        datetime exposure_end "Exposure End Timestamp"
        int exposure_overlap_min "Overlap Duration (Minutes)"
        float risk_score "Derived Breach Risk Score (0..1)"
    }

    BRPE_SYNTHETIC_EVIDENCE {
        int synthetic_evidence_id "Evidence Identifier (1..1638)"
        int assessment_id "Parent Co-Located Assessment"
        int source_event_id "Breach Event"
        string batch_id "Evidentiary Batch Lot"
        string facility_id "Facility Context"
        string storage_zone_id "Storage Zone Context"
        string batch_role "origin | assessed"
        datetime occupancy_start "Simulated Entry Timestamp"
        datetime occupancy_end "Simulated Exit Timestamp"
        int overlap_minutes "Simulated Temporal Overlap (min)"
    }

    PRODUCT ||--|| CPIS_WEIGHT_CONFIGURATION : "profile defined for (1:1)"
    BATCH ||--|| CPIS_RESULT : "evaluated in (1:1 snapshot, provisional)"
    CPIS_WEIGHT_CONFIGURATION ||--o{ CPIS_RESULT : "weights applied to (1:N)"
    SENSOR_BREACH_EVENT ||--o{ CPIS_RESULT : "conditionally triggers (1:N)"
    BATCH ||--|| ERSL_RESULT : "evaluated in (1:1 snapshot, provisional)"
    BATCH ||--|| MKT_RESULT : "integrated into (1:1 snapshot, provisional)"
    SENSOR_BREACH_EVENT ||--o{ BRPE_RESULT : "initiates propagation (1:N)"
    BATCH ||--o{ BRPE_RESULT : "assesses target (1:N)"
    BATCH ||--o{ BRPE_RESULT : "traces origin (1:N)"
    SHIPMENT ||--o{ BRPE_RESULT : "associated transit leg (1:N, 1488 in-transit assessments)"
    STORAGE_ZONE ||--o{ BRPE_RESULT : "ambient zone context (1:N)"
    BRPE_RESULT ||--|{ BRPE_SYNTHETIC_EVIDENCE : "supported by (1:2, 819 co-located assessments)"
```
