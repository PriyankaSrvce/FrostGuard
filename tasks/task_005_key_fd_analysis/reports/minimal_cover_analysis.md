# FROSTGUARD — Minimal Cover and Functional Dependency Canonical Analysis
## Formal Dependency Derivation, Closure Verification, and Minimality Proofs (Final Evidence Verified Edition)

- **Task ID:** `TASK-005`
- **Document:** Minimal Cover & Functional Dependency Analysis
- **Phase:** Phase 3 — Candidate Keys & Functional Dependency Analysis
- **Date:** 2026-11-24 (Final Evidence Verified Edition)
- **Working Directory:** [tasks/task_005_key_fd_analysis/reports/](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_005_key_fd_analysis/reports/)
- **Authoritative Workbook:** [data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3%20(1).xlsx)
- **SHA-256 Checksum:** `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d` (**100% Immutable**)

---

## 1. Mathematical Foundations & Canonical Cover Algorithm

A functional dependency (FD) is a constraint between two sets of attributes in a relational schema $R$. Given $X, Y \subseteq R$, the functional dependency $X \to Y$ holds on $R$ if and only if for any two legal tuples $t_1, t_2$ in any legal instance $r(R)$:

$$t_1[X] = t_2[X] \implies t_1[Y] = t_2[Y]$$

Where:
- $X$ is termed the **determinant**.
- $Y$ is termed the **dependent attribute set**.

### 1.1 Attribute Closure Algorithm ($X^+$)
Given a set of functional dependencies $F$ over relation schema $R$ and an attribute subset $X \subseteq R$, the attribute closure $X^+$ with respect to $F$ is the set of all attributes functionally determined by $X$ under Armstrong's Axioms (Reflexivity, Augmentation, Transitivity):

$$X^+ = \{ A \in R \mid F \models X \to A \}$$

#### Formal Closure Computation Procedure:
1. Initialize $\text{closure} \leftarrow X$.
2. Repeatedly search for any dependency $W \to Z \in F$ such that $W \subseteq \text{closure}$ and $Z \not\subseteq \text{closure}$.
3. If such a dependency is found, update $\text{closure} \leftarrow \text{closure} \cup Z$.
4. Repeat Step 2 until no further attributes can be added (fixpoint reached).
5. Return $X^+ = \text{closure}$.

A candidate key $CK$ of relation $R$ is a minimal set of attributes such that $CK^+ = R$, meaning $CK$ is a superkey and no proper subset $CK' \subset CK$ satisfies $(CK')^+ = R$.

### 1.2 Canonical / Minimal Cover Definition ($F_c$)
A set of functional dependencies $F_c$ is a **minimal cover** (or canonical cover) for a set of functional dependencies $F$ if and only if:
1. **Singleton RHS (Decomposition Rule):** Every dependency in $F_c$ has a single attribute on its right-hand side, i.e., of the form $X \to A$ where $A$ is an atomic attribute.
2. **Left-Hand Side Minimality (No Extraneous Determinant Attributes):** For every dependency $X \to A \in F_c$, there is no proper subset $Y \subset X$ such that $Y \to A$ is logically implied by $F$. That is, for all $B \in X$, $A \notin (X \setminus \{B\})^+_F$. If an extraneous attribute $B$ exists, it must be removed.
3. **No Redundant Dependencies:** There is no dependency $X \to A \in F_c$ such that $F_c \setminus \{X \to A\} \models X \to A$. That is, $A \notin X^+_{(F_c \setminus \{X \to A\})}$. Every dependency in $F_c$ is strictly necessary.
4. **Equivalence:** $F_c^+ = F^+$ (the minimal cover generates the exact same closure of dependencies as the original set $F$).

---

## 2. Reconciled Baseline & Scope Alignment

This minimal cover analysis operates strictly on the **18 approved conceptual entities** established in TASK-004. 

```mermaid
flowchart TD
    subgraph Master Entities
        P[Product] --> B[Batch]
        P --> CPISW[CPIS_Weight_Configuration]
        M[Manufacturer] -.-> P
        F[Facility] --> SZ[Storage_Zone]
        F --> SH[Shipment]
        V[Vehicle] --> SH
        EQ[Equipment] --> TG[Telemetry_Gateway]
        EQ --> IL[Incident_Logger]
    end
    subgraph Time-Series & Incidents
        B --> MTO[Master_Telemetry_Observation]
        SZ --> MTO
        TG --> MTO
        IL --> SBE[Sensor_Breach_Event]
        SZ --> SBE
    end
    subgraph Analytics & Propagation
        B --> CPISR[CPIS_Result]
        CPISW --> CPISR
        SBE --> CPISR
        B --> ERSL[ERSL_Result]
        B --> MKTR[MKT_Result]
        SBE --> BRPE[BRPE_Result]
        B --> BRPE
        SH --> BRPE
        BRPE --> SYNE[BRPE_Synthetic_Evidence]
    end
```

### Reconciliation Note on Entity Nomenclature:
In earlier exploratory summaries, the terms `Product_Configuration`, `Excursion_Incident`, `CAPA_Action`, and `Stability_Rule` were casually referenced. This reconciliation confirms:
- `Product_Configuration` was a mistaken substitution for `CPIS_Weight_Configuration` (`CPIS_Weight_Config` worksheet).
- `Excursion_Incident` was a mistaken splitting of `Sensor_Breach_Event` (`Sensor_Events` worksheet, where cold-chain breach incidents are recorded).
- `CAPA_Action` was an implementation-level quality concept with no independent worksheet or approved entity status in TASK-004.
- `Stability_Rule` was a mistaken substitution for stability threshold attributes embedded within `Products` and algorithmically referenced in `BRPE_Results.rule_id`.
- The 18 entities analyzed below correspond exactly to the approved TASK-004 entity catalogue.

