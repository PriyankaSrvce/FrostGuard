# FROSTGUARD — Master Relational Normalization Report
## Comprehensive Normal Form Assessment, Decomposition Analysis, and Normalized Schema Architecture for TASK-006 (Reconciled Baseline)

- **Task ID:** `TASK-006`
- **Task Name:** Formal Relational Normalization
- **Phase:** Phase 4 — Formal Normalization
- **Authoritative Dataset:** `data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx`
- **Workbook SHA-256:** `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d` (**100% Immutable**)
- **Baseline Models:** Approved TASK-004 Conceptual Model (18 Entities, 32 Relationships) & TASK-005 Candidate Key / FD Baseline (38 FDs, Minimal Cover)

---

## 1. Executive Summary

The primary objective of **TASK-006** is to execute the formal normalization phase of the FROSTGUARD DBMS PBL project. Grounded strictly in the approved TASK-004 conceptual data model, the empirical evidence from TASK-002/TASK-003, and the formal candidate key and minimal cover derivations from TASK-005, this task evaluates the starting relation schemas, identifies genuine relational anomalies, executes mathematically justified decompositions, and establishes a fully verified normalized schema in **Boyce-Codd Normal Form (BCNF)**.

### Targeted Reconciliation Highlights:
1. **Mandatory CPIS Configuration Traceability (REL-21):** Restored `weight_config_id` as an explicit, direct foreign key in `CPIS_Result` referencing `CPIS_Weight_Configuration(weight_config_id)` (Audit Check `FK-27`, 500/500 matches). Corrected earlier over-reduction to preserve historical configuration versioning and analytical traceability.
2. **Authoritative Candidate Key Tiers & 2NF Reassessment:** Strictly distinguished formally guaranteed candidate keys (`location_id`, `event_id`, `zone_id`, `{location_id, zone_label}`, `{source_event_id, assessed_batch_id}`, `{assessment_id, batch_role}`) from observed unique attributes and snapshot pairs (`Facility.name`, `Product.name`, `{gps_lat, gps_lng}`, `{device_id, detected_at}`). Proved that `Batch.parent_batch_id` is a recursive foreign key (Rule `BR-07`, `FK-13`), not an alternate key.
3. **Rigorous Dependency Preservation Taxonomy:** Explicitly differentiated pure relational functional dependency projections (32 FDs) from inter-relation dependencies preserved in master relations via foreign keys (3 FDs: `FD-FAC-01`, `FD-MTO-03`, `FD-MTO-04`), table `CHECK` constraints (weight sum invariant), virtual generated columns (`FD-MKT-02`), duplicate clone equivalences (`FD-BRPE-04`), and interval domain classification rules (`FD-CPIS-03`). Clarified that lossless joins ensure tuple reconstructibility, while local candidate key enforcement in master relations preserves dependencies.
4. **Preservation of All 32 Conceptual Relationships:** Verified that every relationship (REL-01 through REL-32) from TASK-004 is completely preserved in the normalized schema architecture.
5. **21 Final Normalized Relations (100% BCNF):** Formally established 21 normalized relation schemas (18 base relations + 3 decomposed lookup entities: `Postal_Code_Directory`, `CPIS_Risk_Tier_Lookup`, and `BRPE_Propagation_Rule`). Every normalized relation satisfies BCNF.

---

## 2. Starting Relational Schemas & Physical Provenance

The starting relations derive directly from the approved TASK-004 conceptual model and TASK-005 key/FD registers:

| # | Relation Name | Physical Worksheet Backing | Physical Row Count | Primary Key | Alternate Key(s) & Classification | Implementation Classification |
| :-: | :--- | :--- | :-: | :--- | :--- | :--- |
| **1** | **Product** | `Products` | 16 | `product_id` | `name` (*Observed Unique in Catalogue*) | Physically Backed Master |
| **2** | **Facility** | `Facilities` | 50 | `location_id` | `name` (*Observed*), `{gps_lat, gps_lng}` (*Observed Survey Pair*) | Physically Backed Master |
| **3** | **Manufacturer** | Referenced in `Products`, `Facilities` | 6 referenced | `mfg_id` / `loc_id` | `name` (*Provisional Natural Key under Option A*) | Provisional Conceptual (Decision D-01) |
| **4** | **Storage_Zone** | `Storage_Zones` | 102 | `zone_id` | `{location_id, zone_label}` (*Guaranteed Natural Composite*) | Physically Backed Dependent Entity (D-03) |
| **5** | **Vehicle** | `Vehicles` | 50 | `vehicle_id` | `registration` (*Observed Unique License Plate*) | Physically Backed Master |
| **6** | **Batch** | `Batches` | 500 | `batch_id` | None (`parent_batch_id` is a Recursive Lineage FK) | Physically Backed Transactional |
| **7** | **Shipment** | `Shipments` | 1,000 | `shipment_id` | None (*Composite batch/departed pair non-unique*) | Physically Backed Operational |
| **8** | **Equipment** | Supertype Root (Decision D-02) | 195 units | `device_id` | None (*Supertype Root Identifier*) | Provisional Conceptual Supertype |
| **9** | **Telemetry_Gateway**| `Master_Observations` (DEV-TEL-*) | 12 units | `device_id` | `mac_address` (*Provisional Hardware AK*) | Provisional Conceptual Subtype |
| **10**| **Incident_Logger** | `Sensor_Events` (DEV-LOGGER-*) | 183 units | `device_id` | `logger_serial` (*Provisional Hardware AK*) | Provisional Conceptual Subtype |
| **11**| **Master_Telemetry_Observation** | `Master_Observations` | 10,000 | `observation_id` | `{batch_id, timestamp}` (*Guaranteed Natural Composite*) | Physically Backed Time-Series Stream |
| **12**| **Sensor_Breach_Event** | `Sensor_Events` | 183 | `event_id` | `{device_id, detected_at}` (*Observed Unique Composite*) | Physically Backed Incident Log |
| **13**| **CPIS_Weight_Configuration** | `CPIS_Weight_Config` | 16 | `weight_config_id` | `product_id` (*Guaranteed 1:1 Profile*) | Physically Backed Reference |
| **14**| **CPIS_Result** | `CPIS_Results` | 500 | `cpis_id` | `batch_id` (*Guaranteed 1:1 Result*) | Physically Backed Analytical Result |
| **15**| **ERSL_Result** | `ERSL_Results` | 500 | `batch_id` | None (*1:1 Derived Extension referencing Batches*) | Physically Backed Analytical Result |
| **16**| **MKT_Result** | `MKT_Results` | 500 | `batch_id` | None (*1:1 Derived Extension referencing Batches*) | Physically Backed Analytical Result |
| **17**| **BRPE_Result** | `BRPE_Results` | 6,448 | `assessment_id` | `{source_event_id, assessed_batch_id}` (*Guaranteed Composite*) | Physically Backed Risk Assessment |
| **18**| **BRPE_Synthetic_Evidence** | `BRPE_Synthetic_Evidence` | 1,638 | `synthetic_evidence_id` | `{assessment_id, batch_role}` (*Guaranteed Composite, Rule BR-15*) | Physically Backed Provenance Evidence |

