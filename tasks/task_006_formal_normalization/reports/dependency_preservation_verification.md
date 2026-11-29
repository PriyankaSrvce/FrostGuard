# FROSTGUARD — Dependency-Preservation Verification Report
## Formal Relational Dependency-Preservation Proofs for TASK-006 (Final Technical Audit Edition)

- **Task ID:** `TASK-006`
- **Document:** Dependency-Preservation Verification Audit
- **Phase:** Phase 4 — Formal Relational Normalization
- **Authoritative Workbook SHA-256:** `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d` (**100% Immutable**)
- **Baseline Canonical Cover:** Exactly **38 Functional Dependencies** from TASK-005

---

## 1. Formal Mathematical Foundation & Inventory Reconciliation

In relational database theory, let $R$ be a relation schema with functional dependency set $F$, and let $D = \{ R_1, R_2, \dots, R_k \}$ be a decomposition of $R$.

### Projection of Functional Dependencies
For each relation $R_i \in D$, the **projection of $F$ onto $R_i$**, denoted $\pi_{R_i}(F)$, is defined as:

$$\pi_{R_i}(F) = \{ X \to Y \in F^+ \mid X \cup Y \subseteq R_i \}$$

### Definition of Dependency Preservation
A decomposition $D$ is **dependency-preserving** if and only if the union of the projected functional dependencies logically implies the original functional dependency set $F$:

$$\left( \bigcup_{i=1}^k \pi_{R_i}(F) \right)^+ = F^+$$

### Reconciling the 38-FD Inventory against the Preservation Taxonomy
In the previous audit draft, an inventory total of 39 was incorrectly reported because an intra-row table `CHECK` constraint (`weight_sum = 1.0` in `CPIS_Weight_Configuration`) was counted as if it were an independent functional dependency. 

In this reconciled baseline:
- The authoritative TASK-005 register contains exactly **38 original functional dependencies** (`FD-PROD-01` through `FD-SYNE-02`).
- Non-FD constraints (such as `CHECK` constraints) are strictly separated from functional dependencies.
- Every single one of the **38 original functional dependencies** is accounted for below by its exact TASK-005 identifier.

---

## 2. Complete Inventory of All 38 Original Functional Dependencies

The table below reconciles all 38 functional dependencies established in [functional_dependency_register.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_005_key_fd_analysis/reports/functional_dependency_register.csv):

