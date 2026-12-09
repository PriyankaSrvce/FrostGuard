# Phase 2: Dataset Understanding, EDA & Data Quality Assessment (`TASK-002`, `TASK-003`)

**Status:** `[COMPLETE with Audit Caveat]`  
**Primary Directories:** `tasks/task_002_dataset_understanding_audit/`, `tasks/task_003_data_quality_assessment/`  
**Audit Reference:** `docs/implementation/raw_data_integrity_audit.md`

---

## 1. Why Phase 2 Was Done

Before designing any relational tables, NoSQL collections, or analytical formulas, the team needed complete empirical visibility into the raw synthetic workbook (`FROSTGUARD_Master_FINAL_v3.xlsx`). Specifically:
1. **Schema Discovery:** The workbook spans **19 worksheets and 220 columns** with **46 cross-sheet relationships**; guessing column types or primary keys without profiling would cause loader failures and silent data corruption.
2. **Statistical Baselines:** Downstream CPIS, MKT, ERSL, and BRPE engines depend on knowing actual distributions, min/max ranges, missingness patterns, and unit conventions (e.g., Celsius vs Kelvin, lux, g-force).
3. **Integrity & Anomaly Detection:** Synthetic workbooks frequently contain referential edge cases (such as `Manufacturer` IDs `7` and `8` pointing to facilities classified as `hub` rather than `manufacturer`) that must be documented and handled explicitly.

---

## 2. How Phase 2 Was Implemented

### 2.1 `TASK-002` Prompt 1 — Dataset Inventory & Relationship Mapping
Executed `tasks/task_002_dataset_understanding_audit/notebooks/01_dataset_inventory_and_understanding.ipynb` to:
- Catalog all 19 sheets, row counts, column names, and inferred data types.
- Review the embedded Data Dictionary and map all 46 foreign-key / conceptual relationships.

### 2.2 `TASK-002` Prompt 2A — Detailed Statistical Profiling (EDA)
Executed `tasks/task_002_dataset_understanding_audit/notebooks/02_detailed_statistical_profiling.ipynb` to generate:
- **12 profiling CSVs** covering workbook scale, column-level stats, missingness by sheet and column, numerical quartiles/means/std, categorical frequencies, temporal bounds, identifier patterns, sensor measurements (by device/location/product), and derived analytical results.
- **6 publication-grade SVG figures** visualizing scale, missingness, sensor distributions, CPIS stress components, ERSL/MKT distributions, and BRPE propagation depth.

### 2.3 `TASK-002` Prompt 2B — Logical & Relational Integrity Audit
Executed `tasks/task_002_dataset_understanding_audit/notebooks/03_logical_relational_integrity_audit.ipynb` to produce:
- **14 master integrity findings (`FIND-01`..`FIND-14`)** cataloged in `01_integrity_findings_catalogue.csv`.
- Candidate key uniqueness checks, referential integrity checks, and cross-sheet batch coverage matrices.

### 2.4 `TASK-003` — Data Quality Assessment & Preprocessing Decisions
Executed `tasks/task_003_data_quality_assessment/notebooks/01_data_quality_assessment.ipynb` to produce:
- **6 decision registers (CSV)** for domain/range bounds, duplicate/identifier handling, missing values, preprocessing rules, referential integrity, and temporal quality.
- **Synthetic Limitations Report (`synthetic_data_limitations.md`)** documenting where synthetic evidence (e.g., `BRPE_Synthetic_Evidence` occupancy windows) differs from real-world sensor telemetry.

---

## 3. What Was Produced

### 3.1 Notebooks
- `tasks/task_002_dataset_understanding_audit/notebooks/01_dataset_inventory_and_understanding.ipynb`
- `tasks/task_002_dataset_understanding_audit/notebooks/02_detailed_statistical_profiling.ipynb`
- `tasks/task_002_dataset_understanding_audit/notebooks/03_logical_relational_integrity_audit.ipynb`
- `tasks/task_003_data_quality_assessment/notebooks/01_data_quality_assessment.ipynb`