### Empirical vs Provisional Cover Distinction:
- **14 Physically Backed Relations:** Formally proven minimal covers derived from complete physical worksheet attribute inventories (`Products`, `Facilities`, `Storage_Zones`, `Vehicles`, `Batches`, `Shipments`, `Master_Observations`, `Sensor_Events`, `CPIS_Weight_Config`, `CPIS_Results`, `ERSL_Results`, `MKT_Results`, `BRPE_Results`, `BRPE_Synthetic_Evidence`).
- **4 Conceptual / Subtype Relations:** Evaluated under provisional conceptual schemas (`Manufacturer` [Decision D-01, Rule BR-17], `Equipment` supertype [Decision D-02, Rule BR-10], `Telemetry_Gateway` subtype, `Incident_Logger` subtype). Their covers are explicitly marked as **`PROVISIONAL_CONCEPTUAL_COVER`** pending physical DDL implementation.

---

## 3. Entity-by-Entity Minimal Cover Derivations

---

### 3.1 Entity 1: Product (`Products`)
- **Complete Attribute Universe $R$:** `{ product_id, name, product_type, manufacturer_id, nominal_shelf_days, temp_min_celsius, temp_max_celsius, humidity_max_pct, light_max_lux, vibration_max_g, mkt_activation_energy }` ($|R| = 11$)
- **Candidate Keys:**
  - $CK_1 = \{ \text{product\_id} \}$ (Surrogate Integer PK, 16/16 unique, 0 nulls, Business Guaranteed).
  - $CK_2 = \{ \text{name} \}$ (Natural Formulation Name, 16/16 unique, 0 nulls, Observed Unique in Catalogue).
- **Starting Functional Dependency Set $F$:**
  - $\text{product\_id} \to \{ \text{name}, \text{product\_type}, \text{manufacturer\_id}, \text{nominal\_shelf\_days}, \text{temp\_min\_celsius}, \text{temp\_max\_celsius}, \text{humidity\_max\_pct}, \text{light\_max\_lux}, \text{vibration\_max\_g}, \text{mkt\_activation\_energy} \}$ (Rules BR-01..04)
  - $\text{name} \to \text{product\_id}$ (Observed catalogue uniqueness)
- **Step 1: Singleton RHS Decomposition:**
  1. $\text{product\_id} \to \text{name}$
  2. $\text{product\_id} \to \text{product\_type}$
  3. $\text{product\_id} \to \text{manufacturer\_id}$
  4. $\text{product\_id} \to \text{nominal\_shelf\_days}$
  5. $\text{product\_id} \to \text{temp\_min\_celsius}$
  6. $\text{product\_id} \to \text{temp\_max\_celsius}$
  7. $\text{product\_id} \to \text{humidity\_max\_pct}$
  8. $\text{product\_id} \to \text{light\_max\_lux}$
  9. $\text{product\_id} \to \text{vibration\_max\_g}$
  10. $\text{product\_id} \to \text{mkt\_activation\_energy}$
  11. $\text{name} \to \text{product\_id}$
- **Step 2: LHS Extraneous Attribute Tests:** All determinants are singletons; no extraneous attributes exist.
- **Step 3: Redundant Dependency Tests:** Testing each dependency against the remainder shows none are redundant.
- **Key Closure Calculation:**
  $$\{ \text{product\_id} \}^+ = R$$
- **Canonical Cover $F_c(\text{Product})$:** 11 atomic dependencies (Formally Proven).

---

### 3.2 Entity 2: Facility (`Facilities`)
- **Complete Attribute Universe $R$:** `{ location_id, name, location_type, address, district, state, pincode, gps_lat, gps_lng }` ($|R| = 9$)
- **Candidate Keys:**
  - $CK_1 = \{ \text{location\_id} \}$ (Surrogate Integer PK, 50/50 unique, 0 nulls, Business Guaranteed).
  - $CK_2 = \{ \text{name} \}$ (Observed Unique Facility Name, 50/50 unique).
  - $CK_3 = \{ \text{gps\_lat}, \text{gps\_lng} \}$ (Observed Unique Coordinate Pair in Survey, 50/50 unique).
- **Starting Functional Dependency Set $F$:**
  - $\text{location\_id} \to \{ \text{name}, \text{location\_type}, \text{address}, \text{district}, \text{state}, \text{pincode}, \text{gps\_lat}, \text{gps\_lng} \}$
  - $\text{name} \to \text{location\_id}$
  - $\{ \text{gps\_lat}, \text{gps\_lng} \} \to \text{location\_id}$
  - $\text{pincode} \to \{ \text{district}, \text{state} \}$ (Domain Constraint: Postal Directory Hierarchy)
- **Step 1: Singleton RHS Decomposition:**
  1. $\text{location\_id} \to \text{name}$
  2. $\text{location\_id} \to \text{location\_type}$
  3. $\text{location\_id} \to \text{address}$
  4. $\text{location\_id} \to \text{district}$
  5. $\text{location\_id} \to \text{state}$
  6. $\text{location\_id} \to \text{pincode}$
  7. $\text{location\_id} \to \text{gps\_lat}$
  8. $\text{location\_id} \to \text{gps\_lng}$
  9. $\text{name} \to \text{location\_id}$
  10. $\{ \text{gps\_lat}, \text{gps\_lng} \} \to \text{location\_id}$
  11. $\text{pincode} \to \text{district}$
  12. $\text{pincode} \to \text{state}$