| FD ID | Entity / Relation | Determinant $\to$ Dependent Attributes | TASK-005 Provenance | Preservation Classification & Operational Enforcement Tier |
| :--- | :--- | :--- | :--- | :--- |
| **`FD-PROD-01`** | `Product` | $\text{product\_id} \to \text{name, product\_type, mfg\_id, tolerances...}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_Product` (`PRIMARY KEY (product_id)`). |
| **`FD-PROD-02`** | `Product` | $\text{name} \to \text{product\_id}$ | `EMPIRICALLY_OBSERVED` | **Empirical Dataset Property:** Observed unique drug formulation name across 16 catalogue products (16/16); preserved as empirical dataset property, NOT enforced as a mandatory database UNIQUE constraint without business/legal justification. |
| **`FD-FAC-01`** | `Facility` | $\text{location\_id} \to \text{name, type, address, district, state, pin, GPS}$ | `BUSINESS_RULE` | **Tier 2 (Master Relation & Transitive Projection):** $\text{location\_id} \to \text{pincode}$ preserved in `Facility`; $\text{pincode} \to \{ \text{district}, \text{state} \}$ preserved in `Postal_Code_Directory` (`FD-FAC-04`). Transitivity in $F^+$ preserves the full dependency. |
| **`FD-FAC-02`** | `Facility` | $\text{name} \to \text{location\_id}$ | `EMPIRICALLY_OBSERVED` | **Empirical Dataset Property:** Observed unique facility name across 50 network facilities in sample (50/50); preserved as empirical dataset property, NOT enforced as a mandatory database UNIQUE constraint without business/legal justification. |
| **`FD-FAC-03`** | `Facility` | $\{\text{gps\_lat}, \text{gps\_lng}\} \to \text{location\_id}$ | `EMPIRICALLY_OBSERVED` | **Empirical Dataset Property:** Observed unique geographic coordinate survey pair in 50-site sample (50/50); preserved as empirical dataset property, NOT enforced as a mandatory database UNIQUE constraint without business/legal justification. |
| **`FD-FAC-04`** | `Postal_Code_Directory` | $\text{pincode} \to \{ \text{district}, \text{state} \}$ | `CONDITIONAL_DOMAIN_ASSUMPTION` | **Tier 2 (Conditional Dependency):** Extracted via DEC-02; enforced natively via `PK_Postal_Code_Directory` (`PRIMARY KEY (pincode)`), conditional on external postal domain directory assumption (no approved business rule in TASK-004; holds empirically across 50/50 rows in synthetic Facilities worksheet). |
| **`FD-MFG-01`** | `Manufacturer` | $\text{manufacturer\_id} \to \text{name, corporate\_hq, operating\_facility\_id}$| `PROVISIONAL_CONCEPTUAL` | **Tier 1 (Pure Relational FD):** Enforced natively under Decision D-01 (Option A PK). |
| **`FD-ZONE-01`** | `Storage_Zone` | $\text{zone\_id} \to \text{location\_id, zone\_label, insulation, capacity...}$ | `PROVISIONAL_CONCEPTUAL` | **Tier 1 (Guaranteed Structural Key):** Declared surrogate primary key under Decision D-03 (Option B); enforced natively via `PK_Storage_Zone` (`PRIMARY KEY (zone_id)`). |
| **`FD-ZONE-02`** | `Storage_Zone` | $\{\text{location\_id}, \text{zone\_label}\} \to \text{zone\_id}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `AK_Storage_Zone_Composite` (`UNIQUE (location_id, zone_label)`). |
| **`FD-VEH-01`** | `Vehicle` | $\text{vehicle\_id} \to \text{registration, type, insulation, capacity...}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_Vehicle` (`PRIMARY KEY (vehicle_id)`). |
| **`FD-VEH-02`** | `Vehicle` | $\text{registration} \to \text{vehicle\_id}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `AK_Vehicle_Registration` (`UNIQUE (registration)`). |
| **`FD-BAT-01`** | `Batch` | $\text{batch\_id} \to \text{parent\_batch\_id, product\_id, dates, status...}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_Batch` (`PRIMARY KEY (batch_id)`). |
| **`FD-SHIP-01`** | `Shipment` | $\text{shipment\_id} \to \text{batch\_id, origin, destination, vehicle, dates...}$| `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_Shipment` (`PRIMARY KEY (shipment_id)`). |
| **`FD-EQ-01`** | `Equipment` | $\text{device\_id} \to \text{device\_type, model\_name, serial, status}$ | `PROVISIONAL_CONCEPTUAL` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_Equipment` (`PRIMARY KEY (device_id)`). |
| **`FD-GW-01`** | `Telemetry_Gateway` | $\text{device\_id} \to \text{mac\_address, installed\_location, firmware...}$ | `PROVISIONAL_CONCEPTUAL` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_Telemetry_Gateway` (`PRIMARY KEY (device_id)`). |
| **`FD-GW-02`** | `Telemetry_Gateway` | $\text{mac\_address} \to \text{device\_id}$ | `DOMAIN_CONSTRAINT` | **Tier 1 (Pure Relational FD):** Enforced natively via `AK_Gateway_MAC` (`UNIQUE (mac_address)`). |
| **`FD-LOG-01`** | `Incident_Logger` | $\text{device\_id} \to \text{logger\_serial, assigned\_shipment, accuracy...}$ | `PROVISIONAL_CONCEPTUAL` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_Incident_Logger` (`PRIMARY KEY (device_id)`). |
| **`FD-LOG-02`** | `Incident_Logger` | $\text{logger\_serial} \to \text{device\_id}$ | `PROVISIONAL_CONCEPTUAL` | **Tier 1 (Pure Relational FD):** Enforced natively via `AK_Logger_Serial` (`UNIQUE (logger_serial)`). |
| **`FD-MTO-01`** | `Master_Telemetry_Obs` | $\text{observation\_id} \to \text{timestamp, batch\_id, readings, location...}$| `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_Observation` in normalized `Master_Telemetry_Observation`. |
| **`FD-MTO-02`** | `Master_Telemetry_Obs` | $\{\text{batch\_id}, \text{timestamp}\} \to \text{observation\_id}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `AK_Observation_Natural` (`UNIQUE (batch_id, timestamp)`). |
| **`FD-MTO-03`** | `Master_Telemetry_Obs` | $\text{batch\_id} \to \text{product\_id, product\_name, dates, status}$ | `EMPIRICALLY_OBSERVED` | **Tier 2 (Master Relation & Referential FK):** 2NF partial dependency decomposed out of telemetry stream (DEC-01); preserved natively in `Batch` (`FD-BAT-01`) and `Product` (`FD-PROD-01`), linked via `FOREIGN KEY (batch_id) REFERENCES Batch(batch_id)`. |
| **`FD-MTO-04`** | `Master_Telemetry_Obs` | $\text{location\_id} \to \text{location\_name, district, state, GPS}$ | `EMPIRICALLY_OBSERVED` | **Tier 2 (Master Relation & Referential FK):** 3NF transitive dependency decomposed out of telemetry stream (DEC-01); preserved natively in `Facility` (`FD-FAC-01`) and `Postal_Code_Directory` (`FD-FAC-04`), linked via `FOREIGN KEY (location_id) REFERENCES Facility(location_id)`. |
| **`FD-SBE-01`** | `Sensor_Breach_Event` | $\text{event\_id} \to \text{location, zone, device, severity, readings...}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_Breach_Event` (`PRIMARY KEY (event_id)`). |
| **`FD-SBE-02`** | `Sensor_Breach_Event` | $\{\text{device\_id}, \text{detected\_at}\} \to \text{event\_id}$ | `EMPIRICALLY_OBSERVED` | **Empirical Dataset Property:** Observed unique device/timestamp breach pair in 183-event snapshot (183/183); preserved as empirical dataset property, NOT enforced as a mandatory database UNIQUE constraint without business/legal justification. |
| **`FD-CPISW-01`** | `CPIS_Weight_Config` | $\text{weight\_config\_id} \to \text{product\_id, weights, formula, status}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_CPIS_Weight_Config`. (Note: $\sum w_i = 1.0$ is an intra-row `CHECK` constraint). |
| **`FD-CPISW-02`** | `CPIS_Weight_Config` | $\text{product\_id} \to \text{weight\_config\_id}$ | `PROVISIONAL_CONCEPTUAL` | **Conditional Key Dependency (Provisional 1:1 Assumption):** Rule BR-12 only enforces $\sum w_i = 1.0000$ (intra-row check); 1:1 uniqueness of product configurations is an empirical observation across the 16 products and a provisional conceptual modeling assumption. Enforced via `AK_CPIS_Weight_Product` (`UNIQUE (product_id)`), conditional on the one-config-per-product assumption. |
| **`FD-CPIS-01`** | `CPIS_Result` | $\text{cpis\_id} \to \text{batch\_id, weight\_config\_id, stress\_metrics...}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_CPIS_Result`. Preserves `REL-21` via direct FK `weight_config_id`. |
| **`FD-CPIS-02`** | `CPIS_Result` | $\text{batch\_id} \to \text{cpis\_id}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `AK_CPIS_Result_Batch` (`UNIQUE (batch_id)`). |
| **`FD-CPIS-03`** | `CPIS_Result` | $\text{cpis\_value} \to \{ \text{risk\_tier}, \text{recommendation} \}$ | `PROTOTYPE_SPEC` | **Tier 4 (Interval Business Rule / Lookup):** Deterministic interval dependency under V3 prototype specification; lookup table preserves definitions via PK `risk_tier`; score-range consistency requires operational `CHECK` constraint or trigger (Decision D-04). |
| **`FD-ERSL-01`** | `ERSL_Result` | $\text{batch\_id} \to \text{dates, original\_days, penalty, ersl\_days...}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_ERSL_Result` (`PRIMARY KEY (batch_id)`). |
| **`FD-MKT-01`** | `MKT_Result` | $\text{batch\_id} \to \text{mkt\_status, mkt\_celsius, readings, duration...}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_MKT_Result` (`PRIMARY KEY (batch_id)`). |
| **`FD-MKT-02`** | `MKT_Result` | $\text{mkt\_celsius} \to \text{mkt\_kelvin}$ | `DOMAIN_CONSTRAINT` | **Tier 3 (Generated Column Formula):** Mathematical conversion ($T_K = T_C + 273.15$) enforced via virtual generated column. |
| **`FD-BRPE-01`** | `BRPE_Result` | $\text{assessment\_id} \to \text{event, batches, rule, exposure, metrics...}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_BRPE_Result` (`PRIMARY KEY (assessment_id)`). |
| **`FD-BRPE-02`** | `BRPE_Result` | $\{\text{source\_event\_id}, \text{assessed\_batch\_id}\} \to \text{assessment\_id}$| `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `AK_BRPE_Result_Natural` (`UNIQUE (source_event_id, assessed_batch_id)`). |
| **`FD-BRPE-03`** | `BRPE_Result` | $\text{rule\_id} \to \{ \text{relationship\_type}, \text{rule\_version} \}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Extracted via DEC-03; enforced natively via `PK_Propagation_Rule` (`PRIMARY KEY (rule_id)`). |
| **`FD-BRPE-04`** | `BRPE_Result` | $\text{source\_event\_id} \to \text{origin\_incident\_id}$ | `EMPIRICALLY_OBSERVED` | **Identity Equivalence:** 100% duplicate clone column eliminated with zero information loss; identity preserved via `source_event_id`. |
| **`FD-SYNE-01`** | `BRPE_Synthetic_Evidence`| $\text{synthetic\_evidence\_id} \to \text{assessment, batch, role, dates...}$ | `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `PK_Synthetic_Evidence` (`PRIMARY KEY (synthetic_evidence_id)`). |
| **`FD-SYNE-02`** | `BRPE_Synthetic_Evidence`| $\{\text{assessment\_id}, \text{batch\_role}\} \to \text{synthetic\_evidence\_id}$| `BUSINESS_RULE` | **Tier 1 (Pure Relational FD):** Enforced natively via `AK_Synthetic_Evidence_Role` (`UNIQUE (assessment_id, batch_role)`). |

