# FROSTGUARD — Normalization Decomposition Architecture (TASK-006 Reconciled Baseline)
## Relational Transformation Flow from Denormalized Worksheets to BCNF

This diagram traces the **7 formal decompositions (DEC-01 through DEC-07)** executed during TASK-006, highlighting the specific normal form violations resolved, the resulting normalized relations, and the preservation of **REL-21** configuration traceability.

```mermaid
flowchart TD
    subgraph S1["DEC-01: Master Telemetry Observation Normalization"]
        direction TB
        MTO_RAW["Master_Observations (Raw Sheet, 36 cols)<br/>• Violates 2NF: batch_id -> cached batch attrs<br/>• Violates 3NF: location_id -> location attrs<br/>• Violates 3NF: product_id -> product attrs"]
        MTO_RAW -->|Decompose & Project| MTO_NORM["Master_Telemetry_Observation (13 cols)<br/>PK: observation_id<br/>AK: {batch_id, timestamp}<br/>[BCNF]"]
        MTO_RAW -.->|Restored via FK batch_id| B_REF["Batch Master (14 cols) [BCNF]"]
        MTO_RAW -.->|Restored via FK location_id| F_REF["Facility Master (7 cols) [BCNF]"]
        MTO_RAW -.->|Restored via FK device_id| G_REF["Telemetry_Gateway (8 cols) [BCNF]"]
    end

    subgraph S2["DEC-02: Facility Postal Directory Extraction"]
        direction TB
        FAC_RAW["Facilities (Raw Sheet, 9 cols)<br/>• Violates 3NF: pincode -> {district, state}"]
        FAC_RAW -->|Binary Lossless Decomposition| FAC_NORM["Facility (7 cols)<br/>PK: location_id<br/>Observed Unique: name, {gps_lat, gps_lng}<br/>FK: pincode<br/>[BCNF]"]
        FAC_RAW -->|Extract Transitive Entity| POSTAL["Postal_Code_Directory (3 cols)<br/>PK: pincode<br/>Attrs: district, state<br/>[BCNF]"]
    end

    subgraph S3["DEC-03: BRPE Propagation Rule Extraction"]
        direction TB
        BRPE_RAW["BRPE_Results (Raw Sheet, 26 cols)<br/>• Violates 3NF: rule_id -> relationship_type<br/>• Duplicate: origin_incident_id == source_event_id"]
        BRPE_RAW -->|Binary Lossless Decomposition| BRPE_NORM["BRPE_Result (23 cols)<br/>PK: assessment_id<br/>AK: {source_event_id, assessed_batch_id}<br/>FK: rule_id<br/>[BCNF]"]
        BRPE_RAW -->|Extract Master Rule Entity| BRPE_RULE["BRPE_Propagation_Rule (4 cols)<br/>PK: rule_id<br/>Attrs: relationship_type, version, desc<br/>[BCNF]"]
    end

    subgraph S4["DEC-04: CPIS Risk Tier Extraction & Traceability Preservation"]
        direction TB
        CPIS_RAW["CPIS_Results (Raw Sheet, 14 cols)<br/>• Violates 3NF: cpis_value -> cpis_tier, recommendation<br/>• Redundant: cached product_id<br/>• Configuration FK: weight_config_id"]
        CPIS_RAW -->|Decomposition with Traceability| CPIS_NORM["CPIS_Result (12 cols)<br/>PK: cpis_id<br/>AK: batch_id<br/>FK: weight_config_id (REL-21)<br/>FK: risk_tier<br/>[BCNF]"]
        CPIS_RAW -->|Extract Domain Tier Lookup| CPIS_TIER["CPIS_Risk_Tier_Lookup (4 cols)<br/>PK: risk_tier<br/>Attrs: min_score, max_score, recommendation<br/>[BCNF]"]
        CPIS_NORM -.->|REL-21 Direct FK| CPISW_NORM
    end

    subgraph S5["DEC-05 to DEC-07: Redundancy & Virtual Column Normalizations"]
        direction TB
        CPISW_RAW["CPIS_Weight_Config (12 cols)<br/>• Redundant: product_name<br/>• Invariant: weight_sum = 1.0"] -->|DEC-05: Remove redundancy| CPISW_NORM["CPIS_Weight_Configuration (10 cols)<br/>PK: weight_config_id, AK: product_id<br/>CHECK: sum(weights)=1.0 [BCNF]"]
        
        MKT_RAW["MKT_Results (10 cols)<br/>• Redundant: product_id, product_name<br/>• Formula: mkt_celsius -> mkt_kelvin"] -->|DEC-06: Virtual Column| MKT_NORM["MKT_Result (8 cols)<br/>PK: batch_id<br/>mkt_kelvin VIRTUAL GENERATED [BCNF]"]
        
        ERSL_RAW["ERSL_Results (9 cols)<br/>• Redundant: expiry_date"] -->|DEC-07: Remove redundancy| ERSL_NORM["ERSL_Result (8 cols)<br/>PK: batch_id<br/>Join with Batch.expiry_date [BCNF]"]
    end

    classDef rawNode fill:#fef2f2,stroke:#ef4444,stroke-width:1.5px,color:#991b1b;
    classDef normNode fill:#f0fdf4,stroke:#22c55e,stroke-width:2px,color:#166534;
    classDef refNode fill:#eff6ff,stroke:#3b82f6,stroke-width:1.5px,color:#1e40af;

    class MTO_RAW,FAC_RAW,BRPE_RAW,CPIS_RAW,CPISW_RAW,MKT_RAW,ERSL_RAW rawNode;
    class MTO_NORM,FAC_NORM,POSTAL,BRPE_NORM,BRPE_RULE,CPIS_NORM,CPIS_TIER,CPISW_NORM,MKT_NORM,ERSL_NORM normNode;
    class B_REF,F_REF,G_REF refNode;
```