---

## 3. Formal Normal-Form Assessment Sequence

Each of the 18 starting relations was evaluated systematically through 1NF, 2NF, 3NF, and BCNF:

### 3.1 First Normal Form (1NF) Evaluation
- **Atomicity Requirement:** Every attribute contains only atomic scalar values.
- **Repeating Groups / Multivalued Attributes:** None present in the raw sheets.
- **Unique Row Identification:** Each tuple is uniquely identifiable via designated primary keys.
- **Audit Findings:** All 18 starting relations satisfy 1NF. `parent_batch_id` in `Batch` is a single nullable integer foreign key (450 nulls, 50 populated values), not a multivalued collection.

### 3.2 Second Normal Form (2NF) Evaluation & Candidate Key Rigor
- **Definition:** A relation is in 2NF if and only if it is in 1NF and no non-prime attribute depends on a proper subset of any candidate key.
- **Audit Findings:**
  - **Single-Attribute PK Relations:** Relations with only single-attribute candidate keys (`Product`, `Vehicle`, `Batch`, `Shipment`, `Equipment`, `Telemetry_Gateway`, `Incident_Logger`, `CPIS_Weight_Configuration`, `CPIS_Result`, `ERSL_Result`, `MKT_Result`) trivially satisfy 2NF.
  - **Relations with Guaranteed or Observed Composite Keys:**
    - `Facility`: Primary key is `location_id`. Observed survey pair `{gps_lat, gps_lng}` has no proper subset determining non-prime attributes. 2NF holds.
    - `Sensor_Breach_Event`: Primary key is `event_id`. Observed pair `{device_id, detected_at}` has no proper subset determining severity or readings. 2NF holds.
    - `Storage_Zone`: Primary key is `zone_id`. Guaranteed composite key `{location_id, zone_label}` has no partial dependencies (neither location nor label determines insulation/capacity). 2NF holds.
    - `BRPE_Synthetic_Evidence`: `{assessment_id, batch_role}` has no partial dependencies. 2NF holds.
    - `BRPE_Result`: Primary key is `assessment_id`. Under composite key `{source_event_id, assessed_batch_id}`, exposure calculations require both the catalyst incident and the target batch. Duplicate clone column `origin_incident_id` was identical to `source_event_id` (removed). 2NF holds.
    - **`Master_Telemetry_Observation` FAILED 2NF:** Under guaranteed natural composite key $\{ \text{batch\_id}, \text{timestamp} \}$, proper subset $\text{batch\_id}$ determines non-prime batch master attributes:
      $$\text{batch\_id} \to \{ \text{parent\_batch\_id}, \text{product\_id}, \text{product\_name}, \text{product\_type}, \text{manufactured\_date}, \text{expiry\_date}, \text{age\_days}, \text{batch\_status}, \text{cpis\_current}, \text{ersl\_days}, \text{batch\_status\_reference\_date} \}$$
      This represents a massive, textbook 2NF partial dependency violation.

### 3.3 Third Normal Form (3NF) Evaluation
- **Definition:** A relation is in 3NF if and only if it is in 2NF and whenever a non-trivial functional dependency $X \to A$ holds, either $X$ is a superkey or $A$ is a prime attribute.
- **Audit Findings (3NF Violations Identified):**
  1. **`Facilities`:** $\text{location\_id} \to \text{pincode} \to \{ \text{district}, \text{state} \}$ (`FD-FAC-04`). `pincode` is a non-prime determinant of non-prime attributes.
  2. **`BRPE_Results`:** $\text{assessment\_id} \to \text{rule\_id} \to \{ \text{relationship\_type}, \text{rule\_version} \}$ (`FD-BRPE-03`). `rule_id` is a non-prime determinant of `relationship_type`.
  3. **`CPIS_Results`:** $\text{cpis\_id} \to \text{cpis\_value} \to \{ \text{cpis\_tier}, \text{recommendation} \}$ (`FD-CPIS-03`). `cpis_value` is non-prime, determining `cpis_tier` and `recommendation`.
  4. **`Master_Telemetry_Observation`:** Transitive dependencies $\text{location\_id} \to \text{location details}$ and $\text{product\_id} \to \text{product details}$.