---

## 3. Detailed Taxonomy Summary of the 38 Original FDs

| Classification Tier | Operational Database Mechanism | Reconciled FD Count | Member Functional Dependencies |
| :--- | :--- | :---: | :--- |
| **Tier 1: Genuinely Guaranteed Key Projections** | Enforced natively via `PRIMARY KEY` or `UNIQUE` candidate keys within single normalized tables under established business rules (19 FDs) and domain standards (1 FD: `FD-GW-02` IEEE standard). Zero joins required on DML. | **20** | `FD-PROD-01`, `FD-ZONE-02`, `FD-VEH-01`, `FD-VEH-02`, `FD-BAT-01`, `FD-SHIP-01`, `FD-GW-02`, `FD-MTO-01`, `FD-MTO-02`, `FD-SBE-01`, `FD-CPISW-01`, `FD-CPIS-01`, `FD-CPIS-02`, `FD-ERSL-01`, `FD-MKT-01`, `FD-BRPE-01`, `FD-BRPE-02`, `FD-BRPE-03`, `FD-SYNE-01`, `FD-SYNE-02` |
| **Tier 2: Conditional Key & Domain Dependencies (Provisional Assumptions / External Domain)** | Dependencies conditional on documented provisional architectural decisions (pending formal approval), modeling assumptions, or external domain conventions: Decision D-01 (`FD-MFG-01`), Decision D-02 (`FD-EQ-01`, `FD-GW-01`, `FD-LOG-01`, `FD-LOG-02`), Decision D-03 (`FD-ZONE-01`), provisional 1:1 CPIS weight config assumption (`FD-CPISW-02`; Rule BR-12 only governs weight sum), and external postal domain directory assumption (`FD-FAC-04`; no approved project rule in TASK-004). | **8** | `FD-MFG-01`, `FD-ZONE-01`, `FD-EQ-01`, `FD-GW-01`, `FD-LOG-01`, `FD-LOG-02`, `FD-CPISW-02`, `FD-FAC-04` |
| **Empirical Dataset Properties (Observed Uniqueness in Sample)** | Documented empirical uniqueness in sample dataset; preserved as observed dataset properties, NOT enforced as mandatory SQL `UNIQUE` constraints without business/legal justification. Strictly excluded from BCNF proofs. | **4** | `FD-PROD-02` (Product name uniqueness), `FD-FAC-02` (Facility name uniqueness), `FD-FAC-03` (Facility GPS uniqueness), `FD-SBE-02` (Sensor event device/timestamp uniqueness) |
| **Tier 3: Master-Relation Projected Dependencies** | Decomposed out of child tables to eliminate anomalies; preserved as native candidate-key FDs in master relations (`Batch`, `Facility`) and linked via foreign keys. (Note: Lossless join ensures tuple reconstructibility, but local enforcement resides in master tables). | **3** | `FD-FAC-01` (enforced natively in `Facility`), `FD-MTO-03` (enforced natively in `Batch`), `FD-MTO-04` (enforced natively in `Facility`) |
| **Tier 4: Single-Table Generated Column Formula** | Dynamically computed via deterministic mathematical formula expression within the same table. | **1** | `FD-MKT-02` ($T_K = T_C + 273.15$ via virtual generated column `mkt_kelvin` in `MKT_Result`) |
| **Tier 5: Conditional Deterministic Interval Rule** | Deterministic interval binning under V3 prototype specification; lookup table preserves definitions via PK `risk_tier`; score-range consistency requires operational check/generated column (Unresolved Decision D-04 pending approval). | **1** | `FD-CPIS-03` ($\text{cpis\_value} \to \{ \text{risk\_tier}, \text{recommendation} \}$) |
| **Identity Equivalence** | Duplicate clone column eliminated; identity preserved via primary determinant. | **1** | `FD-BRPE-04` (`source_event_id` $\to$ `origin_incident_id`) |
| **Total Reconciled Original FDs** | — | **38** | **Exactly 38 original FDs from TASK-005 accounting for 100% of the baseline register (20 guaranteed + 8 conditional + 4 empirical + 3 master + 1 generated + 1 interval + 1 identity = 38).** |