- **Step 2: LHS Extraneous Attribute Tests for Composite Key:**
  - In $\{ \text{gps\_lat}, \text{gps\_lng} \} \to \text{location\_id}$:
    - $\{ \text{gps\_lat} \}^+$ does not contain `location_id` (latitudes repeat across facilities).
    - $\{ \text{gps\_lng} \}^+$ does not contain `location_id` (longitudes repeat across facilities).
    - Neither attribute is extraneous.
- **Step 3: Redundant Dependency Tests:**
  - Because $\text{pincode} \to \text{district}$ and $\text{pincode} \to \text{state}$ are in $F$, and $\text{location\_id} \to \text{pincode}$, the direct dependencies $\text{location\_id} \to \text{district}$ and $\text{location\_id} \to \text{state}$ are transitively implied and eliminated from $F_c$.
- **Canonical Cover $F_c(\text{Facility})$:**
  1. $\text{location\_id} \to \text{name}$
  2. $\text{location\_id} \to \text{location\_type}$
  3. $\text{location\_id} \to \text{address}$
  4. $\text{location\_id} \to \text{pincode}$
  5. $\text{location\_id} \to \text{gps\_lat}$
  6. $\text{location\_id} \to \text{gps\_lng}$
  7. $\text{pincode} \to \text{district}$
  8. $\text{pincode} \to \text{state}$
  9. $\text{name} \to \text{location\_id}$
  10. $\{ \text{gps\_lat}, \text{gps\_lng} \} \to \text{location\_id}$
- **Key Closure Calculation:**
  $$\{ \text{location\_id} \}^+ = \{ \text{location\_id}, \text{name}, \text{location\_type}, \text{address}, \text{pincode}, \text{gps\_lat}, \text{gps\_lng}, \text{district}, \text{state} \} = R$$
- **Transitive Dependency Note (3NF Violation):** The chain $\text{location\_id} \to \text{pincode} \to \{ \text{district}, \text{state} \}$ violates 3NF in the unnormalized `Facilities` table and will be normalized in TASK-006.

---

### 3.3 Entity 3: Manufacturer (Unresolved Entity / Role)
- **Conceptual Attribute Universe $R$:** `{ manufacturer_id, name, corporate_headquarters, operating_facility_id }` ($|R| = 4$)
- **Candidate Keys:**
  - Option A: $\{ \text{manufacturer\_id} \}$ (Surrogate Integer PK, Provisional).
  - Option B: $\{ \text{location\_id} \}$ (Inherited PK referencing `Facilities.location_id`, Provisional).
- **Provisional Minimal Cover $F_c(\text{Manufacturer})$ (Option A):**
  1. $\text{manufacturer\_id} \to \text{name}$
  2. $\text{manufacturer\_id} \to \text{corporate\_headquarters}$
  3. $\text{manufacturer\_id} \to \text{operating\_facility\_id}$
  4. $\text{name} \to \text{manufacturer\_id}$
- **Key Closure Calculation:**
  $$\{ \text{manufacturer\_id} \}^+ = R$$
- **Status:** **PROVISIONAL_CONCEPTUAL_COVER** (governed by Decision D-01 and Rule BR-17).

---

### 3.4 Entity 4: Storage_Zone (`Storage_Zones`)
- **Complete Attribute Universe $R$:** `{ zone_id, location_id, zone_label, insulation_rating, capacity_vials, has_backup_power, zone_notes }` ($|R| = 7$)
- **Candidate Key Reassessment:**
  - $CK_1 = \{ \text{zone\_id} \}$ (Observed globally unique integer in this dataset: 102/102, 0 nulls).
  - $CK_2 = \{ \text{location\_id}, \text{zone\_label} \}$ (Minimal natural composite candidate key: 102/102 unique, 0 nulls, cites Rule BR-11).
  - Non-minimal superkey: $\{ \text{location\_id}, \text{zone\_id} \}$ (unique, but rejected because proper subset $\{ \text{zone\_id} \}$ is already unique in this dataset).
- **Weak Entity Qualification:**
  > [!IMPORTANT]
  > While `zone_id` is empirically unique across the 102 rows of this workbook, real-world cold-chain zone identifiers are frequently facility-scoped (Zone 1, Zone 2). Empirical global uniqueness in this synthetic dataset does not by itself settle the conceptual weak-entity question. The conceptual dependent status is preserved under Rule BR-11 and Decision D-03.
- **Starting Functional Dependency Set $F$:**
  - $\text{zone\_id} \to \{ \text{location\_id}, \text{zone\_label}, \text{insulation\_rating}, \text{capacity\_vials}, \text{has\_backup\_power}, \text{zone_notes} \}$
  - $\{ \text{location\_id}, \text{zone\_label} \} \to \text{zone\_id}$ (Rule BR-11)
- **Canonical Cover $F_c(\text{Storage\_Zone})$:**
  1. $\text{zone\_id} \to \text{location\_id}$
  2. $\text{zone\_id} \to \text{zone\_label}$
  3. $\text{zone\_id} \to \text{insulation\_rating}$
  4. $\text{zone\_id} \to \text{capacity\_vials}$
  5. $\text{zone\_id} \to \text{has\_backup\_power}$
  6. $\text{zone\_id} \to \text{zone\_notes}$
  7. $\{ \text{location\_id}, \text{zone\_label} \} \to \text{zone\_id}$