### 3.4 Boyce-Codd Normal Form (BCNF) Evaluation
- **Definition:** A relation schema $R$ is in BCNF with respect to functional dependency set $F$ if and only if for every non-trivial functional dependency $X \to Y \in F^+$, $X$ is a superkey of $R$.
- **Automated Verification Coverage:** Formally evaluated across all 21 normalized relations and 30 guaranteed projected functional dependencies in [bcnf_verification_report.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_006_formal_normalization/reports/bcnf_verification_report.csv).
- **Audit Findings & Rigorous Evidence Classification:**
  - Every non-trivial projected functional dependency in each normalized relation has a determinant whose attribute closure $X^+$ covers the entire relation schema ($X^+ = R$), establishing that $X$ is a superkey.
  - Strict separation of evidence classifications is maintained across all 30 projected dependencies:
    - **Rigorous BCNF Dependency Breakdown (30 Projected FDs across 21 Relations):**
      - **Genuinely Established Dependencies (21 FDs):** Composed of 20 formal business rules (`BUSINESS_RULE`) and 1 hardware domain standard (`DOMAIN_CONSTRAINT`: `FD-GW-02` IEEE MAC address).
      - **Conditional Dependencies (9 FDs):** Composed of 7 provisional conceptual modeling assumptions (`PROVISIONAL_CONCEPTUAL`: `FD-MFG-01` [D-01], `FD-ZONE-01` [D-03], `FD-EQ-01` [D-02], `FD-GW-01` [D-02], `FD-LOG-01` [D-02], `FD-LOG-02` [D-02], and `FD-CPISW-02` [provisional 1:1 assumption; Rule BR-12 only governs weight sum]), 1 prototype interval specification (`PROTOTYPE_SPEC`: `FD-CPIS-03'` on `CPIS_Risk_Tier_Lookup` [D-04]), and 1 external postal domain directory assumption (`CONDITIONAL_DOMAIN_ASSUMPTION`: `FD-FAC-04` on `Postal_Code_Directory` [pincode -> district, state; no approved business rule in TASK-004]).
      - **Important Governance Note:** Architectural design decisions D-01 through D-04 are documented provisional conceptual decisions pending formal stakeholder approval, NOT approved decisions.
    - **Empirical Dataset Properties (Excluded from BCNF Set $F$):** Documented snapshot uniqueness in the current sample (`EMPIRICALLY_OBSERVED`), specifically `Product.name`, `Facility.name`, `Facility(gps_lat, gps_lng)`, and `Sensor_Breach_Event(device_id, detected_at)`, are catalogued in [empirical_dataset_properties.csv](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_006_formal_normalization/reports/empirical_dataset_properties.csv). These are **strictly excluded from the governing functional dependency set $F$ used to prove BCNF**, ensuring no empirical observation is used to establish normal forms.
    - For `Product`, `Facility`, and `Sensor_Breach_Event`, formal BCNF compliance is guaranteed by their designated surrogate primary keys (`product_id`, `location_id`, `event_id`), which are guaranteed superkeys.
  - **Categorization of BCNF Compliance Across All 21 Relations:**
    1. **BCNF Proven Under Established Dependencies (13 relations):**
       - Relations whose BCNF compliance is guaranteed solely by established business rules or domain standards:
         `Product`, `Facility`, `Vehicle`, `Batch`, `Shipment`, `Master_Telemetry_Observation`, `Sensor_Breach_Event`, `CPIS_Result`, `ERSL_Result`, `MKT_Result`, `BRPE_Propagation_Rule`, `BRPE_Result`, `BRPE_Synthetic_Evidence`.
    2. **BCNF Conditional on Provisional Assumptions & External Domain Dependencies (8 relations):**
       - Relations whose normal form evaluation depends on documented provisional architectural decisions (pending formal approval), modeling assumptions, or external domain dependencies:
         - `Manufacturer` (Conditional on Decision D-01: dedicated manufacturer entity vs facility subtype, pending approval).
         - `Equipment` (Conditional on Decision D-02: abstract supertype root, pending approval).
         - `Telemetry_Gateway` (Conditional on Decision D-02: subtype specialization table, pending approval).
         - `Incident_Logger` (Conditional on Decision D-02: subtype specialization table, pending approval).
         - `Storage_Zone` (Conditional on Decision D-03: Option B surrogate primary key `zone_id` vs composite natural key, pending approval).
         - `CPIS_Weight_Configuration` (Conditional on the provisional 1:1 one-config-per-product assumption; Rule BR-12 only enforces $\sum w_i = 1.0000$ and does not guarantee uniqueness of product across configurations; surrogate PK `weight_config_id` is the primary superkey).
         - `CPIS_Risk_Tier_Lookup` (Conditional on Decision D-04: prototype tier intervals and recommendation lookup, pending approval).
         - `Postal_Code_Directory` (Conditional on external postal domain dependency `FD-FAC-04`: `pincode -> district, state`; no approved project rule in TASK-004; holds empirically across 50/50 rows in synthetic Facilities worksheet).
    3. **BCNF Not Proven (0 relations):**
       - Zero relations in the schema fail BCNF or remain unproven.
  - **Conclusion:** Rigorous BCNF evaluation establishes that **13 relations are proven in BCNF under established dependencies**, while **8 relations are conditional on documented provisional design assumptions (D-01 through D-04) and external postal domain dependency FD-FAC-04**. We do not claim unconditional 21/21 certification while provisional design decisions remain pending approval.

---

## 4. Detailed Decomposition Register (DEC-01 through DEC-07)

