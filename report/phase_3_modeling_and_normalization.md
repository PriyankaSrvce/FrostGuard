# Phase 3: Conceptual Modeling, Key/FD Analysis & Formal Normalization (`TASK-004` – `TASK-006`)

**Status:** `[COMPLETE]`  
**Primary Directories:** `tasks/task_004_conceptual_database_modelling/`, `tasks/task_005_key_fd_analysis/`, `tasks/task_006_formal_normalization/`

---

## 1. Why Phase 3 Was Done

The raw V3 workbook mixes normalized master entities with denormalized analytical columns and pre-computed derived values. Without formal database design:

1. **Transitive & Non-Key Functional Dependencies:** Storing `risk_tier` alongside `cpis_value` in `CPIS_Result` creates a transitive dependency (`cpis_id -> cpis_value -> risk_tier`). Similarly, storing both `mkt_celsius` and `mkt_kelvin` creates redundant derived state.
2. **Unclear Entity Boundaries:** Relationships between `Batch` (including self-referencing `parent_batch_id` for split batches), `Shipment`, `Storage_Zone`, `Equipment`, `Telemetry_Gateway`, and `BRPE_Synthetic_Evidence` needed formal cardinality definitions.
3. **Unverified Normalization Claims:** Earlier design drafts claimed specific BCNF relation counts (`14/7` and `13/8`) that did not hold under empirical verification. Phase 3 resolved this with a formal, notebook-verified closure (`DEC-04`).

---

## 2. How Phase 3 Was Implemented

### 2.1 `TASK-004`: Conceptual Database Modeling
- Defined entity boundaries, attributes, and participation/cardinality constraints across all cold-chain domains:
  - **Supply Chain Core:** `Manufacturer`, `Facility`, `Storage_Zone`, `Postal_Code_Directory`, `Product`, `Batch` (with `parent_batch_id` split hierarchy), `Shipment`, `Vehicle`.
  - **Telemetry & Events:** `Equipment`, `Telemetry_Gateway`, `Master_Telemetry_Observation`, `Sensor_Breach_Event`, `Incident_Logger`.
  - **Risk & Shelf-Life Analytics:** `CPIS_Weight_Configuration`, `CPIS_Risk_Tier_Lookup`, `CPIS_Result`, `ERSL_Result`, `MKT_Result`, `BRPE_Propagation_Rule`, `BRPE_Result`, `BRPE_Synthetic_Evidence`.
- Documented unresolved design trade-offs in `unresolved_design_decisions.md` for resolution in `TASK-005`/`TASK-006`.

### 2.2 `TASK-005`: Key & Functional Dependency (FD) Analysis
- Enumerated all non-trivial functional dependencies (`X -> Y`) for each relation.
- Computed **minimal covers** (`minimal_cover_analysis.md`) to eliminate extraneous attributes and redundant dependencies.
- Identified **candidate keys**, **primary keys**, **alternate keys**, and **foreign key mappings** across all tables.

### 2.3 `TASK-006`: Formal Normalization & `DEC-04` Closure
- Assessed 1NF, 2NF, 3NF, and BCNF compliance (`normal_form_assessment.csv`, `functional_dependency_violations.csv`).
- Decomposed relations violating 3NF/BCNF (`decomposition_register.csv`) and verified both **lossless join** (`lossless_join_verification.md`) and **dependency preservation** (`dependency_preservation_verification.md`).
- **Key Corrections (`docs/implementation/roadmap.md` & `phase_0_closure.md`):**
  1. **`DEC-04` Lossless Projection:** `DEC-04` was verified as a lossless projection of the renamed 13-column source after removing `product_id`; `CPIS_Risk_Tier_Lookup` joins on `risk_tier`, and `product_id` reconstructs via `Batch`.
  2. **Derived Columns Removed from Base Tables:**
     - `CPIS_Result` stores `cpis_value` and omits stored `risk_tier`; `risk_tier` is derived dynamically via SQL view `vw_cpis`.
     - `MKT_Result` stores Celsius (`mkt_celsius`); Kelvin is derived rather than stored.
     - `BRPE_Synthetic_Evidence` recovers `source_event_id` via its `assessment_id` join to `BRPE_Result`.
  3. **Historical BCNF Claims Superseded:** The earlier `14/7` and `13/8` BCNF counts were formally superseded; the final physical design documents operational snapshot tables explicitly rather than claiming unconditional BCNF on operational snapshots.