> [!NOTE]
> **Separation of Non-FD Constraints:** The weight sum invariant ($\sum w_i = 1.0$ in `CPIS_Weight_Configuration`) is an **intra-row table CHECK constraint**, NOT a functional dependency. It is properly excluded from the 38-FD count, resolving the previous discrepancy of 39.

---

## 4. CPIS Score-to-Tier Treatment: Mathematical Dependency vs. Operational Enforcement

### 4.1 Mathematical Determinism under V3 Prototype Specification
Under the V3 prototype specification documented in the V3 Technical Summary (Section 6), the mapping from continuous composite risk score `cpis_value` to `risk_tier` and `recommendation` is **strictly deterministic**:
- For any given float value $v \in [0.0, 1.0]$, there is exactly one corresponding `risk_tier` and exactly one corresponding `recommendation` string.
- In the authoritative `CPIS_Results` worksheet (500 rows), empirical testing of all records confirms **zero collisions and zero contradictions**:
  - $v \in [0.75, 1.00] \implies \text{'intact'} \implies \text{'No action needed: batch integrity maintained within normal tolerance.'}$ (**472 batches**, observed range: $[0.7593, 0.9980]$)
  - $v \in [0.50, 0.75) \implies \text{'monitor'} \implies \text{'Document and observe: moderate stress accumulated; prioritize dispatch.'}$ (**17 batches**, observed range: $[0.5181, 0.7495]$)
  - $v \in [0.25, 0.50) \implies \text{'assess'} \implies \text{'Contact manufacturer / quality review: significant stress recorded; inspection required.'}$ (**9 batches**, observed range: $[0.2662, 0.4962]$)
  - $v \in [0.00, 0.25) \implies \text{'compromised'} \implies \text{'Quarantine: batch compromised under cold-chain multi-factor rules.'}$ (**2 batches**, observed range: $[0.0773, 0.1989]$)
