# FROSTGUARD — Normalized Relational Schema Diagram (TASK-006 Reconciled Baseline)
## Complete Entity-Relationship and Key Architecture in BCNF

This diagram visualizes the **21 normalized relations** in Boyce-Codd Normal Form (BCNF), their primary keys, alternate keys, foreign key references, and cardinality, explicitly including restored **REL-21** configuration traceability.

```mermaid
erDiagram
    Product ||--o{ Batch : "REL-03 (1:N)"
    Product ||--|| CPIS_Weight_Configuration : "REL-02 (1:1)"
    Product }o--|| Manufacturer : "REL-01 (N:1, Opt A/B)"

    Facility ||--o{ Storage_Zone : "REL-04 (1:N)"
    Facility ||--o{ Batch : "REL-05 (1:N)"
    Facility ||--o{ Shipment : "REL-09 Origin (1:N)"
    Facility ||--o{ Shipment : "REL-10 Dest (1:N)"
    Facility }o--|| Postal_Code_Directory : "DEC-02 (N:1)"

    Storage_Zone ||--o{ Batch : "REL-06 (1:N)"
    Storage_Zone ||--o{ Shipment : "REL-11 Origin Zone (1:N)"
    Storage_Zone ||--o{ Shipment : "REL-12 Dest Zone (1:N)"
    Storage_Zone ||--o{ Master_Telemetry_Observation : "REL-17 (1:N)"
    Storage_Zone ||--o{ Sensor_Breach_Event : "REL-19 (1:N)"
    Storage_Zone ||--o{ BRPE_Result : "REL-29 (1:N)"

    Vehicle ||--o{ Shipment : "REL-13 (1:N)"

    Batch ||--o{ Batch : "REL-07 Recursive Lineage (1:N)"
    Batch ||--o{ Shipment : "REL-08 (1:N)"
    Batch ||--o{ Master_Telemetry_Observation : "REL-15 (1:N)"
    Batch ||--|| CPIS_Result : "REL-20 (1:1)"
    Batch ||--|| ERSL_Result : "REL-23 (1:1)"
    Batch ||--|| MKT_Result : "REL-24 (1:1)"
    Batch ||--o{ BRPE_Result : "REL-26 Assessed (1:N)"
    Batch ||--o{ BRPE_Result : "REL-27 Origin (1:N)"
    Batch ||--o{ BRPE_Synthetic_Evidence : "FK_Evidence_Batch (1:N)"

    Equipment ||--|| Telemetry_Gateway : "REL-31 IS-A (1:1)"
    Equipment ||--|| Incident_Logger : "REL-32 IS-A (1:1)"

    Telemetry_Gateway ||--o{ Master_Telemetry_Observation : "REL-16 (1:N)"
    Incident_Logger ||--o{ Sensor_Breach_Event : "REL-18 (1:N)"

    CPIS_Weight_Configuration ||--o{ CPIS_Result : "REL-21 Uses Config (1:N)"
    Sensor_Breach_Event ||--o{ CPIS_Result : "REL-22 Trigger (1:N opt)"
    Sensor_Breach_Event ||--o{ BRPE_Result : "REL-25 Source (1:N)"

    CPIS_Result }o--|| CPIS_Risk_Tier_Lookup : "DEC-04 (N:1)"
    BRPE_Result }o--|| BRPE_Propagation_Rule : "DEC-03 (N:1)"
    BRPE_Result ||--o{ BRPE_Synthetic_Evidence : "REL-30 (1:2)"
    Shipment ||--o{ BRPE_Result : "REL-28 Transit (1:N opt)"

    Product {
        int product_id PK
        string name AK
        string product_type
        int manufacturer_id FK
        int nominal_shelf_days
        float temp_min_celsius
        float temp_max_celsius
        float humidity_max_pct
        float light_max_lux
        float vibration_max_g
        float mkt_activation_energy
    }

    Postal_Code_Directory {
        string pincode PK
        string district
        string state
    }

    Facility {
        int location_id PK
        string name AK1
        string location_type
        string address
        string pincode FK
        float gps_lat "Observed Survey Pair"
        float gps_lng "Observed Survey Pair"
    }

    Storage_Zone {
        int zone_id PK
        int location_id FK "AK Guaranteed Composite"
        string zone_label "AK Guaranteed Composite"
        string insulation_rating
        int capacity_vials
        boolean has_backup_power
        string zone_notes
    }

    Vehicle {
        int vehicle_id PK
        string registration AK
        string vehicle_type
        string refrigeration_type
        string insulation_rating
        int max_load_vials
        string assigned_driver
        string contact_phone
        datetime last_calibration
    }

    Batch {
        int batch_id PK
        int parent_batch_id FK "Recursive Lineage FK"
        int product_id FK
        date manufactured_date
        date expiry_date
        int quantity_initial
        int quantity_current
        int current_location FK
        int current_zone_id FK
        string batch_status
        float cpis_current
        float ersl_days
        datetime deleted_at
        date batch_status_as_of_date
    }

    Shipment {
        int shipment_id PK
        int batch_id FK
        int origin_location FK
        int destination_loc FK
        int vehicle_id FK
        int origin_zone_id FK
        int dest_zone_id FK
        datetime departed_at
        datetime arrived_at
        string shipment_status
        string mongo_gps_ref
    }

    Equipment {
        string device_id PK
        string device_type
        string model_name
        string manufacturer
        string serial_number
        date installation_date
        string status
    }

    Telemetry_Gateway {
        string device_id PK "FK to Equipment"
        string mac_address AK
        int installed_location_id FK
        int installed_zone_id FK
        string firmware_version
        float battery_backup_hours
        string connectivity_type
        datetime last_ping
    }

    Incident_Logger {
        string device_id PK "FK to Equipment"
        string logger_serial AK
        int assigned_shipment_id FK
        int sample_interval_secs
        float temp_accuracy_celsius
        float battery_level_pct
        date calibration_due_date
    }

    Master_Telemetry_Observation {
        int observation_id PK
        datetime timestamp "AK Composite"
        int batch_id FK "AK Composite"
        string device_id FK
        int location_id FK
        int zone_id FK
        float temperature_c
        float humidity_pct
        float light_lux
        float shock_g
        boolean in_excursion
        float mkt_celsius
        string provenance
    }

    Sensor_Breach_Event {
        int event_id PK
        int location_id FK
        int zone_id FK
        string device_id FK "Observed Dataset Pair"
        string event_type
        string severity
        float measured_value
        float threshold_value
        int breach_duration_min
        datetime detected_at "Observed Dataset Pair"
        datetime resolved_at
        string mongo_raw_ref
    }

    CPIS_Weight_Configuration {
        int weight_config_id PK
        int product_id FK "AK 1:1"
        float thermal_weight
        float humidity_weight
        float light_weight
        float mechanical_weight
        float age_weight
        string formula_version
        string config_source
        string config_status
    }

    CPIS_Risk_Tier_Lookup {
        string risk_tier PK
        float min_score
        float max_score
        string recommendation
    }

    CPIS_Result {
        int cpis_id PK
        int batch_id FK "AK 1:1"
        string weight_config_id FK "REL-21 Traceability"
        float thermal_stress
        float humidity_stress
        float light_stress
        float mechanical_stress
        float age_stress
        float cpis_value
        string risk_tier FK
        int triggered_by_event FK
        datetime computed_at
    }

    ERSL_Result {
        int batch_id PK "FK to Batch"
        date assessment_date
        int original_remaining_days
        int penalty_days
        float ersl_days
        int incident_count
        boolean is_expired_by_calendar
        boolean is_compromised_to_zero
    }

    MKT_Result {
        int batch_id PK "FK to Batch"
        string mkt_status
        float mkt_celsius
        float mkt_kelvin "GENERATED"
        int reading_count
        float duration_hours
        float arithmetic_mean_c
        float activation_energy_dh
    }

    BRPE_Propagation_Rule {
        string rule_id PK
        string relationship_type
        string rule_version
        string rule_description
    }

    BRPE_Result {
        int assessment_id PK
        int source_event_id FK "AK Composite"
        int assessed_batch_id FK "AK Composite"
        int origin_batch_id FK
        string propagation_status
        string rule_id FK
        int parent_batch_id FK
        int shipment_id FK
        int source_facility_id FK
        int dest_facility_id FK
        int storage_zone_id FK
        datetime exposure_start
        datetime exposure_end
        int exposure_overlap_min
        string propagation_path
        int path_length
        int propagation_depth
        float cpis_at_assessment
        string risk_tier
        string recommended_action
        string explanation
        string evidence_status
        datetime assessed_at
    }

    BRPE_Synthetic_Evidence {
        int synthetic_evidence_id PK
        int assessment_id FK "AK Composite"
        string batch_role "AK Composite"
        int source_event_id FK
        int batch_id FK
        int facility_id FK
        int storage_zone_id FK
        datetime occupancy_start
        datetime occupancy_end
        string evidence_basis
        string scenario_note
    }
```
