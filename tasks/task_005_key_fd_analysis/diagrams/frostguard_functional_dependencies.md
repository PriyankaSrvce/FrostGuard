# FROSTGUARD — Functional Dependency and Key Architecture Diagrams (Reconciled Baseline)

- **Task ID:** `TASK-005`
- **Document:** Functional Dependency Diagrams
- **Working Directory:** [tasks/task_005_key_fd_analysis/diagrams/](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_005_key_fd_analysis/diagrams/)
- **Date:** 2026-11-24 (Targeted Reconciliation Edition)

---

## 1. Global Functional Dependency & Candidate Key Topology (18 Approved Entities)

```mermaid
graph TD
    classDef pkNode fill:#d1e7dd,stroke:#0f5132,stroke-width:2px;
    classDef akNode fill:#cfe2ff,stroke:#084298,stroke-width:2px;
    classDef attrNode fill:#f8f9fa,stroke:#495057,stroke-width:1px;
    classDef violationNode fill:#f8d7da,stroke:#842029,stroke-width:2px;

    subgraph Product & Batch Master
        P_PK["PK: product_id"]:::pkNode --> P_AK["AK: name (Observed)"]:::akNode
        P_PK --> P_ATTR["product_type, shelf_days, temp_limits, ..."]:::attrNode
        B_PK["PK: batch_id"]:::pkNode --> B_LINEAGE["parent_batch_id (Recursive Lineage)"]:::attrNode
        B_PK --> B_ATTR["mfg_date, exp_date, qty, current_loc, zone"]:::attrNode
        B_PK -.->|REL-03| P_PK
        CPISW_PK["PK: weight_config_id"]:::pkNode --> CPISW_AK["AK: product_id (1:1)"]:::akNode
        CPISW_PK -.->|REL-02| P_PK
    end

    subgraph Facilities, Zones & Fleet
        F_PK["PK: location_id"]:::pkNode --> F_AK1["AK1: name (Observed)"]:::akNode
        F_PK --> F_AK2["AK2: (gps_lat, gps_lng)"]:::akNode
        F_PK --> F_TRANS["pincode -> district -> state (3NF Transitive)"]:::violationNode

        SZ_PK["PK: zone_id (Observed Unique)"]:::pkNode --> SZ_AK["AK: (location_id, zone_label)"]:::akNode
        SZ_PK --> SZ_ATTR["insulation, capacity, backup_power"]:::attrNode
        SZ_PK -.->|REL-04| F_PK

        V_PK["PK: vehicle_id"]:::pkNode --> V_AK["AK: registration"]:::akNode

        SH_PK["PK: shipment_id"]:::pkNode --> SH_ATTR["departed_at, arrived_at, status"]:::attrNode
        SH_PK -.->|REL-08| B_PK
        SH_PK -.->|REL-09| F_PK
        SH_PK -.->|REL-13| V_PK
    end

    subgraph Telemetry & Breach Events
        EQ_PK["PK: device_id (Equipment Supertype)"]:::pkNode
        TG_PK["PK/FK: device_id (DEV-TEL-*)"]:::pkNode --> TG_AK["AK: mac_address"]:::akNode
        IL_PK["PK/FK: device_id (DEV-LOGGER-*)"]:::pkNode --> IL_AK["AK: logger_serial"]:::akNode
        TG_PK -.->|REL-31: IS-A| EQ_PK
        IL_PK -.->|REL-32: IS-A| EQ_PK

        MTO_PK["PK: observation_id"]:::pkNode --> MTO_AK["AK: (batch_id, timestamp)"]:::akNode
        MTO_AK --> MTO_BASE["temp_c, humidity_pct, light_lux, shock_g"]:::attrNode
        MTO_AK --> MTO_PARTIAL["batch_id -> product_name, mfg_date (2NF Partial FD)"]:::violationNode
        MTO_BASE --> MTO_TRANS["location_id -> location_name (3NF Transitive FD)"]:::violationNode

        SBE_PK["PK: event_id"]:::pkNode --> SBE_AK["AK: (device_id, detected_at)"]:::akNode
        SBE_PK --> SBE_ATTR["severity, measured_value, breach_duration"]:::attrNode
        SBE_PK -.->|REL-18| IL_PK
    end

    subgraph Analytics & Propagation Engine
        CPISR_PK["PK: cpis_id"]:::pkNode --> CPISR_AK["AK: batch_id (1:1)"]:::akNode
        CPISR_PK --> CPISR_TRANS["cpis_value -> cpis_tier, recommendation (3NF)"]:::violationNode

        ERSL_PK["PK/FK: batch_id"]:::pkNode --> ERSL_ATTR["ersl_days = max(0, orig - penalty)"]:::attrNode
        MKTR_PK["PK/FK: batch_id"]:::pkNode --> MKTR_FORMULA["mkt_celsius -> mkt_kelvin (Formulaic FD)"]:::violationNode

        BRPE_PK["PK: assessment_id"]:::pkNode --> BRPE_AK["AK: (source_event_id, assessed_batch_id)"]:::akNode
        BRPE_PK --> BRPE_TRANS["rule_id -> relationship_type (3NF)"]:::violationNode
        BRPE_PK --> BRPE_CLONE["source_event_id -> origin_incident_id (100% Duplicate)"]:::violationNode

        SYNE_PK["PK: synthetic_evidence_id"]:::pkNode --> SYNE_AK["AK: (assessment_id, batch_role)"]:::akNode
        SYNE_PK -.->|REL-30: 1:2 Pairing| BRPE_PK
    end
```