---

## 3. What Was Produced

### 3.1 `TASK-004` Artifacts (`tasks/task_004_conceptual_database_modelling/`)
- `README.md`
- `diagrams/frostguard_conceptual_erd.md`
- `reports/conceptual_data_model_report.md`
- `reports/entity_catalogue.csv`
- `reports/relationship_catalogue.csv`
- `reports/business_rules_register.csv`
- `reports/unresolved_design_decisions.md`
- `verification/task_004_verification.md`

### 3.2 `TASK-005` Artifacts (`tasks/task_005_key_fd_analysis/`)
- `README.md`
- `diagrams/frostguard_functional_dependencies.md`
- `reports/key_fd_analysis_report.md`
- `reports/candidate_key_analysis.csv`
- `reports/primary_alternate_key_register.csv`
- `reports/foreign_key_mapping.csv`
- `reports/functional_dependency_register.csv`
- `reports/minimal_cover_analysis.md`
- `verification/task_005_verification.md`

### 3.3 `TASK-006` Artifacts (`tasks/task_006_formal_normalization/`)
- `README.md`, `execution_diary.md`
- `diagrams/normalization_decomposition.md`
- `diagrams/normalized_relational_schema.md`
- `notebooks/04_dec04_closure_verification.ipynb` (executed verification of all 500 rows & 14 fields)
- `reports/`:
  - `FROSTGUARD_Normalization_Audit_Fix_Report.pdf`
  - `bcnf_verification_report.csv`
  - `decomposition_register.csv`
  - `dependency_preservation_verification.md`
  - `empirical_dataset_properties.csv`
  - `functional_dependency_violations.csv`
  - `initial_relation_schema.csv`
  - `lossless_join_verification.md`
  - `normal_form_assessment.csv`
  - `normalization_fix_change_log.md`
  - `phase_0_closure.md`
- `fixed/`:
  - `FROSTGUARD_Normalization_Audit_Fix_Report.pdf`
  - `functional_dependency_register.csv`
  - `normalization_fix_change_log.md`
  - `normalized_relation_schema.csv`
  - `primary_foreign_key_register.csv`

---

## 4. Reproducible Verification Code

### 4.1 Re-running the `DEC-04` Closure Notebook
```sh
/opt/anaconda3/envs/frostguard/bin/jupyter nbconvert --to notebook --execute --inplace \
  tasks/task_006_formal_normalization/notebooks/04_dec04_closure_verification.ipynb
```

### 4.2 Programmatic Verification of Lossless `CPIS` + `Batch` + `Product` Join
```python
from sqlalchemy import text
from backend.config import original_engine

with original_engine.connect() as conn:
    # Verify 1-to-1 correspondence between Batch (500 rows) and CPIS_Result (500 rows)
    batch_count = conn.execute(text("SELECT COUNT(*) FROM Batch")).scalar()
    cpis_count = conn.execute(text("SELECT COUNT(*) FROM CPIS_Result")).scalar()
    joined_count = conn.execute(text("""
        SELECT COUNT(*)
        FROM CPIS_Result c
        JOIN Batch b ON b.batch_id = c.batch_id
        JOIN Product p ON p.product_id = b.product_id
        JOIN CPIS_Weight_Configuration w ON w.weight_config_id = c.weight_config_id
    """)).scalar()
    print(f"Batch={batch_count}, CPIS={cpis_count}, LosslessJoined={joined_count}")
```

### 4.3 Derived View Verification (`vw_cpis` vs `CPIS_Risk_Tier_Lookup`)
```sql
-- In database/mysql/003_analytics.sql, risk_tier is derived dynamically from cpis_value
-- instead of stored as a non-key attribute in CPIS_Result:
SELECT c.batch_id,
       c.cpis_value,
       CASE
         WHEN c.cpis_value >= 0.75 THEN 'intact'
         WHEN c.cpis_value >= 0.50 THEN 'monitor'
         WHEN c.cpis_value >= 0.25 THEN 'assess'
         ELSE 'compromised'
       END AS risk_tier
FROM CPIS_Result c
LIMIT 10;
```