### DEC-01: Pure Telemetry Stream Normalization (`Master_Observations` $\to$ `Master_Telemetry_Observation`)
- **Original Sheet:** `Master_Observations` (36 columns, 10,000 rows).
- **Violations Resolved:** `V-2NF-01` (batch partial dependency), `V-3NF-01` (facility transitive dependency), `V-3NF-02` (product transitive dependency), `V-TRANS-01` (excursion flag transitive dependency).
- **Exact Attribute Reconciliation & Provenance:**
  - Full 36-attribute mapping established in [lossless_join_verification.md](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_006_formal_normalization/reports/lossless_join_verification.md):
    - 13 attributes retained in `Master_Telemetry_Observation` ($R_{\text{MTO}}$: `observation_id, timestamp, batch_id, device_id, location_id, zone_id, temperature_c, humidity_pct, light_lux, shock_g, in_excursion, mkt_celsius, provenance`).
    - 8 batch attributes moved to `Batch` (`parent_batch_id, product_id, manufactured_date, expiry_date, batch_status, cpis_current, ersl_days, batch_status_reference_date`). *(Note: `batch_id` is retained in $R_{\text{MTO}}$ as an explicit foreign key joining $R_{\text{MTO}} \cap \text{Batch} = \{ \text{batch\_id} \}$; together with the 8 moved attributes, it forms the 9-attribute batch projection).*
    - 4 product attributes moved to `Product` (`product_name, product_type, temp_min_limit, temp_max_limit` mapped to `name, product_type, temp_min_celsius, temp_max_celsius`).
    - 4 facility attributes moved to `Facility` (`location_name, location_type, gps_lat, gps_lng`).
    - 2 geographic attributes moved to `Postal_Code_Directory` via `Facility` (`district, state`).
    - 4 boolean excursion flags eliminated via dynamic derivations / SQL views (`temp_excursion, humidity_excursion, light_excursion, mechanical_excursion`, Rules `BR-01`..`BR-04`).
    - 1 batch observation age field eliminated via dynamic derivation / SQL view (`age_days` = $\text{DATE}(\text{timestamp}) - \text{DATE}(\text{manufactured\_date})$, verified across 10,000/10,000 rows in `Master_Observations`; varies with observation timestamp, so $\text{batch\_id} \to \text{age\_days}$ does NOT hold in the observation stream).
  - Exact Mutually Exclusive Set Accounting Equation:
    $$\mathbf{13 + 8 + 4 + 4 + 2 + 4 + 1 = 36 \quad (\text{Exact Set Accounting Balance})}$$
- **Clarification of Facility vs. Postal Code Directory Distinction in DEC-01 vs DEC-02:**
  - In `Master_Observations` ($R_0$, 36 columns), the location attributes are strictly $\{ \text{location\_id}, \text{location\_name}, \text{location\_type}, \text{district}, \text{state}, \text{gps\_lat}, \text{gps\_lng} \}$ (7 columns). `pincode` and `address` were **never** present in the observation stream $R_0$.
  - Their presence in $R_0$ was an enrichment / pre-joined cache from the independent master `Facilities` worksheet.
  - DEC-01 decomposes $R_0$ on common attribute $\{ \text{location\_id} \}$ via `FD-FAC-01` into $R_{\text{MTO}}$ (13 base columns) and $S_{\text{Facility}}$ (7 columns). Intersection is $\{ \text{location\_id} \}$, which is a superkey of $S_{\text{Facility}}$ in $F^+$. **PROVEN LOSSLESS**.
  - DEC-02 is a separate, classical binary decomposition of the **independent master `Facilities` worksheet** (9 columns: `location_id, name, location_type, address, district, state, pincode, gps_lat, gps_lng`) on common attribute $\{ \text{pincode} \}$ via `FD-FAC-04` into `Facility` (7 columns) and `Postal_Code_Directory` (3 columns). **PROVEN LOSSLESS**.
  - To reconstruct complete location information (including postal codes) for telemetry observations, SQL queries execute the multi-relation join path:
    $$\text{Master\_Telemetry\_Observation} \bowtie_{\text{location\_id}} \text{Facility} \bowtie_{\text{pincode}} \text{Postal\_Code\_Directory}$$
- **Rigorous Implementation Architecture for Virtualized Attributes:**
  - Standard SQL and RDBMS engines strictly prohibit ordinary SQL generated columns (`GENERATED ALWAYS AS`) from referencing columns in other tables.
  - **SQL Views / Query Expressions (Cross-Table Derivations):**
    - `age_days` requires `Master_Telemetry_Observation.timestamp` and `Batch.manufactured_date` (cross-table join).
    - Excursion flags (`temp_excursion`, `humidity_excursion`, `light_excursion`, `mechanical_excursion`) require telemetry readings in `Master_Telemetry_Observation` and formulation limits in `Product` (joined via `Batch`).
    - These are modeled and implemented as dynamic **SQL Views** (e.g., `v_master_telemetry_enriched`) or query expressions. Redundant stored attributes are strictly NOT reintroduced merely to make generated columns possible!
  - **Single-Table SQL Generated Columns (Same-Table Formulas):**
    - `mkt_kelvin = mkt_celsius + 273.15` in `MKT_Result` is an intra-row mathematical formula whose inputs all reside within `MKT_Result`. It is implemented as an ordinary SQL virtual generated column.
  - **Ingestion Pipeline Analytics:** The summary flag `in_excursion` is evaluated by real-time streaming ingestion logic.