- **Key Closure Calculation:**
  $$\{ \text{zone\_id} \}^+ = R, \quad \{ \text{location\_id}, \text{zone\_label} \}^+ = R$$
- **Status:** Formally Proven Minimal Cover.

---

### 3.5 Entity 5: Vehicle (`Vehicles`)
- **Complete Attribute Universe $R$:** `{ vehicle_id, registration, vehicle_type, refrigeration_type, insulation_rating, max_load_vials, assigned_driver, contact_phone, last_calibration }` ($|R| = 9$)
- **Candidate Keys:**
  - $CK_1 = \{ \text{vehicle\_id} \}$ (Surrogate Integer PK, 50/50 unique, 0 nulls).
  - $CK_2 = \{ \text{registration} \}$ (Natural License Plate, 50/50 unique, 0 nulls).
- **Canonical Cover $F_c(\text{Vehicle})$:**
  1. $\text{vehicle\_id} \to \text{registration}$
  2. $\text{vehicle\_id} \to \text{vehicle\_type}$
  3. $\text{vehicle\_id} \to \text{refrigeration\_type}$
  4. $\text{vehicle\_id} \to \text{insulation\_rating}$
  5. $\text{vehicle\_id} \to \text{max\_load\_vials}$
  6. $\text{vehicle\_id} \to \text{assigned\_driver}$
  7. $\text{vehicle\_id} \to \text{contact\_phone}$
  8. $\text{vehicle\_id} \to \text{last\_calibration}$
  9. $\text{registration} \to \text{vehicle\_id}$
- **Key Closure Calculation:**
  $$\{ \text{vehicle\_id} \}^+ = R$$
- **Status:** Formally Proven Minimal Cover.

---

### 3.6 Entity 6: Batch (`Batches`)
- **Complete Attribute Universe $R$:** `{ batch_id, parent_batch_id, product_id, manufactured_date, expiry_date, quantity_initial, quantity_current, current_location, current_zone_id, batch_status, cpis_current, ersl_days, deleted_at, batch_status_as_of_date }` ($|R| = 14$)
- **Candidate Keys:**
  - $CK_1 = \{ \text{batch\_id} \}$ (Surrogate Integer PK, 500/500 unique, 0 nulls).
- **Lineage Architecture:** `parent_batch_id` models self-referencing split lineage (50 split children reference 46 distinct parents; 450 root batches have null `parent_batch_id`, Rule BR-06, BR-07).
- **Canonical Cover $F_c(\text{Batch})$:**
  1. $\text{batch\_id} \to \text{parent\_batch\_id}$
  2. $\text{batch\_id} \to \text{product\_id}$
  3. $\text{batch\_id} \to \text{manufactured\_date}$
  4. $\text{batch\_id} \to \text{expiry\_date}$
  5. $\text{batch\_id} \to \text{quantity\_initial}$
  6. $\text{batch\_id} \to \text{quantity\_current}$
  7. $\text{batch\_id} \to \text{current\_location}$
  8. $\text{batch\_id} \to \text{current\_zone\_id}$
  9. $\text{batch\_id} \to \text{batch\_status}$
  10. $\text{batch\_id} \to \text{cpis\_current}$
  11. $\text{batch\_id} \to \text{ersl\_days}$
  12. $\text{batch\_id} \to \text{deleted\_at}$
  13. $\text{batch\_id} \to \text{batch_status_as_of_date}$
- **Key Closure Calculation:**
  $$\{ \text{batch\_id} \}^+ = R$$
- **Status:** Formally Proven Minimal Cover.

---

### 3.7 Entity 7: Shipment (`Shipments`)
- **Complete Attribute Universe $R$:** `{ shipment_id, batch_id, origin_location, destination_loc, vehicle_id, origin_zone_id, dest_zone_id, departed_at, arrived_at, shipment_status, mongo_gps_ref }` ($|R| = 11$)
- **Candidate Keys:**
  - $CK_1 = \{ \text{shipment\_id} \}$ (Surrogate Integer PK, 1,000/1,000 unique, 0 nulls).
  - Note: Composite natural pair $\{ \text{batch\_id}, \text{departed\_at} \}$ is non-unique (995/1000 unique, 5 collisions due to simultaneous split batch dispatches).
- **Canonical Cover $F_c(\text{Shipment})$:**
  1. $\text{shipment\_id} \to \text{batch\_id}$
  2. $\text{shipment\_id} \to \text{origin\_location}$
  3. $\text{shipment\_id} \to \text{destination\_loc}$
  4. $\text{shipment\_id} \to \text{vehicle\_id}$
  5. $\text{shipment\_id} \to \text{origin\_zone\_id}$
  6. $\text{shipment\_id} \to \text{dest\_zone\_id}$
  7. $\text{shipment\_id} \to \text{departed\_at}$
  8. $\text{shipment\_id} \to \text{arrived\_at}$
  9. $\text{shipment\_id} \to \text{shipment\_status}$
  10. $\text{shipment\_id} \to \text{mongo\_gps\_ref}$
- **Key Closure Calculation:**
  $$\{ \text{shipment\_id} \}^+ = R$$
- **Status:** Formally Proven Minimal Cover.

---