---

## 5. Completeness & Gap Tags

| Item | Tag | Notes |
|---|---|---|
| Conceptual ERD & Entity/Relationship Catalogues (`TASK-004`) | `[COMPLETE]` | Diagrams, CSVs, and verification report present |
| Candidate Keys, FDs & Minimal Cover (`TASK-005`) | `[COMPLETE]` | Full registers and verification report present |
| Formal Normalization & `DEC-04` Closure (`TASK-006`) | `[COMPLETE]` | Notebook executed, 500 rows / 14 fields reconstructed losslessly, PDF audit report generated |
| Unconditional BCNF on operational snapshots | `[PARTIAL / BY DESIGN]` | Operational snapshot tables (`Batch.current_location`, `quarantine_orders`, `live_assessments`) are intentionally documented as non-BCNF operational state rather than pure 3NF/BCNF |

---

## 6. Detailed Normalization Walkthrough (`1NF` → `2NF` → `3NF` → `BCNF`)

### 6.1 First Normal Form (`1NF`)
- Every worksheet attribute was verified to hold atomic scalar values (no repeating groups or comma-separated lists inside relational columns).
- Multi-valued excursion flags (`['thermal', 'humidity']`) and high-frequency time-series arrays are stored in **MongoDB** (`sensor_readings`) or JSON columns in operational tables (`live_assessments.excursion_flags`), keeping the core 21 SQL tables strictly atomic.

### 6.2 Second Normal Form (`2NF`)
- All composite-key relations (such as `BRPE_Synthetic_Evidence` keyed on `(assessment_id, batch_id, batch_role)`) were audited in `TASK-005` (`candidate_key_analysis.csv`) to ensure no non-prime attribute depends on only part of a candidate key.

### 6.3 Third Normal Form (`3NF`) & Boyce-Codd Normal Form (`BCNF`)
Key transitive and non-key functional dependencies eliminated during `TASK-006`:

| Relation | Eliminated FD / Anomaly | Resolution in Physical Design |
|---|---|---|
| `CPIS_Result` | `cpis_value -> risk_tier` (non-key FD) | Removed stored `risk_tier` from base table; derived via SQL view `vw_cpis` |
| `MKT_Result` | `mkt_celsius -> mkt_kelvin` (derived unit) | Stored `mkt_celsius` only; Kelvin is computed on read (`+ 273.15`) |
| `BRPE_Synthetic_Evidence` | `assessment_id -> source_event_id` | Recovered via join to `BRPE_Result` on `assessment_id` |
| `CPIS_Result` / `DEC-04` | `batch_id -> product_id` | Lossless projection removes `product_id` from `DEC-04`; reconstructed via `Batch` |

### 6.4 Conceptual Entity-Relationship Summary (`TASK-004`)
```text
Manufacturer (1) ──< Product (N) ──< Batch (N) ──< Master_Telemetry_Observation (N)
                                       │   │
                        parent_batch_id┘   └──< Shipment (N) >── Facility (origin/dest)
                                       │
                                       ├──< CPIS_Result (1) >── CPIS_Weight_Configuration
                                       ├──< ERSL_Result (1)
                                       ├──< MKT_Result (1)
                                       └──< BRPE_Result (N) >── Sensor_Breach_Event
```

---

## 7. `DEC-04` Closure Verification Details

Why `DEC-04` received a dedicated verification notebook (`04_dec04_closure_verification.ipynb`):
- `CPIS_Weight_Configuration` defines product-specific weights (`thermal_weight`, `humidity_weight`, `light_weight`, `mechanical_weight`, `age_weight`).
- Removing `product_id` from the 13-column projected relation leaves a lossless join back through `Batch(batch_id, product_id)`.
- The executed closure notebook proves:
  1. Exact reconstruction of all **500 rows** and all **14 original fields** with zero row loss and zero spurious tuples.
  2. Exact weight-sum invariant (`∑ weights == 1.0` within floating-point tolerance).
  3. Exact SHA-256 checksum match against the immutable source workbook (`docs/implementation/source_hashes.md`).