- **Mathematically Complete Binary Decomposition Sequence:**
  1. *Binary Step 1 ($R_{\text{Base}} \to R_1 \cup S_{\text{Batch\_Base}}$):*
     - Schemas: $R_{\text{Base}}$ (31 attrs), $R_1$ (19 attrs), $S_{\text{Batch\_Base}}$ (13 attrs).
     - Intersection: $R_1 \cap S_{\text{Batch\_Base}} = \{ \text{batch\_id} \}$.
     - Guaranteed FDs: `FD-BAT-01` and `FD-PROD-01`.
     - Superkey Condition: $\{ \text{batch\_id} \}^+ \supseteq S_{\text{Batch\_Base}}$, so $(R_1 \cap S_{\text{Batch\_Base}})$ is a superkey of $S_{\text{Batch\_Base}}$ in $F^+$.
     - Lossless Condition: $(R_1 \cap S_{\text{Batch\_Base}}) \to (S_{\text{Batch\_Base}} - R_1) \in F^+$. **PROVEN LOSSLESS**.
  2. *Binary Sub-decomposition of $S_{\text{Batch\_Base}}$ ($S_{\text{Batch\_Base}} \to S_{\text{Batch\_Proj}} \cup S_{\text{Product\_Proj}}$):*
     - Schemas: $S_{\text{Batch\_Proj}}$ (9 attrs), $S_{\text{Product\_Proj}}$ (5 attrs).
     - Intersection: $\{ \text{product\_id} \}$, which is a superkey of $S_{\text{Product\_Proj}}$ via `FD-PROD-01`. **PROVEN LOSSLESS**.
  3. *Binary Step 2 ($R_1 \to R_2 \cup S_{\text{Facility}}$, where $R_2 = R_{\text{MTO}}$):*
     - Schemas: $R_1$ (19 attrs), $R_2 = R_{\text{MTO}}$ (13 attrs), $S_{\text{Facility}}$ (7 attrs).
     - Intersection: $R_2 \cap S_{\text{Facility}} = \{ \text{location\_id} \}$.
     - Guaranteed FD: `FD-FAC-01`.
     - Superkey Condition: $\{ \text{location\_id} \}^+ \supseteq S_{\text{Facility}}$, so $(R_2 \cap S_{\text{Facility}})$ is a superkey of $S_{\text{Facility}}$ in $F^+$.
     - Lossless Condition: $(R_2 \cap S_{\text{Facility}}) \to (S_{\text{Facility}} - R_2) \in F^+$. **PROVEN LOSSLESS**.
- **Normal Form:** **BCNF** (proven via PK $\text{observation\_id}$ and alternate key $\{ \text{batch\_id}, \text{timestamp} \}$).

### DEC-02: Postal Code Directory Extraction (`Master Facilities Worksheet`)
- **Original Sheet:** `Facilities` master worksheet (9 columns, 50 rows).
- **Violations Resolved:** `V-3NF-03` ($\text{pincode} \to \{ \text{district}, \text{state} \}$).
- **Decomposition Context:** Decomposes the independent master `Facilities` relation (which contains `pincode` and `address`), NOT the raw telemetry stream $R_0$ (which never contained `pincode`).
- **Normalized Schemas:**
  - `Facility` (7 columns): $\{ \text{location\_id (PK)}, \text{name (Observed Unique)}, \text{location\_type}, \text{address}, \text{pincode (FK)}, \text{gps\_lat}, \text{gps\_lng} \}$
  - `Postal_Code_Directory` (3 columns): $\{ \text{pincode (PK)}, \text{district}, \text{state} \}$
- **Lossless Proof:** Intersection is $\{ \text{pincode} \}$, which is the primary key and superkey of `Postal_Code_Directory` conditional on postal domain dependency `FD-FAC-04`. **CONDITIONAL LOSSLESS**. Because no approved business rule exists in TASK-004 and the dependency merely holds empirically in the 50-row synthetic `Facilities` worksheet, DEC-02 is conditionally lossless based on the external postal domain directory assumption.
- **Normal Form:** **BCNF**.

### DEC-03: Propagation Rule Extraction & Duplicate Elimination (`BRPE_Result`)
- **Original Sheet:** `BRPE_Results` (26 columns, 6,448 rows).
- **Violations Resolved:** `V-3NF-04` ($\text{rule\_id} \to \text{relationship\_type}$), `V-DUP-01` (`origin_incident_id` == `source_event_id` clone).
- **Normalized Schemas:**
  - `BRPE_Propagation_Rule` (4 columns): $\{ \text{rule\_id (PK)}, \text{relationship\_type}, \text{rule\_version}, \text{rule\_description} \}$
  - `BRPE_Result` (23 columns): $\{ \text{assessment\_id (PK)}, \text{source\_event\_id (FK)}, \text{origin\_batch\_id (FK)}, \text{assessed\_batch\_id (FK)}, \text{propagation\_status}, \text{rule\_id (FK)}, \text{parent\_batch\_id (FK)}, \text{shipment\_id (FK)}, \text{source\_facility\_id}, \text{dest\_facility\_id}, \text{storage\_zone\_id}, \text{exposure\_start}, \text{exposure\_end}, \text{exposure\_overlap\_min}, \text{propagation\_path}, \text{path\_length}, \text{propagation\_depth}, \text{cpis\_at\_assessment}, \text{risk\_tier}, \text{recommended_action}, \text{explanation}, \text{evidence\_status}, \text{assessed\_at} \}$
- **Normal Form:** **BCNF**.

### DEC-04: Risk Tier Extraction & Configuration Traceability Preservation (`CPIS_Result`)
- **Original Sheet:** `CPIS_Results` (14 columns, 500 rows).
- **Violations Resolved:** `V-3NF-05` ($\text{cpis\_value} \to \{ \text{risk\_tier}, \text{recommendation} \}$ interval binning), `V-RED-01` (cached `product_id`).
- **Normalized Schemas:**
  - `CPIS_Risk_Tier_Lookup` (4 columns): $\{ \text{risk\_tier (PK)}, \text{min\_score}, \text{max\_score}, \text{recommendation} \}$
  - `CPIS_Result` (12 columns): $\{ \text{cpis\_id (PK)}, \text{batch\_id (AK, FK)}, \mathbf{weight\_config\_id (FK [REL-21])}, \text{thermal\_stress}, \text{humidity\_stress}, \text{light\_stress}, \text{mechanical\_stress}, \text{age\_stress}, \text{cpis\_value}, \text{risk\_tier (FK)}, \text{triggered\_by\_event (FK)}, \text{computed\_at} \}$