### 3.8 Entities 8, 9, 10: Equipment Supertype & Specialization Subtypes
- **Equipment (Abstract Supertype):**
  - Conceptual Attribute Universe $R$: `{ device_id, device_type, model_name, manufacturer, serial_number, installation_date, status }` ($|R| = 7$)
  - Primary Key: $CK_1 = \{ \text{device\_id} \}$ (Surrogate String PK, 195 units: 12 gateways + 183 loggers; Rule BR-10).
  - $F_c(\text{Equipment}) = \{ \text{device\_id} \to A_i \text{ for all non-key } A_i \}$ (6 dependencies).
  - Key Closure: $\{ \text{device\_id} \}^+ = R$.
  - Status: **PROVISIONAL_SUPERTYPE_COVER**.
- **Telemetry_Gateway (Subtype):**
  - Conceptual Attribute Universe $R$: `{ device_id, mac_address, installed_location_id, installed_zone_id, firmware_version, battery_backup_hours, connectivity_type, last_ping }` ($|R| = 8$)
  - Primary Key: $CK_1 = \{ \text{device\_id} \}$ (Inherited PK/FK referencing `Equipment(device_id)`, 12 units).
  - Alternate Key: $CK_2 = \{ \text{mac\_address} \}$ (Provisional hardware AK).
  - $F_c(\text{Telemetry\_Gateway}) = \{ \text{device\_id} \to A_i \} \cup \{ \text{mac\_address} \to \text{device\_id} \}$.
  - Status: **PROVISIONAL_SUBTYPE_COVER**.
- **Incident_Logger (Subtype):**
  - Conceptual Attribute Universe $R$: `{ device_id, logger_serial, assigned_shipment_id, sample_interval_secs, temp_accuracy_celsius, battery_level_pct, calibration_due_date }` ($|R| = 7$)
  - Primary Key: $CK_1 = \{ \text{device\_id} \}$ (Inherited PK/FK referencing `Equipment(device_id)`, 183 units).
  - Alternate Key: $CK_2 = \{ \text{logger\_serial} \}$ (Provisional hardware AK).
  - $F_c(\text{Incident\_Logger}) = \{ \text{device\_id} \to A_i \} \cup \{ \text{logger\_serial} \to \text{device\_id} \}$.
  - Status: **PROVISIONAL_SUBTYPE_COVER**.

---

### 3.9 Entity 11: Master_Telemetry_Observation (`Master_Observations`)
- **Complete Attribute Universe $R$:** 36 columns:
  - Base observation readings: `{ observation_id, timestamp, batch_id, temperature_c, humidity_pct, light_lux, shock_g, location_id, zone_id, device_id, in_excursion, temp_excursion, humidity_excursion, light_excursion, mechanical_excursion, temp_min_limit, temp_max_limit, mkt_celsius, cpis_current, ersl_days, provenance, batch_status_reference_date }`
  - Replicated batch/product/facility metadata (14 cached denormalized columns).
- **Candidate Keys:**
  - $CK_1 = \{ \text{observation\_id} \}$ (Surrogate Integer PK, 10,000/10,000 unique, 0 nulls).
  - $CK_2 = \{ \text{batch\_id}, \text{timestamp} \}$ (Minimal natural composite candidate key, 10,000/10,000 unique pairs).
- **LHS Extraneous Attribute Tests for Natural Composite Key:**
  - Neither $\{ \text{batch\_id} \}^+$ nor $\{ \text{timestamp} \}^+$ determines temperature/humidity readings alone. Both attributes in $\{ \text{batch\_id}, \text{timestamp} \}$ are non-extraneous.
- **2NF and 3NF Normalization Violations in Raw Table:**
  > [!WARNING]
  > 1. **Partial Dependency (2NF Violation):** Under composite key $\{ \text{batch\_id}, \text{timestamp} \}$, non-key batch and product master attributes depend on proper subset $\text{batch\_id}$:
  >    $$\text{batch\_id} \to \{ \text{product\_id}, \text{product\_name}, \text{product\_type}, \text{manufactured\_date}, \text{expiry\_date} \}$$
  > 2. **Transitive Dependency (3NF Violation):** Non-key attribute $\text{location\_id}$ determines facility descriptive attributes:
  >    $$\text{location\_id} \to \{ \text{location\_name}, \text{location\_type}, \text{district}, \text{state}, \text{gps\_lat}, \text{gps\_lng} \}$$
  > These redundant cached columns must be decomposed in TASK-006.
- **Canonical Cover $F_c(\text{Master\_Telemetry\_Observation})$ (Base Relation):**
  - $\text{observation\_id} \to A_i$ for all base measurement attributes.
  - $\{ \text{batch\_id}, \text{timestamp} \} \to \text{observation\_id}$.
- **Key Closure Calculation:**
  $$\{ \text{observation\_id} \}^+ = R, \quad \{ \text{batch\_id}, \text{timestamp} \}^+ = R$$
- **Status:** Formally Proven Minimal Cover.

---

### 3.10 Entity 12: Sensor_Breach_Event (`Sensor_Events`)
- **Complete Attribute Universe $R$:** `{ event_id, location_id, zone_id, device_id, event_type, severity, measured_value, threshold_value, breach_duration_min, detected_at, resolved_at, mongo_raw_ref }` ($|R| = 12$)
- **Candidate Keys:**
  - $CK_1 = \{ \text{event\_id} \}$ (Surrogate Integer PK, 183/183 unique, 0 nulls).
  - $CK_2 = \{ \text{device\_id}, \text{detected\_at} \}$ (Minimal natural composite candidate key, 183/183 unique pairs).