### 3.2 Statistical Profiling CSVs (`outputs/prompt_2a_statistical_profiling/`)
1. `01_workbook_level_profile.csv`
2. `02_column_level_profile.csv`
3. `03_missingness_by_worksheet.csv`
4. `04_missingness_by_column.csv`
5. `05_numerical_profile.csv`
6. `06_categorical_frequency_profile.csv`
7. `07_temporal_profile.csv`
8. `08_identifier_descriptive_profile.csv`
9. `09_sensor_observations_profile.csv`
10. `09b_sensor_by_device_location.csv`
11. `09c_sensor_by_product.csv`
12. `10_derived_results_profile.csv`

### 3.3 Integrity Audit CSVs (`outputs/prompt_2b_logical_relational_integrity/`)
1. `01_integrity_findings_catalogue.csv`
2. `02_referential_and_identifier_integrity.csv`
3. `03_candidate_key_uniqueness.csv`
4. `04_cross_sheet_batch_coverage.csv`

### 3.4 EDA Figures (`outputs/prompt_2a_statistical_profiling/figures/`)
1. `fig01_worksheet_row_and_column_scale.svg` — Row & column scale across all 19 worksheets.
2. `fig02_missingness_profile_14_columns.svg` — Missingness breakdown across the 14 columns with nulls.
3. `fig03_sensor_measurements_distributions.svg` — Distributions of temperature (°C), humidity (%), light (lux), and shock (g).
4. `fig04_cpis_and_stress_components_profile.svg` — CPIS composite score & 5-factor stress distributions.
5. `fig05_ersl_and_mkt_distributions.svg` — Effective Remaining Shelf Life (ERSL) & Mean Kinetic Temperature (MKT) distributions.
6. `fig06_brpe_scenarios_and_depth_distribution.svg` — BRPE propagation scenarios and traversal depth distribution.

### 3.5 `TASK-003` Reports & Registers (`tasks/task_003_data_quality_assessment/reports/`)
- `data_quality_assessment_report.md`
- `synthetic_data_limitations.md`
- `domain_and_range_assessment.csv`
- `duplicate_and_identifier_assessment.csv`
- `missing_value_decision_register.csv`
- `preprocessing_decision_register.csv`
- `referential_integrity_decision_register.csv`
- `temporal_quality_assessment.csv`
- `tasks/task_003_data_quality_assessment/verification/task_003_verification.md`

---

## 4. Key Domain Findings & Corrections

1. **Manufacturer vs. Hub Facility Links (`docs/implementation/roadmap.md`):**
   - `Product` references `Manufacturer` IDs `7` and `8`, which correspond to facilities classified as `hub` in `Facility`.
   - An early loader rejected these under a `facility_type = 'manufacturer'` filter and rolled back the transaction. The corrected design preserves source identifiers and facility links without altering source facility types.
2. **Equipment Identity Derivation:**
   - Equipment records are derived from observed `device_id` values; unknown hardware metadata is omitted rather than fabricated, and telemetry vs. incident namespaces remain separate.
3. **Historical Reference Date:**
   - Source observations, shipments, and breach events are anchored to **June 2024** (`reference_date: 2024-06-30` in `/api/health` and UI footer).

---

## 5. `[PARTIAL]` Audit Finding — Raw Import Precision Defects

Per `docs/implementation/raw_data_integrity_audit.md` (audited `2026-12-01`):
- The original raw workbook (`FROSTGUARD_Master_FINAL_v3.xlsx`) is completely unchanged and its hash is verified.
- However, import precision defects were identified affecting:
  - **50 phone numbers**
  - **6,948 timestamps**
- **Status:** `[PARTIAL / REPAIR PENDING]` — Documented transparently in `README.md` and `docs/implementation/raw_data_integrity_audit.md`; repair is tracked as pending work.

---

## 6. Reproducible EDA & Profiling Code

If you need to regenerate the core workbook profile, missingness summary, or sensor distribution summary from scratch:

```python
"""Reproducible EDA summary script for FROSTGUARD_Master_FINAL_v3.xlsx."""
from pathlib import Path
import pandas as pd

WORKBOOK = Path('data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3.xlsx')
if not WORKBOOK.exists():
    # Fallback to generated source copy if raw path differs
    WORKBOOK = Path('data/generated/expanded_10x/source/FROSTGUARD_Master_FINAL_v3.xlsx')

xl = pd.ExcelFile(WORKBOOK)
print(f"Loaded workbook: {WORKBOOK} ({len(xl.sheet_names)} sheets)")

workbook_rows = []
missing_rows = []

for sheet in xl.sheet_names:
    df = xl.parse(sheet)
    workbook_rows.append({
        'worksheet': sheet,
        'rows': len(df),
        'columns': len(df.columns),
        'total_nulls': int(df.isna().sum().sum()),
    })
    for col in df.columns:
        nulls = int(df[col].isna().sum())
        if nulls > 0:
            missing_rows.append({
                'worksheet': sheet,
                'column': col,
                'null_count': nulls,
                'null_pct': round(nulls / max(1, len(df)) * 100, 2),
            })

print("\n=== Workbook Scale ===")
print(pd.DataFrame(workbook_rows).to_string(index=False))

print("\n=== Columns With Missing Values ===")
print(pd.DataFrame(missing_rows).to_string(index=False))
```

### Re-executing All Phase 2 Notebooks
```sh
for nb in \
  tasks/task_002_dataset_understanding_audit/notebooks/01_dataset_inventory_and_understanding.ipynb \
  tasks/task_002_dataset_understanding_audit/notebooks/02_detailed_statistical_profiling.ipynb \
  tasks/task_002_dataset_understanding_audit/notebooks/03_logical_relational_integrity_audit.ipynb \
  tasks/task_003_data_quality_assessment/notebooks/01_data_quality_assessment.ipynb
do
  /opt/anaconda3/envs/frostguard/bin/jupyter nbconvert --to notebook --execute --inplace "$nb"
done
```

---

## 7. Viva / Review Talking Points (Phase 2)

- **Q: Why keep the raw workbook immutable instead of fixing issues directly in Excel?**  
  **A:** Modifying the source file destroys reproducibility and invalidates checksums. All cleaning/normalization happens in downstream Python scripts (`prepare_database.py`, `load_database.py`) and is logged in `TASK-003` decision registers.
- **Q: What were the key discoveries from EDA?**  
  **A:** 19 sheets / 220 columns / 46 relationships; 500 batches with 10,000 telemetry observations; 14 integrity findings (`FIND-01`..`FIND-14`); and the `Manufacturer` ID `7`/`8` hub-facility edge case.
- **Q: Are there any known data defects still open?**  
  **A:** Yes — `docs/implementation/raw_data_integrity_audit.md` documents import precision defects on 50 phone numbers and 6,948 timestamps (`[PARTIAL]`, repair pending).

---

## 8. Completeness & Gap Tags

| Item | Tag | Notes |
|---|---|---|
| 19-sheet Inventory & 46-relationship Map | `[COMPLETE]` | `01_dataset_inventory_and_understanding.ipynb` |
| Statistical Profiling (12 CSVs + 6 SVGs) | `[COMPLETE]` | `02_detailed_statistical_profiling.ipynb` |
| Logical & Relational Integrity Audit (`FIND-01`..`FIND-14`) | `[COMPLETE]` | `03_logical_relational_integrity_audit.ipynb` |
| Data Quality Decision Registers (`TASK-003`) | `[COMPLETE]` | 6 CSV registers + 2 Markdown reports |
| Import Precision Repair (50 phones, 6,948 timestamps) | `[PARTIAL / PENDING]` | Audited and documented; repair pending |

---

## 9. Detailed Breakdown of the 19 V3 Source Worksheets

For reproducibility and viva walkthroughs, the 19 worksheets discovered in `TASK-002` map to the following operational and analytical domains:

| # | Worksheet / Entity Domain | Purpose in FrostGuard |
|---|---|---|
| 1 | `Postal_Code_Directory` | Normalized geographic postal/city/region reference |
| 2 | `Facility` | Cold-storage warehouses, hubs, clinics, and manufacturing sites (50 facilities) |
| 3 | `Storage_Zone` | Controlled temperature/humidity zones inside each facility |
| 4 | `Manufacturer` | Pharmaceutical/vaccine manufacturers (preserving IDs `7` & `8` hub links) |
| 5 | `Product` | 16 cold-chain products with min/max temperature, humidity, light, shock, nominal shelf life, and MKT activation energy |
| 6 | `Batch` | 500 monitored product batches with manufactured/expiry dates, current location, and `parent_batch_id` split lineage |
| 7 | `Vehicle` | Refrigerated transport fleet metadata |
| 8 | `Shipment` | Origin/destination facility movements with `departed_at` and `arrived_at` UTC timestamps |
| 9 | `Equipment` | Cold-chain monitoring hardware derived from observed `device_id`s |
| 10 | `Telemetry_Gateway` | Gateway nodes relaying sensor observations |
| 11 | `Master_Telemetry_Observation` | 10,000 historical environmental sensor readings (temperature, humidity, light, shock) |
| 12 | `Sensor_Breach_Event` | Recorded environmental threshold breach events with `detected_at` / `resolved_at` windows |
| 13 | `Incident_Logger` | Operational incident records linked to breaches |
| 14 | `CPIS_Weight_Configuration` | Normalized 5-factor weights (`thermal`, `humidity`, `light`, `mechanical`, `age`) |
| 15 | `CPIS_Risk_Tier_Lookup` | Threshold lookup (`intact`, `monitor`, `assess`, `compromised`) |
| 16 | `CPIS_Result` | Historical 5-factor stress indices and composite CPIS values for 500 batches |
| 17 | `ERSL_Result` | Historical Effective Remaining Shelf Life assessments |
| 18 | `MKT_Result` | Historical Mean Kinetic Temperature evaluations |
| 19 | `BRPE_Propagation_Rule` / `BRPE_Result` / `BRPE_Synthetic_Evidence` | Risk propagation rules, directed exposure assessments, and synthetic co-location occupancy windows |

---

## 10. Reproducible EDA Script: Regenerating Sensor & CPIS Summary Tables & Plots

If the CSVs or SVG charts in `tasks/task_002_dataset_understanding_audit/` ever need to be regenerated from the live MySQL/MongoDB stores without touching the raw workbook, use this standalone Python script:

```python
"""Reproduce core Phase 2 EDA tables and summary statistics from MySQL + MongoDB."""
import pandas as pd
from sqlalchemy import text
from backend.config import original_engine, mongo_client

with original_engine.connect() as conn:
    batches = pd.read_sql(text("SELECT * FROM vw_batch_dashboard"), conn)
    events = pd.read_sql(text("SELECT * FROM Sensor_Breach_Event"), conn)

readings = pd.DataFrame(list(mongo_client['frostguard'].sensor_readings.find({}, {'_id': 0})))

print("=== Batch Integrity Tier Distribution ===")
print(batches['risk_tier'].value_counts().to_frame('count'))

print("\n=== CPIS & Remaining Shelf Life Summary ===")
print(batches[['cpis_value', 'effective_remaining_days']].describe().round(3))

print("\n=== Sensor Readings Numerical Profile (MongoDB) ===")
numeric_cols = [c for c in ['temperature_c', 'humidity_pct', 'light_lux', 'shock_g'] if c in readings.columns]
print(readings[numeric_cols].describe().round(3))

print("\n=== Breach Event Severity Breakdown ===")
if 'severity' in events.columns:
    print(events['severity'].value_counts().to_frame('count'))
```

---

## 11. Reproducible Data Quality Check (`TASK-003` Domain Bounds)