- **Complete Attribute-by-Attribute Reconciliation (14 vs. 15 Attributes):**
  - *Original Schema $R$ (14 columns in `CPIS_Results`):* `cpis_id, batch_id, thermal_stress, humidity_stress, light_stress, mechanical_stress, age_stress, cpis_value, cpis_tier, recommendation, triggered_by_event, computed_at, product_id, weight_config_id`.
  - *Decomposed Schema $R_1$ (12 columns in `CPIS_Result`):* `cpis_id, batch_id, weight_config_id, thermal_stress, humidity_stress, light_stress, mechanical_stress, age_stress, cpis_value, risk_tier, triggered_by_event, computed_at`.
  - *Decomposed Schema $R_2$ (4 columns in `CPIS_Risk_Tier_Lookup`):* `risk_tier, min_score, max_score, recommendation`.
  - *Mathematical Reconciliation:* 13 original attributes preserved + 2 newly introduced domain boundary attributes (`min_score`, `max_score`) - 1 removed redundant attribute (`product_id`) = 14 - 1 + 2 = **15 distinct attributes**. Zero substantive data is lost.
- **Lossless-Join Common Attribute:** The sole common attribute of decomposition DEC-04 is $\{ \text{risk\_tier} \}$. Because $\text{risk\_tier} \to \{ \text{min\_score}, \text{max\_score}, \text{recommendation} \}$ holds under the V3 prototype specification (`FD-CPIS-03`), $\text{risk\_tier}$ is a superkey of `CPIS_Risk_Tier_Lookup`, formally satisfying the binary lossless join theorem.
- **Traceability Rationale (REL-21):** `weight_config_id` is **NOT** a decomposition common attribute; it is an existing referential foreign key linking `CPIS_Result` to `CPIS_Weight_Configuration(weight_config_id)`. Retaining it preserves approved relationship **REL-21** and satisfies referential audit check `FK-27` (500/500 matches), maintaining historical configuration traceability.
- **CPIS Score-to-Tier Determinism vs. Operational Enforcement:**
  - *Mathematical & Empirical Determinism:* Under the V3 prototype specification (Section 6 of V3 Technical Summary), the continuous composite stress score `cpis_value` determines `risk_tier` and `recommendation` via non-overlapping intervals:
    - $[0.75, 1.00] \to \text{intact}$ (**472 batches**, observed range: 0.7593 - 0.9980)
    - $[0.50, 0.75) \to \text{monitor}$ (**17 batches**, observed range: 0.5181 - 0.7495)
    - $[0.25, 0.50) \to \text{assess}$ (**9 batches**, observed range: 0.2662 - 0.4962)
    - $[0.00, 0.25) \to \text{compromised}$ (**2 batches**, observed range: 0.0773 - 0.1989)
    Across all 500 batches in `CPIS_Results`, zero score-interval collisions or tier discrepancies exist (100% empirical consistency).
  - *Governance Authority & Decision D-04:* In TASK-004 `business_rules_register.csv`, Rule `BR-12` is titled `CPIS Weight Sum Normalization` ($\sum w_i = 1.0000$) and contains no score interval definitions. The score-to-tier intervals originate in the V3 Technical Summary and workbook `CPIS_Results`. Because no formal conceptual rule was numbered in `business_rules_register.csv`, this gap is preserved as **Unresolved Decision D-04**.
  - *Operational Relational Enforcement:* In relational algebra, a foreign key `FK_CPIS_Risk_Tier` only validates that `risk_tier` references a valid tuple in `CPIS_Risk_Tier_Lookup` (referential validity). It does **NOT** mechanically enforce that `cpis_value` falls between `CPIS_Risk_Tier_Lookup.min_score` and `CPIS_Risk_Tier_Lookup.max_score`.
  - *Required Integrity Constraints:* In a production DBMS implementation, score-tier synchronization requires explicit intra-table `CHECK` constraints (e.g., verifying `risk_tier` matches the interval boundaries of `cpis_value`), a generated column formula, or database trigger / application-layer transactional logic.
- **Normal Form:** **BCNF**.

### DEC-05: Product Weighting Profile Normalization (`CPIS_Weight_Configuration`)
- **Original Sheet:** `CPIS_Weight_Config` (12 columns, 16 rows).
- **Violations Resolved:** `V-RED-02` (cached `product_name`).
- **Normalized Schema (10 columns):** $\{ \text{weight\_config\_id (PK)}, \text{product\_id (AK, FK)}, \text{thermal\_weight}, \text{humidity\_weight}, \text{light\_weight}, \text{mechanical\_weight}, \text{age\_weight}, \text{formula\_version}, \text{config\_source}, \text{config\_status} \}$.
- **Constraint Enforcement:** $\sum w_i = 1.0$ enforced via table check constraint: `CHECK (ROUND(thermal_weight + humidity_weight + light_weight + mechanical_weight + age_weight, 4) = 1.0000)`.
- **Normal Form:** **BCNF**.

### DEC-06: Kinetic Temperature Virtualization (`MKT_Result`)
- **Original Sheet:** `MKT_Results` (10 columns, 500 rows).
- **Violations Resolved:** `V-FORM-01` ($\text{mkt\_celsius} \to \text{mkt\_kelvin}$), `V-RED-03` (cached `product_id, product_name`).
- **Normalized Schema (8 columns):** $\{ \text{batch\_id (PK, FK)}, \text{mkt\_status}, \text{mkt\_celsius}, \text{mkt\_kelvin [VIRTUAL]}, \text{reading\_count}, \text{duration\_hours}, \text{arithmetic\_mean\_c}, \text{activation\_energy\_dh} \}$.
- **Formula Virtualization:** `mkt_kelvin` generated always as `(mkt_celsius + 273.15)`.
- **Normal Form:** **BCNF**.

### DEC-07: Remaining Shelf Life Normalization (`ERSL_Result`)
- **Original Sheet:** `ERSL_Results` (9 columns, 500 rows).
- **Violations Resolved:** `V-RED-04` (cached `expiry_date`).
- **Normalized Schema (8 columns):** $\{ \text{batch\_id (PK, FK)}, \text{assessment\_date}, \text{original\_remaining\_days}, \text{penalty\_days}, \text{ersl\_days}, \text{incident\_count}, \text{is\_expired\_by\_calendar}, \text{is\_compromised\_to\_zero} \}$.
- **Normal Form:** **BCNF**.