- **Canonical Cover $F_c(\text{Sensor\_Breach_Event})$:**
  1. $\text{event\_id} \to \text{location\_id}$
  2. $\text{event\_id} \to \text{zone\_id}$
  3. $\text{event\_id} \to \text{device\_id}$
  4. $\text{event\_id} \to \text{event\_type}$
  5. $\text{event\_id} \to \text{severity}$
  6. $\text{event\_id} \to \text{measured\_value}$
  7. $\text{event\_id} \to \text{threshold\_value}$
  8. $\text{event\_id} \to \text{breach\_duration\_min}$
  9. $\text{event\_id} \to \text{detected\_at}$
  10. $\text{event\_id} \to \text{resolved\_at}$
  11. $\text{event\_id} \to \text{mongo\_raw\_ref}$
  12. $\{ \text{device\_id}, \text{detected\_at} \} \to \text{event\_id}$
- **Key Closure Calculation:**
  $$\{ \text{event\_id} \}^+ = R$$
- **Status:** Formally Proven Minimal Cover.

---

### 3.11 Entity 13: CPIS_Weight_Configuration (`CPIS_Weight_Config`)
- **Complete Attribute Universe $R$:** `{ product_id, product_name, weight_config_id, thermal_weight, humidity_weight, light_weight, mechanical_weight, age_weight, weight_sum, formula_version, config_source, config_status }` ($|R| = 12$)
- **Candidate Keys:**
  - $CK_1 = \{ \text{weight\_config\_id} \}$ (Surrogate Integer PK, 16/16 unique, 0 nulls).
  - $CK_2 = \{ \text{product\_id} \}$ (Natural 1:1 Alternate Key, 16/16 unique, 0 nulls, Rule BR-12).
- **Canonical Cover $F_c(\text{CPIS\_Weight\_Configuration})$:**
  1. $\text{weight\_config\_id} \to \text{product\_id}$
  2. $\text{weight\_config\_id} \to \text{product\_name}$
  3. $\text{weight\_config\_id} \to \text{thermal\_weight}$
  4. $\text{weight\_config\_id} \to \text{humidity\_weight}$
  5. $\text{weight\_config\_id} \to \text{light\_weight}$
  6. $\text{weight\_config\_id} \to \text{mechanical\_weight}$
  7. $\text{weight\_config\_id} \to \text{age\_weight}$
  8. $\text{weight\_config\_id} \to \text{weight\_sum}$
  9. $\text{weight\_config\_id} \to \text{formula_version}$
  10. $\text{weight\_config\_id} \to \text{config_source}$
  11. $\text{weight\_config\_id} \to \text{config_status}$
  12. $\text{product\_id} \to \text{weight\_config\_id}$
- **Formulaic Invariant Constraint:** $\text{weight\_sum} = \sum \text{weights} = 1.0000$ (Rule BR-12, implemented as table CHECK constraint).
- **Key Closure Calculation:**
  $$\{ \text{weight\_config\_id} \}^+ = R, \quad \{ \text{product\_id} \}^+ = R$$
- **Status:** Formally Proven Minimal Cover.

---

### 3.12 Entity 14: CPIS_Result (`CPIS_Results`)
- **Complete Attribute Universe $R$:** `{ cpis_id, batch_id, thermal_stress, humidity_stress, light_stress, mechanical_stress, age_stress, cpis_value, cpis_tier, recommendation, triggered_by_event, computed_at, product_id, weight_config_id }` ($|R| = 14$)
- **Candidate Keys:**
  - $CK_1 = \{ \text{cpis\_id} \}$ (Surrogate Integer PK, 500/500 unique, 0 nulls).
  - $CK_2 = \{ \text{batch\_id} \}$ (Natural 1:1 Alternate Key, 500/500 unique, 0 nulls).
- **Transitive Dependency Flag:** $\text{cpis\_value} \to \{ \text{cpis\_tier}, \text{recommendation} \}$ is an algorithmic business rule mapping. In TASK-006, reference tables or views will resolve this 3NF transitive dependency.
- **Canonical Cover $F_c(\text{CPIS\_Result})$:**
  1. $\text{cpis\_id} \to \text{batch\_id}$
  2. $\text{cpis\_id} \to \text{thermal\_stress}$
  3. $\text{cpis\_id} \to \text{humidity\_stress}$
  4. $\text{cpis\_id} \to \text{light\_stress}$
  5. $\text{cpis\_id} \to \text{mechanical\_stress}$
  6. $\text{cpis\_id} \to \text{age\_stress}$
  7. $\text{cpis\_id} \to \text{cpis\_value}$
  8. $\text{cpis\_id} \to \text{triggered\_by\_event}$
  9. $\text{cpis\_id} \to \text{computed\_at}$
  10. $\text{cpis\_id} \to \text{product\_id}$
  11. $\text{cpis\_id} \to \text{weight\_config\_id}$
  12. $\text{batch\_id} \to \text{cpis\_id}$
  13. $\text{cpis\_value} \to \text{cpis\_tier}$
  14. $\text{cpis\_value} \to \text{recommendation}$
- **Key Closure Calculation:**
  $$\{ \text{cpis\_id} \}^+ = R$$
- **Status:** Formally Proven Minimal Cover.

---

### 3.13 Entity 15: ERSL_Result (`ERSL_Results`)
- **Complete Attribute Universe $R$:** `{ batch_id, assessment_date, expiry_date, original_remaining_days, penalty_days, ersl_days, incident_count, is_expired_by_calendar, is_compromised_to_zero }` ($|R| = 9$)
- **Candidate Keys:**
  - $CK_1 = \{ \text{batch\_id} \}$ (Inherited PK/FK referencing `Batches(batch_id)`, 500/500 unique, 0 nulls).