- Therefore, mathematically and empirically across the 500 batches, $\text{cpis\_value} \to \{ \text{risk\_tier}, \text{recommendation} \}$ is a **sound, deterministic functional dependency**.

### 4.2 Governance Authority & Unresolved Decision D-04
- In TASK-004 `business_rules_register.csv`, Rule `BR-12` is titled `CPIS Weight Sum Normalization` and governs only $\sum w_i = 1.0000$. It does not define score intervals.
- The score-to-tier intervals originate in the V3 Technical Summary and the physical workbook `CPIS_Results` sheet.
- Because no formal conceptual rule was numbered in `business_rules_register.csv`, this governance gap is formally preserved as **Unresolved Decision D-04**. The dependency is classified as prototype-governed rather than an approved conceptual business rule.

### 4.3 Operational Enforcement in Normalized Relational Schema
In the normalized schema:
- `CPIS_Risk_Tier_Lookup(risk_tier, min_score, max_score, recommendation)` stores the 4 tiers, score interval bounds, and mandatory action texts.
- `CPIS_Result` stores `cpis_value`, direct foreign key `weight_config_id` (preserving REL-21), and foreign key `risk_tier` referencing `CPIS_Risk_Tier_Lookup(risk_tier)`.

**Critical Technical Distinction:**
- The foreign key constraint `FK_CPIS_Risk_Tier` enforces **referential validity** (it ensures that `risk_tier` in `CPIS_Result` exists in `CPIS_Risk_Tier_Lookup`).
- **A foreign key does NOT enforce score-range consistency.** It cannot verify that the numeric float `CPIS_Result.cpis_value` satisfies $\text{min\_score} \le \text{cpis\_value} \le \text{max\_score}$.
- To operationalize complete consistency between `cpis_value` and `risk_tier`, one of the following implementation mechanisms is required at physical DDL time (TASK-007):
  1. **Table CHECK Constraint:**
     ```sql
     CHECK (
       (risk_tier = 'intact' AND cpis_value >= 0.75 AND cpis_value <= 1.00) OR
       (risk_tier = 'monitor' AND cpis_value >= 0.50 AND cpis_value < 0.75) OR
       (risk_tier = 'assess' AND cpis_value >= 0.25 AND cpis_value < 0.50) OR
       (risk_tier = 'compromised' AND cpis_value >= 0.00 AND cpis_value < 0.25)
     )
     ```
  2. **Generated Column:**
     Defining `risk_tier` as a virtual or stored generated column directly derived from `cpis_value` via a `CASE` expression.
  3. **Application-Level Validation:**
     Enforcing the interval boundary logic within analytical calculation services.