---

## 5. Computed, Duplicated, and Provisional Attribute Governance

1. **`MKT_Results.mkt_kelvin` (Formula-Derived Attribute):**
   - Exact mathematical conversion: $T_K = T_C + 273.15$.
   - Modeled as a **virtual generated column** (`mkt_kelvin GENERATED ALWAYS AS (mkt_celsius + 273.15)`), eliminating storage redundancy and update anomalies.
2. **`ERSL_Results.ersl_days` (Formula-Derived Analytical Result):**
   - Bounded difference: $\max(0, \text{original\_remaining\_days} - \text{penalty\_days})$.
   - Preserved as a stored certified analytical calculation timestamped at `assessment_date`.
3. **`CPIS_Weight_Config.weight_sum` (Invariant Constraint):**
   - Sum of 5 weighting factors which must equal exactly 1.0.
   - Converted into a **table check constraint** (`CHECK (ROUND(thermal_weight + humidity_weight + light_weight + mechanical_weight + age_weight, 4) = 1.0000)`).
4. **`BRPE_Results.origin_incident_id` (Redundant Duplicate Clone):**
   - 100% identical duplicate clone of `source_event_id` (6,448/6,448 rows match, FIND-08).
   - Eliminated from the normalized schema; identity preserved via `source_event_id`.
5. **`CPIS_Result.weight_config_id` (Preserved Configuration Traceability):**
   - Retained as a physical foreign key in `CPIS_Result` referencing `CPIS_Weight_Configuration(weight_config_id)` to preserve historical configuration auditability (**REL-21**).

---

## 6. Complete Normalized Relational Schema Catalogue (21 Relations)

The final normalized schema comprises **21 relations** (13 proven in BCNF under established dependencies; 8 conditional on documented provisional design assumptions and external postal domain dependency FD-FAC-04):

```
Product (11 attrs)                    [BCNF] - Master drug formulations
Facility (7 attrs)                    [BCNF] - Cold-chain site locations
Postal_Code_Directory (3 attrs)       [BCNF] - Geographic postal lookup (from DEC-02)
Manufacturer (5 attrs)                [BCNF] - Provisional manufacturer entity (D-01)
Storage_Zone (7 attrs)                [BCNF] - Conditioned storage rooms (D-03)
Vehicle (9 attrs)                     [BCNF] - Refrigerated fleet assets
Batch (14 attrs)                      [BCNF] - Core batch lots & recursive lineage
Shipment (11 attrs)                   [BCNF] - Inter-facility batch dispatches
Equipment (7 attrs)                   [BCNF] - Abstract hardware supertype root (D-02)
Telemetry_Gateway (8 attrs)           [BCNF] - Stationary facility IoT gateways
Incident_Logger (7 attrs)             [BCNF] - Portable breach incident loggers
Master_Telemetry_Observation (13)     [BCNF] - Pure time-series telemetry (from DEC-01)
Sensor_Breach_Event (12 attrs)        [BCNF] - Cold-chain breach incident logs
CPIS_Weight_Configuration (10 attrs)  [BCNF] - 5-factor product profiles (from DEC-05)
CPIS_Result (12 attrs)                [BCNF] - Batch composite integrity scores (DEC-04)
CPIS_Risk_Tier_Lookup (4 attrs)       [BCNF] - Domain CAPA action lookup (from DEC-04)
ERSL_Result (8 attrs)                 [BCNF] - Shelf-life analytical extension (DEC-07)
MKT_Result (8 attrs)                  [BCNF] - Arrhenius MKT extension (from DEC-06)
BRPE_Propagation_Rule (4 attrs)       [BCNF] - Risk propagation rules (from DEC-03)
BRPE_Result (23 attrs)                [BCNF] - Multi-factor exposure records (DEC-03)
BRPE_Synthetic_Evidence (11 attrs)    [BCNF] - Presence interval audit provenance
```

---

## 7. Mathematical Verification Summary

1. **Lossless Join Guarantee:**
   - Evaluated across all 7 decompositions in [lossless_join_verification.md](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_006_formal_normalization/reports/lossless_join_verification.md).
   - Proven using the binary common-attribute superkey theorem ($(R_1 \cap R_2) \to (R_2 - R_1)$).
   - **Verification Result:** **6 DECOMPOSITIONS UNCONDITIONALLY PROVEN LOSSLESS; 1 DECOMPOSITION (DEC-02) PROVEN LOSSLESS CONDITIONAL ON POSTAL DOMAIN DEPENDENCY FD-FAC-04**.
