# FROSTGUARD V3 — Categorical Profiling Summary Report (`TASK-002` Prompt 2A)

- **Task ID:** `TASK-002` (Phase: Prompt 2A — Detailed Statistical Profiling)
- **Generated CSV Table:** [06_categorical_frequency_profile.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/06_categorical_frequency_profile.csv) (`327` category-level frequency rows across `56` profiled columns)

---

## 1. Overview of Categorical, Status, Flag & Configuration Columns

All categorical, status, boolean flag, and low/moderate-cardinality configuration columns across the 19 worksheets were profiled for distinct category counts, rank-ordered frequencies, percentages, dominant modes, rare categories (`<5%` of non-null rows when `distinct_categories > 2`), and singleton categories (`frequency == 1`).

---

## 2. Key Categorical Distributions Across Substantive Worksheets

### 2.1 Product & Weight Configuration Categories (`Products`, `CPIS_Weight_Config`, `Master_Observations`)
- **`Products.product_type` ($N=16$ products) vs. `Master_Observations.product_type` ($N=10,000$ readings):**
  - `vaccine`: `13 / 16` products (`81.25%`); `8,440 / 10,000` observations (`84.40%`, across `211` observed batches)
  - `biologic`: `2 / 16` products (`12.50%`); `920 / 10,000` observations (`9.20%`, across `23` observed batches)
  - `medicine`: `1 / 16` products (`6.25%`, singleton product `Oxytocin Injection`); `640 / 10,000` observations (`6.40%`, across `16` observed batches)
  - *(Observation: Report Part 2 Appendix A `products.product_type` ENUM also lists `'diagnostic'`, which has `0` rows in the V3 workbook).*
- **`Products.manufacturer_id` ($N=16$ products, 6 distinct values):**
  - `1`: `8` products (`50.00%`) | `2`: `3` products (`18.75%`) | `8`: `2` products (`12.50%`) | `3`: `1` product (`6.25%`, singleton) | `4`: `1` product (`6.25%`, singleton) | `7`: `1` product (`6.25%`, singleton).
- **`CPIS_Weight_Config` Constant Metadata Columns ($N=16$):**
  - `formula_version`: `'1.0.0-PROTOTYPE'` (`16/16`, `100%`)
  - `config_source`: `'Illustrative project calibration; not an official WHO/CDSCO weight specification'` (`16/16`, `100%`)
  - `config_status`: `'ILLUSTRATIVE_NORMALIZED'` (`16/16`, `100%`)

### 2.2 Batch & Shipment Statuses (`Batches`, `Master_Observations`, `Shipments`)
- **`Batches.batch_status` ($N=500$ batches as of `2024-06-30`):**
  - `active`: `489` batches (`97.80%`)
  - `assessed`: `9` batches (`1.80%` — rare `<5%`)
  - `quarantined`: `2` batches (`0.40%` — rare `<5%`)
  - *(Note: The 3 remaining ENUM values in Report Part 2 DDL — `'in_transit'`, `'delivered'`, `'discarded'` — have `0` rows in `Batches`).*
- **`Master_Observations.batch_status` ($N=10,000$ readings across 250 root batches):**
  - `active`: `9,760` readings (`97.60%`, across `244` observed batches)
  - `assessed`: `240` readings (`2.40%`, across `6` observed batches)
  - *(Neither of the `2` `quarantined` batches in `Batches` appears in the 250-batch `Master_Observations` subset).*
- **`Shipments.shipment_status` ($N=1,000$ shipments):**
  - `delivered`: `1,000 / 1,000` (`100.00%` — constant column in V3 workbook).

### 2.3 Facility, Storage Zone & Vehicle Categories (`Facilities`, `Storage_Zones`, `Vehicles`)
- **`Facilities.location_type` ($N=50$ facilities) vs. `Master_Observations.location_type` ($N=10,000$ readings across 12 facilities):**
  - In `Facilities` ($N=50$): `warehouse` (`28`, `56.00%`), `clinic` (`10`, `20.00%`), `hub` (`7`, `14.00%`), `manufacturer` (`5`, `10.00%`).
  - In `Master_Observations` ($N=10,000$ across 12 facilities): `manufacturer` (`4,200` rows, `42.00%`, 5 facilities), `hub` (`3,680` rows, `36.80%`, 4 facilities), `warehouse` (`2,120` rows, `21.20%`, 3 facilities). Zero `clinic` facilities appear in `Master_Observations`.
- **`Facilities.state` ($N=50$ facilities across 15 states):**
  - `Karnataka` (`19`, `38.00%`), `Maharashtra` (`6`, `12.00%`), `Tamil Nadu` (`5`, `10.00%`), `Kerala` (`4`, `8.00%`), `Telangana` (`3`, `6.00%`), `Gujarat` (`2`, `4.00%`), `Madhya Pradesh` (`2`, `4.00%`), `Andhra Pradesh` (`2`, `4.00%`), and **7 singleton states (`count = 1`, `2.00%` each)**: `Goa`, `Delhi`, `West Bengal`, `Haryana`, `Assam`, `Uttar Pradesh`, `Rajasthan`.
- **`Storage_Zones` ($N=102$ zones):**
  - `zone_label` (7 categories): `ILR-01` (`38`, `37.25%`), `ILR-02` (`28`, `27.45%`), `WIC-01` (`12`, `11.76%`), `WIC-02` (`7`, `6.86%`), `DF-01` (`7`, `6.86%`), `WIF-01` (`5`, `4.90%`), `CR-01` (`5`, `4.90%`).
  - `insulation_rating` (2 categories): `medium` (`71`, `69.61%`), `high` (`31`, `30.39%`). *(Note: `'low'` has `0` rows in `Storage_Zones`).*
  - `has_backup_power` (2 categories): `1` (`64`, `62.75%`), `0` (`38`, `37.25%`).