---

## 2. Equipment Supertype Key Inheritance Architecture

```mermaid
classDiagram
    class Equipment {
        +device_id: PK (Surrogate String, 195 units)
        +device_type: VARCHAR
        +model_name: VARCHAR
        +manufacturer: VARCHAR
        +serial_number: VARCHAR
        +installation_date: DATE
        +status: VARCHAR
    }
    class Telemetry_Gateway {
        +device_id: PK, FK (Inherits Equipment.device_id, 12 units)
        +mac_address: AK (Conceptual Network Identifier)
        +installed_location_id: FK
        +installed_zone_id: FK
        +firmware_version: VARCHAR
        +battery_backup_hours: INT
        +connectivity_type: VARCHAR
        +last_ping: TIMESTAMP
    }
    class Incident_Logger {
        +device_id: PK, FK (Inherits Equipment.device_id, 183 units)
        +logger_serial: AK (Conceptual Manufacturer Serial)
        +assigned_shipment_id: FK
        +sample_interval_secs: INT
        +temp_accuracy_celsius: FLOAT
        +battery_level_pct: INT
        +calibration_due_date: DATE
    }

    Equipment <|-- Telemetry_Gateway : IS-A Specialization (REL-31, Disjoint, Partial)
    Equipment <|-- Incident_Logger : IS-A Specialization (REL-32, Disjoint, Partial)
```

---

## 3. Observation Denormalization Decomposition Roadmap (Handoff to TASK-006)

```mermaid
flowchart LR
    subgraph Raw Unnormalized State
        MTO_RAW["Master_Telemetry_Observation
(36 Columns, 10,000 Rows)
- observation_id (PK)
- {batch_id, timestamp} (AK)
- Environmental Readings (temp, humidity, light, shock)
- 14 Cached Columns (Product, Batch, Facility Data)"]
    end

    subgraph TASK-006 Target Normalized State
        MTO_NORM["Normalized Telemetry_Observation
- observation_id (PK)
- batch_id (FK)
- timestamp
- temperature_c
- humidity_pct
- light_lux
- shock_g
- location_id (FK)
- zone_id (FK)
- device_id (FK)
- in_excursion"]

        P_REL["Products Table"]
        B_REL["Batches Table"]
        F_REL["Facilities Table"]
        POST_REL["Postal_Lookup Table (3NF)"]
    end

    MTO_RAW -->|Decompose Partial FDs (2NF)| MTO_NORM
    MTO_RAW -->|Decompose Transitive FDs (3NF)| P_REL
    MTO_RAW -->|Decompose Transitive FDs (3NF)| B_REL
    MTO_RAW -->|Decompose Transitive FDs (3NF)| F_REL
    F_REL -->|Decompose pincode -> district -> state| POST_REL
```