2. **Dependency Preservation Guarantee (Rigorous Taxonomy):**
   - Evaluated across all 38 original functional dependencies from TASK-005 in [dependency_preservation_verification.md](file:///C:/Users/Priyanka%20S/desktop/DBMS_EL/DBMS_EL/tasks/task_006_formal_normalization/reports/dependency_preservation_verification.md).
   - **Tier 1 (20 FDs):** Genuinely guaranteed key projections preserved strictly relationally within single tables via `PRIMARY KEY` or `UNIQUE` candidate keys under established business rules (19 FDs) and domain standards (1 FD: `FD-GW-02` IEEE standard).
   - **Tier 2 (8 FDs):** Conditional key and domain dependencies conditional on documented provisional architectural decisions (pending formal approval), modeling assumptions, or external domain conventions: Decision D-01 (`FD-MFG-01`), Decision D-02 (`FD-EQ-01`, `FD-GW-01`, `FD-LOG-01`, `FD-LOG-02`), Decision D-03 (`FD-ZONE-01`), provisional 1:1 CPIS weight config assumption (`FD-CPISW-02`; Rule BR-12 only governs weight sum), and external postal domain directory assumption (`FD-FAC-04`; no approved project rule in TASK-004).
   - **Empirical Dataset Properties (4 FDs):** Reflect observed uniqueness in the current sample (`EMPIRICALLY_OBSERVED`: `FD-PROD-02`, `FD-FAC-02`, `FD-FAC-03`, `FD-SBE-02`); preserved as documented dataset properties, strictly excluded from BCNF proofs and NOT enforced as mandatory database `UNIQUE` constraints without business justification.
   - **Tier 3 (3 FDs):** Master-relation projected dependencies (`FD-FAC-01`, `FD-MTO-03`, `FD-MTO-04`), where lossless joins ensure tuple reconstructibility and master primary key constraints preserve dependencies.
   - **Tier 4 (1 FD):** Single-table generated column formula (`FD-MKT-02`: $T_K = T_C + 273.15$ in `MKT_Result`).
   - **Tier 5 (1 FD):** Conditional deterministic interval rule under V3 prototype specification (`FD-CPIS-03`: `cpis_value -> {risk_tier, recommendation}`; Unresolved Decision D-04 pending approval).
   - **Identity Equivalence (1 FD):** Duplicate clone column eliminated with zero information loss (`FD-BRPE-04`: `source_event_id <-> origin_incident_id`).
   - **Separation of Non-FD Constraints:** Weight sum invariant ($\sum w_i = 1.0$) strictly separated as an intra-row table `CHECK` constraint, not counted as an FD.
   - **Exact Accounting Sum:** $\mathbf{20 + 8 + 4 + 3 + 1 + 1 + 1 = 38 \quad (100\% \text{ of Original Baseline})}$.
   - **Verification Result:** **MATHEMATICALLY SUPPORTED & RIGOROUSLY CLASSIFIED (38/38 ORIGINAL FDs PRESERVED / ACCOUNTED FOR)**.
3. **Attribute Preservation:**
   - 100% of raw workbook attributes are accounted for: stored in normalized tables, restored via foreign keys, or modeled as virtual generated columns / constraints. Zero columns silently lost.
   - **Verification Result:** **100% PRESERVED**.

---

## 8. Preservation of All 32 Approved Conceptual Relationships

All 32 relationships from TASK-004 relationship catalogue are explicitly verified:
- **REL-01 to REL-06:** Master formulation, facility zones, and batch storage relationships intact.
- **REL-07 (`Batch_Recursive_Lineage`):** Enforced via `Batch.parent_batch_id -> Batch.batch_id` (450 nulls, 50 populated values, Rule `BR-06/07`, `FK-13`).
- **REL-08 to REL-13:** Inter-facility shipment transit and fleet relationships intact.
- **REL-14 to REL-19:** Equipment deployment, telemetry streaming, and incident logging relationships intact.
- **REL-20 (`Batch_Evaluated_In_CPIS`):** Enforced via `CPIS_Result.batch_id -> Batch.batch_id` (1:1).
- **REL-21 (`CPIS_Result_Uses_Config`):** **RESTORED AS DIRECT FOREIGN KEY** via `CPIS_Result.weight_config_id -> CPIS_Weight_Configuration.weight_config_id` (Audit Check `FK-27`, 500/500 matches).
- **REL-22 (`CPIS_Triggered_By_Event`):** Enforced via `CPIS_Result.triggered_by_event -> Sensor_Breach_Event.event_id` (optional FK).
- **REL-23 & REL-24:** 1:1 derived analytical extensions (`ERSL_Result`, `MKT_Result`) referencing `Batches`.
- **REL-25 to REL-30:** Risk propagation catalyst, target batch, shipment linkage (1,488 in-transit; 4,960 not shipment-linked), and 1:2 synthetic evidence presence intervals intact.
- **REL-31 & REL-32:** Disjoint, partial `Equipment` specialization hierarchy into `Telemetry_Gateway` (DEV-TEL-*) and `Incident_Logger` (DEV-LOGGER-*) intact.

---

## 9. Governance Restrictions & Baseline Invariants

- **Authoritative Dataset:** Immutable SHA-256 verified pre- and post-execution: `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d`.
- **Closed Tasks:** TASK-002, TASK-003, TASK-004, and TASK-005 deliverables remain completely untouched.
- **Git State:** Clean staging area (`git diff --cached` is empty; 0 commits, 0 pushes).
- **Downstream Boundary:** TASK-007 (Physical Database Implementation / DDL) has strictly **not** been started.

---

## 10. Execution Evidence and Verification Scripts

To ensure 100% computational reproducibility and transparency, the following technical execution details are documented:

1. **Initial Inline Execution Failure & Root Cause:**
   - An initial diagnostic command using PowerShell inline syntax (`python -c "import sys, os; print(...)"`) failed with exit code 1 (`SyntaxError: '(' was never closed`).
   - *Technical Root Cause:* Windows PowerShell command-line parsing strips or misinterprets nested double and single quotes passed via `-c`, truncating characters before handing the string to the Python interpreter.
   - *Resolution:* In accordance with permanent project engineering rules, all subsequent verification logic was written to structured, standalone Python scripts in `scratch/` and executed directly via `python scratch/<script_name>.py`.

2. **Executed Verification Scripts (100% Exit Code 0):**
   - `scratch/verify_normalization_math.py`: Automated verification of lossless join conditions, superkey closures in $F^+$, and attribute preservation.
   - `scratch/test_python_runtime.py`: Python runtime environment diagnostic validating execution paths, host environment variables, and module imports.
   - `scratch/reconcile_38_fds.py`: Complete audit and reconciliation of all 38 functional dependencies against TASK-005 `functional_dependency_register.csv`.
   - `scratch/update_registers_final.py`: Verified updates to `normal_form_assessment.csv`, `primary_foreign_key_register.csv`, and `decomposition_register.csv`.

3. **Runtime Environment Deviation:**
   - Host interpreter: Python `3.10.1` (`C:\Users\Priyanka S\AppData\Local\Programs\Python\Python310\python.exe`).
   - `CONDA_PREFIX`: `None` (standard host Python environment used rather than an isolated conda environment; documented as an approved environment deviation).