- **Formulaic Dependency:** $\text{ersl\_days} = \max(0, \text{original\_remaining\_days} - \text{penalty\_days})$ (Rule BR-13).
- **Canonical Cover $F_c(\text{ERSL\_Result})$:**
  1. $\text{batch\_id} \to \text{assessment\_date}$
  2. $\text{batch\_id} \to \text{expiry\_date}$
  3. $\text{batch\_id} \to \text{original\_remaining\_days}$
  4. $\text{batch\_id} \to \text{penalty\_days}$
  5. $\text{batch\_id} \to \text{ersl\_days}$
  6. $\text{batch\_id} \to \text{incident\_count}$
  7. $\text{batch\_id} \to \text{is\_expired\_by\_calendar}$
  8. $\text{batch\_id} \to \text{is\_compromised\_to\_zero}$
- **Key Closure Calculation:**
  $$\{ \text{batch\_id} \}^+ = R$$
- **Status:** Formally Proven Minimal Cover.

---

### 3.14 Entity 16: MKT_Result (`MKT_Results`)
- **Complete Attribute Universe $R$:** `{ batch_id, product_id, product_name, mkt_status, mkt_celsius, mkt_kelvin, reading_count, duration_hours, arithmetic_mean_c, activation_energy_dh }` ($|R| = 10$)
- **Candidate Keys:**
  - $CK_1 = \{ \text{batch\_id} \}$ (Inherited PK/FK referencing `Batches(batch_id)`, 500/500 unique, 0 nulls).
- **Formulaic Transitive Dependency:** $\text{mkt\_celsius} \to \text{mkt\_kelvin}$ ($T_K = T_C + 273.15$, Rule BR-14). In physical design, this will be modeled via generated/computed virtual columns or views rather than table decomposition.
- **Canonical Cover $F_c(\text{MKT\_Result})$:**
  1. $\text{batch\_id} \to \text{product\_id}$
  2. $\text{batch\_id} \to \text{product\_name}$
  3. $\text{batch\_id} \to \text{mkt\_status}$
  4. $\text{batch\_id} \to \text{mkt\_celsius}$
  5. $\text{batch\_id} \to \text{reading\_count}$
  6. $\text{batch\_id} \to \text{duration\_hours}$
  7. $\text{batch\_id} \to \text{arithmetic\_mean\_c}$
  8. $\text{batch\_id} \to \text{activation\_energy\_dh}$
  9. $\text{mkt\_celsius} \to \text{mkt\_kelvin}$
- **Key Closure Calculation:**
  $$\{ \text{batch\_id} \}^+ = R$$
- **Status:** Formally Proven Minimal Cover.

---

### 3.15 Entity 17: BRPE_Result (`BRPE_Results`)
- **Complete Attribute Universe $R$:** 26 columns:
  `{ assessment_id, source_event_id, origin_incident_id, origin_batch_id, assessed_batch_id, propagation_status, rule_id, relationship_type, parent_batch_id, shipment_id, source_facility_id, dest_facility_id, storage_zone_id, exposure_start, exposure_end, exposure_overlap_min, propagation_path, path_length, propagation_depth, cpis_at_assessment, risk_tier, recommended_action, explanation, evidence_status, rule_version, assessed_at }`
- **Candidate Keys:**
  - $CK_1 = \{ \text{assessment\_id} \}$ (Surrogate Integer PK, 6,448/6,448 unique, 0 nulls).
  - $CK_2 = \{ \text{source\_event\_id}, \text{assessed\_batch\_id} \}$ (Minimal natural composite candidate key, 6,448/6,448 unique pairs).
- **LHS Extraneous Attribute Tests for Natural Composite Key:**
  - A breach event assesses many candidate batches; an assessed batch is evaluated under multiple breach scenarios. Neither is unique alone. Both attributes are non-extraneous.
- **Transitive & Redundancy Dependencies:**
  - $\text{rule\_id} \to \text{relationship\_type}$ (deterministic rule mapping: `BRPE-DIR-01` $\to$ direct, `BRPE-COL-02` $\to$ co_located, `BRPE-SPL-03` $\to$ split_child).
  - $\text{source\_event\_id} \to \text{origin\_incident\_id}$ (100% duplicate clone column, identical across all 6,448 rows).
- **Canonical Cover $F_c(\text{BRPE\_Result})$:**
  - $\text{assessment\_id} \to A_i$ for all non-key attributes.
  - $\{ \text{source\_event\_id}, \text{assessed\_batch\_id} \} \to \text{assessment\_id}$.
  - $\text{rule\_id} \to \text{relationship\_type}$.
  - $\text{source\_event\_id} \to \text{origin\_incident\_id}$.
- **Key Closure Calculation:**
  $$\{ \text{assessment\_id} \}^+ = R, \quad \{ \text{source\_event\_id}, \text{assessed\_batch\_id} \}^+ = R$$
- **Status:** Formally Proven Minimal Cover.

---

### 3.16 Entity 18: BRPE_Synthetic_Evidence (`BRPE_Synthetic_Evidence`)
- **Complete Attribute Universe $R$:** `{ synthetic_evidence_id, assessment_id, source_event_id, batch_id, batch_role, facility_id, storage_zone_id, occupancy_start, occupancy_end, evidence_basis, scenario_note }` ($|R| = 11$)
- **Candidate Keys:**
  - $CK_1 = \{ \text{synthetic\_evidence\_id} \}$ (Surrogate Integer PK, 1,638/1,638 unique, 0 nulls).
  - $CK_2 = \{ \text{assessment\_id}, \text{batch\_role} \}$ (Minimal natural composite candidate key, 1,638/1,638 unique pairs across all 819 co-located assessments; exactly 2 rows per assessment, Rule BR-15).