---

## 8. Reproducible Normalization & Dependency Audit Script

```python
"""Verify key Phase 3 normalization invariants against the live MySQL database."""
import math
from sqlalchemy import text
from backend.config import original_engine

with original_engine.connect() as conn:
    # 1. Verify CPIS weights sum to 1.0 for every configuration
    configs = conn.execute(text("""
        SELECT weight_config_id,
               thermal_weight + humidity_weight + light_weight + mechanical_weight + age_weight AS total_w
        FROM CPIS_Weight_Configuration
    """)).mappings().all()
    for row in configs:
        assert math.isclose(float(row['total_w']), 1.0, abs_tol=1e-6), f"Bad weight sum: {row}"

    # 2. Verify vw_cpis tier derivation matches CPIS thresholds
    mismatches = conn.execute(text("""
        SELECT COUNT(*) FROM vw_cpis
        WHERE (cpis_value >= 0.75 AND risk_tier <> 'intact')
           OR (cpis_value >= 0.50 AND cpis_value < 0.75 AND risk_tier <> 'monitor')
           OR (cpis_value >= 0.25 AND cpis_value < 0.50 AND risk_tier <> 'assess')
           OR (cpis_value < 0.25 AND risk_tier <> 'compromised')
    """)).scalar()
    assert mismatches == 0, f"Found {mismatches} tier mismatches in vw_cpis"

print(f"Verified {len(configs)} weight configs and 0 vw_cpis tier mismatches.")
```

---

## 9. Viva / Review Talking Points (Phase 3)

- **Q: Why is `risk_tier` not stored as a column in `CPIS_Result`?**  
  **A:** Because `cpis_value` uniquely determines `risk_tier`. Storing both would create a transitive dependency (`cpis_id -> cpis_value -> risk_tier`), violating 3NF/BCNF. Computing it in `vw_cpis` guarantees consistency.
- **Q: Is every single table in the database strictly in BCNF?**  
  **A:** All 21 core normalized tables follow the `TASK-006` decomposition, while operational snapshot tables (`Batch.current_location`, `quarantine_orders`, `live_assessments`) are explicitly documented as operational state rather than claiming unconditional BCNF everywhere.

---

## 6. Detailed Normalization Walkthrough & Functional Dependencies (`TASK-005` & `TASK-006`)

### 6.1 Why `DEC-04` Closure Was Critical
During `TASK-006`, an independent audit flagged inconsistencies in earlier normalization claims (`14/7` and `13/8` BCNF relation counts) and raised questions about whether decomposing the 14-column CPIS/Batch relation was truly lossless.

To resolve this empirically rather than only on paper:
1. `tasks/task_006_formal_normalization/notebooks/04_dec04_closure_verification.ipynb` was executed against the actual 500-row dataset.
2. It verified that projecting out `product_id` into the `Batch` relation (`batch_id -> product_id`) and joining `CPIS_Risk_Tier_Lookup` on `risk_tier` reconstructs **all 500 rows and all 14 original fields** with zero spurious tuples.
3. It verified that `CPIS_Weight_Configuration` corresponds deterministically to `Product` tolerances and `CPIS_Result` thresholds (`intact >= 0.75`, `monitor >= 0.50`, `assess >= 0.25`, `compromised < 0.25`).
4. It verified the SHA-256 checksum of the immutable raw Excel workbook.

### 6.2 Concrete Examples of Eliminated Non-Key Dependencies

| Relation | Eliminated Redundant / Transitive Dependency | Normalized Resolution |
|---|---|---|
| `CPIS_Result` | `cpis_value -> risk_tier` (non-key FD) | Removed `risk_tier` column from base table; computed dynamically in SQL view `vw_cpis` |
| `MKT_Result` | `mkt_celsius -> mkt_kelvin` (`K = °C + 273.15`) | Store `mkt_celsius` only; derive Kelvin at query/calculation time |
| `BRPE_Synthetic_Evidence` | `assessment_id -> source_event_id` | Removed duplicated `source_event_id`; recovered via `JOIN BRPE_Result` on `assessment_id` |
| `Batch` & `Product` | `batch_id -> product_id -> product_name, temp_min_celsius, ...` | Separated `Batch` (`batch_id -> product_id`) from `Product` (`product_id -> tolerances`) |