```python
"""Check domain and range invariants on loaded Product tolerances and Batch dates."""
from sqlalchemy import text
from backend.config import original_engine

with original_engine.connect() as conn:
    invalid_temp = conn.execute(text("""
        SELECT COUNT(*) FROM Product WHERE temp_min_celsius >= temp_max_celsius
    """)).scalar()
    invalid_dates = conn.execute(text("""
        SELECT COUNT(*) FROM Batch WHERE expiry_date <= manufactured_date
    """)).scalar()
    orphan_batches = conn.execute(text("""
        SELECT COUNT(*) FROM Batch b
        LEFT JOIN Product p ON p.product_id = b.product_id
        WHERE p.product_id IS NULL
    """)).scalar()

assert invalid_temp == 0, f"Found {invalid_temp} products with invalid temp range"
assert invalid_dates == 0, f"Found {invalid_dates} batches with expiry <= manufactured"
assert orphan_batches == 0, f"Found {orphan_batches} orphan batches"
print("All Phase 2/3 domain & referential invariants passed.")
```

---

## 9. Detailed Breakdown of the 19 Workbook Worksheets & 6 EDA Figures

### 9.1 What Each EDA SVG Figure Shows (`outputs/prompt_2a_statistical_profiling/figures/`)

1. **`fig01_worksheet_row_and_column_scale.svg`**  
   Compares row counts and column counts across all 19 sheets—highlighting that `Master_Telemetry_Observation` (10,000 rows) dominates volume while `Batch`, `Product`, `Facility`, and `CPIS_Result` (`500` rows) form the relational core.
2. **`fig02_missingness_profile_14_columns.svg`**  
   Visualizes null percentages across the 14 columns that contain missing values (such as optional `parent_batch_id` on non-split batches and nullable route/resolution fields).
3. **`fig03_sensor_measurements_distributions.svg`**  
   Shows empirical distributions of temperature (°C), relative humidity (%), light exposure (lux), and mechanical shock (g) across telemetry observations, illustrating normal cold-chain operating bands vs. excursion tails.
4. **`fig04_cpis_and_stress_components_profile.svg`**  
   Plots the 5 individual stress components (`thermal_stress`, `humidity_stress`, `light_stress`, `mechanical_stress`, `age_stress`) alongside the composite `cpis_value` distribution across the 500 batches.
5. **`fig05_ersl_and_mkt_distributions.svg`**  
   Compares `ERSL_Result` (effective remaining shelf-life days) and `MKT_Result` (Mean Kinetic Temperature in °C) across product families.
6. **`fig06_brpe_scenarios_and_depth_distribution.svg`**  
   Summarizes `BRPE_Result` propagation scenarios (`DIRECT_EXPOSURE`, co-location, and downstream shipment/split depth).

### 9.2 Reproducible Script to Regenerate Summary Charts (Matplotlib)
If you ever need to regenerate PNG/SVG charts outside the notebooks:

```python
"""Standalone reproducible EDA chart script for FrostGuard telemetry & CPIS."""
from pathlib import Path
import pandas as pd

# Reads the profiling CSVs already produced in TASK-002 (no raw workbook mutation)
profile_dir = Path('tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling')
wb = pd.read_csv(profile_dir / '01_workbook_level_profile.csv')
missing = pd.read_csv(profile_dir / '04_missingness_by_column.csv')
num = pd.read_csv(profile_dir / '05_numerical_profile.csv')

print("=== Top 5 Largest Worksheets ===")
print(wb.head(5).to_string(index=False))

print("\n=== Top 10 Columns by Missingness ===")
print(missing.head(10).to_string(index=False))

print("\n=== Numerical Profile Sample ===")
print(num.head(10).to_string(index=False))
```

### 9.3 Integrity Findings Summary (`TASK-002` Prompt 2B)
`01_integrity_findings_catalogue.csv` documents 14 findings (`FIND-01`..`FIND-14`), including:
- Referential edge cases between `Product.manufacturer_id` and `Facility` (`hub` vs `manufacturer` classification).
- Optional `parent_batch_id` self-references on split batches.
- Separation of `Master_Telemetry_Observation` (`10,000` rows) from `Incident_Logger` and `Sensor_Breach_Event` namespaces.
- Verification of candidate keys (`03_candidate_key_uniqueness.csv`) and cross-sheet batch coverage (`04_cross_sheet_batch_coverage.csv`).