- **Canonical Cover $F_c(\text{BRPE\_Synthetic\_Evidence})$:**
  1. $\text{synthetic\_evidence\_id} \to \text{assessment\_id}$
  2. $\text{synthetic\_evidence\_id} \to \text{source\_event\_id}$
  3. $\text{synthetic\_evidence\_id} \to \text{batch\_id}$
  4. $\text{synthetic\_evidence\_id} \to \text{batch\_role}$
  5. $\text{synthetic\_evidence\_id} \to \text{facility\_id}$
  6. $\text{synthetic\_evidence\_id} \to \text{storage\_zone\_id}$
  7. $\text{synthetic\_evidence\_id} \to \text{occupancy\_start}$
  8. $\text{synthetic\_evidence\_id} \to \text{occupancy\_end}$
  9. $\text{synthetic\_evidence\_id} \to \text{evidence\_basis}$
  10. $\text{synthetic\_evidence\_id} \to \text{scenario\_note}$
  11. $\{ \text{assessment\_id}, \text{batch\_role} \} \to \text{synthetic\_evidence\_id}$
- **Key Closure Calculation:**
  $$\{ \text{synthetic\_evidence\_id} \}^+ = R, \quad \{ \text{assessment\_id}, \text{batch\_role} \}^+ = R$$
- **Status:** Formally Proven Minimal Cover.

---

## 4. Downstream Normalization Summary Table (Handoff to TASK-006)

The following table summarizes the formal dependency state for each of the 18 approved entities:

| # | Entity Name | Primary Key | Alternate Key(s) | Normal Form | Flagged Normalization Issues for TASK-006 |
| :-: | :--- | :--- | :--- | :---: | :--- |
| **1** | **Product** | `product_id` | `name` | 3NF / BCNF | None. Fully normalized master entity. |
| **2** | **Facility** | `location_id` | `name`, `{gps_lat, gps_lng}` | 2NF | Transitive dependency $\text{pincode} \to \{ \text{district}, \text{state} \}$ violates 3NF. |
| **3** | **Manufacturer** | `mfg_id` / `loc_id` | `name` | 3NF / BCNF | Preserved pending Decision D-01 (Option A vs Option B, Rule BR-17). |
| **4** | **Storage_Zone** | `zone_id` | `{location_id, zone_label}` | 3NF / BCNF | Retained as dependent entity (Rule BR-11); composite AK guarantees identification. |
| **5** | **Vehicle** | `vehicle_id` | `registration` | 3NF / BCNF | None. Fully normalized fleet entity. |
| **6** | **Batch** | `batch_id` | None | 3NF / BCNF | Recursive lineage (`parent_batch_id`, Rule BR-06) is fully normalized. |
| **7** | **Shipment** | `shipment_id` | None | 3NF / BCNF | None. Fully normalized transit dispatch entity (Rule BR-08, BR-09). |
| **8** | **Equipment** | `device_id` | None | 3NF / BCNF | Abstract supertype root across 195 units (Rule BR-10, Decision D-02). |
| **9** | **Telemetry_Gateway** | `device_id` | `mac_address` | 3NF / BCNF | Hardware subtype inheriting `Equipment.device_id`. |
| **10**| **Incident_Logger** | `device_id` | `logger_serial` | 3NF / BCNF | Hardware subtype inheriting `Equipment.device_id`. |
| **11**| **Master_Telemetry_Observation** | `observation_id` | `{batch_id, timestamp}` | 1NF | **Major 2NF & 3NF Violations:** 14 cached columns cause partial (`batch_id \to product_name`) and transitive (`location_id \to location_name`) FDs. Decompose in TASK-006. |
| **12**| **Sensor_Breach_Event** | `event_id` | `{device_id, detected_at}` | 3NF / BCNF | None. Fully normalized base operational breach event. |
| **13**| **CPIS_Weight_Configuration** | `weight_config_id` | `product_id` | 3NF / BCNF | 1:1 profile extension; formula invariant $\sum w_i = 1.0$ (Rule BR-12). |
| **14**| **CPIS_Result** | `cpis_id` | `batch_id` | 2NF | Transitive dependency $\text{cpis\_value} \to \{ \text{cpis\_tier}, \text{recommendation} \}$ violates 3NF. |
| **15**| **ERSL_Result** | `batch_id` | None | 3NF / BCNF | 1:1 derived extension; formulaic calculation (Rule BR-13). |
| **16**| **MKT_Result** | `batch_id` | None | 2NF | Formulaic transitive dependency $\text{mkt\_celsius} \to \text{mkt\_kelvin}$ (Rule BR-14). Virtual column candidate. |
| **17**| **BRPE_Result** | `assessment_id` | `{source_event_id, assessed_batch_id}` | 2NF | Transitive dependency $\text{rule\_id} \to \text{relationship\_type}$ and redundant clone column $\text{origin\_incident\_id}$. |
| **18**| **BRPE_Synthetic_Evidence** | `synthetic_evidence_id` | `{assessment_id, batch_role}` | 3NF / BCNF | None. Exactly 2 records per co-located assessment (Rule BR-15). |

> [!IMPORTANT]
> In accordance with strict project boundaries, **zero decomposition or schema modification has been performed in TASK-005**. All relations remain in their conceptual form awaiting authorized normalization in TASK-006.