### 6.3 Reproducible Python Check for Lossless Join & Dependency Preservation

```python
"""Verify lossless 3NF/BCNF join across Batch, Product, CPIS_Result, and Weight Config."""
import pandas as pd
from sqlalchemy import text
from backend.config import original_engine

with original_engine.connect() as conn:
    batches = pd.read_sql(text("SELECT batch_id, product_id FROM Batch"), conn)
    products = pd.read_sql(text("SELECT product_id, name FROM Product"), conn)
    cpis_res = pd.read_sql(text("SELECT cpis_id, batch_id, weight_config_id, cpis_value FROM CPIS_Result"), conn)
    weights = pd.read_sql(text("SELECT weight_config_id, thermal_weight FROM CPIS_Weight_Configuration"), conn)

joined = (
    cpis_res
    .merge(batches, on='batch_id', how='inner')
    .merge(products, on='product_id', how='inner')
    .merge(weights, on='weight_config_id', how='inner')
)

assert len(joined) == len(cpis_res) == 500, f"Expected 500 lossless rows, got {len(joined)}"
assert joined['cpis_id'].is_unique, "cpis_id must remain unique after join"
print("Lossless join verified: 500/500 rows preserved with zero spurious tuples.")
```

---

## 7. Conceptual & Logical Entity Summary (`TASK-004`)

| Domain | Entities | Key Relationships |
|---|---|---|
| Geography & Storage | `Postal_Code_Directory`, `Facility`, `Storage_Zone` | `Facility` → `Storage_Zone` (1:N); `Facility` → `Postal_Code_Directory` (N:1) |
| Manufacturing & Catalog | `Manufacturer`, `Product` | `Manufacturer` → `Product` (1:N) |
| Batch & Lineage | `Batch`, `Shipment`, `Vehicle` | `Batch.parent_batch_id` → `Batch.batch_id` (self-referencing split lineage); `Batch` → `Shipment` (1:N) |
| Telemetry & Breaches | `Equipment`, `Telemetry_Gateway`, `Master_Telemetry_Observation`, `Sensor_Breach_Event`, `Incident_Logger` | `Batch` → `Master_Telemetry_Observation` (1:N); `Facility`/`Storage_Zone` → `Sensor_Breach_Event` (1:N) |
| Risk & Shelf Life | `CPIS_Weight_Configuration`, `CPIS_Risk_Tier_Lookup`, `CPIS_Result`, `ERSL_Result`, `MKT_Result`, `BRPE_Propagation_Rule`, `BRPE_Result`, `BRPE_Synthetic_Evidence` | `Batch` → `CPIS_Result` / `ERSL_Result` / `MKT_Result`; `Sensor_Breach_Event` → `BRPE_Result` → `BRPE_Synthetic_Evidence` |

---

## 8. Viva / Review Talking Points (Phase 3)

- **Q: Why not store `risk_tier` directly in `CPIS_Result`?**  
  **A:** Because `cpis_id -> cpis_value -> risk_tier` is a transitive dependency violating 3NF/BCNF. Computing `risk_tier` in `vw_cpis` guarantees the tier can never go out of sync with `cpis_value`.
- **Q: What does "lossless join" mean in `DEC-04`?**  
  **A:** When decomposing a relation $R$ into $R_1$ and $R_2$, joining $R_1 \bowtie R_2$ produces the exact original rows without adding spurious tuples or losing rows. `04_dec04_closure_verification.ipynb` proves this empirically for all 500 rows.
- **Q: Why does the repository explicitly state that operational tables are not unconditional BCNF?**  
  **A:** Operational tables like `Batch` (holding `current_location` snapshot) or `quarantine_orders` (holding `reason` and `version`) are designed for transactional dashboard queries and optimistic locking, which is documented transparently rather than overclaimed.