- **`Vehicles` ($N=50$ vehicles):**
  - `vehicle_type` (3 categories): `van` (`20`, `40.00%`), `truck` (`20`, `40.00%`), `motorcycle` (`10`, `20.00%`).
  - `refrigeration_type` (3 categories): `active` (`20`, `40.00%`), `passive` (`20`, `40.00%`), `dry_ice` (`10`, `20.00%`).
  - `insulation_rating` (2 categories): `medium` (`30`, `60.00%`), `high` (`20`, `40.00%`).

### 2.4 Sensor Events & Excursion Flags (`Sensor_Events`, `Master_Observations`)
- **`Sensor_Events.event_type` ($N=183$ events, 7 categories):**
  - `thermal_breach`: `61` (`33.33%`)
  - `light_breach`: `24` (`13.11%`)
  - `timestamp_gap`: `23` (`12.57%`)
  - `mechanical_shock`: `22` (`12.02%`)
  - `spike_anomaly`: `21` (`11.48%`)
  - `sensor_flatline`: `16` (`8.74%`)
  - `humidity_breach`: `16` (`8.74%`)
- **`Sensor_Events.severity` ($N=183$ events, 4 categories):**
  - `critical`: `69` (`37.70%`) | `high`: `43` (`23.50%`) | `low`: `36` (`19.67%`) | `medium`: `35` (`19.13%`).
- **`Master_Observations` Boolean Excursion Flags ($N=10,000$):**
  - `humidity_excursion == True`: `912` (`9.12%`) | `False`: `9,088` (`90.88%`)
  - `temp_excursion == True`: `462` (`4.62%`) | `False`: `9,538` (`95.38%`)
  - `light_excursion == True`: `378` (`3.78%`) | `False`: `9,622` (`96.22%`)
  - `mechanical_excursion == True`: `217` (`2.17%`) | `False`: `9,783` (`97.83%`)
  - `in_excursion == True`: `912` (`9.12%`) | `False`: `9,088` (`90.88%`)

### 2.5 Analytical & Risk-Propagation Output Categories (`CPIS_Results`, `ERSL_Results`, `MKT_Results`, `BRPE_Results`, `BRPE_Synthetic_Evidence`)
- **`CPIS_Results.cpis_tier` & `recommendation` ($N=500$, 4 categories with exact 1:1 pairing):**
  - `intact` (`No action needed...`): `472` (`94.40%`)
  - `monitor` (`Document and observe...`): `17` (`3.40%` — rare `<5%`)
  - `assess` (`Contact manufacturer / quality review...`): `9` (`1.80%` — rare `<5%`)
  - `compromised` (`Quarantine: batch compromised...`): `2` (`0.40%` — rare `<5%`)
- **`ERSL_Results` Boolean Flags ($N=500$):**
  - `is_expired_by_calendar`: `False` (`500/500`, `100%` constant)
  - `is_compromised_to_zero`: `False` (`500/500`, `100%` constant)
- **`MKT_Results.mkt_status` ($N=500$, 2 categories):**
  - `VALID`: `250` (`50.00%`) | `INSUFFICIENT_DATA`: `250` (`50.00%`)
- **`BRPE_Results` ($N=6,448$):**
  - `propagation_status` (2 categories): `DIRECT_EXPOSURE` (`4,996`, `77.48%`), `PROPAGATED_EXPOSURE` (`1,452`, `22.52%`).
  - `relationship_type` / `rule_id` / `evidence_status` (3 categories, 1:1:1 paired):
    - `direct` / `BRPE-DIR-01` / `SIMULATED_DIRECT_SCENARIO`: `4,996` (`77.4814%`)
    - `co_located` / `BRPE-COL-02` / `SIMULATED_COLOCATION_EVIDENCE`: `819` (`12.7016%`)
    - `split_child` / `BRPE-SPL-03` / `SIMULATED_LINEAGE_SCENARIO`: `633` (`9.8170%`)
  - `risk_tier` / `recommended_action` (4 categories, 1:1 paired):
    - `possible` / `monitor`: `4,901` (`76.0081%`)
    - `none` / `release`: `1,397` (`21.6656%`)
    - `probable` / `assess`: `126` (`1.9541%` — rare `<5%`)
    - `confirmed` / `quarantine`: `24` (`0.3722%` — rare `<5%`)
  - `rule_version`: `'2.0.0-PROTOTYPE'` (`6,448 / 6,448`, `100%` constant).
- **`BRPE_Synthetic_Evidence` ($N=1,638$):**
  - `batch_role`: `origin` (`819`, `50.00%`), `assessed` (`819`, `50.00%`).
  - `evidence_basis` & `scenario_note`: both constant (`1,638 / 1,638`, `100%`).

---

## 3. Naming & Spelling Consistency Observations

- **No typographical or case-variant duplicates** (such as `'Active'` vs. `'active'`) were observed within any individual categorical column.
- **Cross-Document / Metadata Naming Variations Observed (Not Modified):**
  - `Data_Dictionary.Data_Type` uses both `'str'` (`76` rows) and `'string'` (`10` rows), both `'int64'` (`50` rows) and `'integer'` (`5` rows), and both `'float64'` (`41` rows) and `'float'` (`1` row) to refer to equivalent data types.
  - `BRPE_Results.risk_tier` uses `'none'`, `'possible'`, `'probable'`, `'confirmed'`, whereas `CPIS_Results.cpis_tier` uses `'intact'`, `'monitor'`, `'assess'`, `'compromised'`.

