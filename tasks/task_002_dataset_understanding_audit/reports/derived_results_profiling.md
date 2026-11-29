# FROSTGUARD V3 — Derived-Result Descriptive Profiling Report (`TASK-002` Prompt 2A)

- **Task ID:** `TASK-002` (Phase: Prompt 2A — Detailed Statistical Profiling)
- **Generated CSV Table:** [10_derived_results_profile.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/10_derived_results_profile.csv)
- **Visualizations:**
  - [fig04_cpis_and_stress_components_profile.svg](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/figures/fig04_cpis_and_stress_components_profile.svg)
  - [fig05_ersl_and_mkt_distributions.svg](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/figures/fig05_ersl_and_mkt_distributions.svg)
  - [fig06_brpe_scenarios_and_depth_distribution.svg](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/figures/fig06_brpe_scenarios_and_depth_distribution.svg)

*(Note: Per Prompt 2A scope rules, this report provides a **descriptive statistical profile** of the four derived result worksheets. Independent mathematical re-verification of CPIS, ERSL, MKT, and BRPE overlap equations belongs strictly to **Prompt 2B**).*

---

## 1. `CPIS_Results` Descriptive Profile ($N = 500$ Rows $\times 14$ Columns)

- **Granularity & Missingness:** `500` rows (`1` per batch in `Batches`, `cpis_id` `1..500`). `13/14` columns are 100% populated; only `triggered_by_event` contains nulls (`420` nulls [`84.0%`], `80` non-null [`16.0%`] referencing 80 distinct `Sensor_Events.event_id` values in `[3, 183]`).
- **Component Stress Index Distributions (Range `[0.0, 1.0]`):**
  - `thermal_stress` (`4` distinct values: `0.0`, `0.3`, `0.75`, `1.0`): `0.0` on `461` batches (`92.2%`), positive on `39` batches (`7.8%`), `mean = 0.0441`, `std = 0.1733`, `skewness = 4.3863`.
  - `humidity_stress` (`3` distinct values: `0.0`, `0.5`, `1.0`): `0.0` on `485` batches (`97.0%`), positive on `15` batches (`3.0%`), `mean = 0.0230`, `std = 0.1379`, `skewness = 6.3063`.
  - `light_stress` (`3` distinct values: `0.0`, `0.5`, `1.0`): `0.0` on `481` batches (`96.2%`), positive on `19` batches (`3.8%`), `mean = 0.0290`, `std = 0.1540`, `skewness = 5.5585`.
  - `mechanical_stress` (`4` distinct values: `0.0`, `0.4`, `0.8`, `1.0`): `0.0` on `479` batches (`95.8%`), positive on `21` batches (`4.2%`), `mean = 0.0354`, `std = 0.1721`, `skewness = 4.7707`.
  - `age_stress` (`71` distinct values in `[0.0200, 0.93287]`): baseline `0.0200` on `420` un-breached batches (`84.0%`), elevated (`> 0.02`) on `80` event-affected batches (`16.0%`), `mean = 0.0675`, `std = 0.1322`, `skewness = 3.3257`.
- **Composite Score (`cpis_value`) Distribution:**
  - `78` distinct values, `min = 0.0773`, `P05 = 0.6775`, `Q25 = 0.9960`, `median = 0.9970`, `mean = 0.9587`, `Q75 = 0.9970`, `P95 = 0.9980`, `max = 0.9980`, `std = 0.1224`, `skewness = -4.0346`.
  - Dominant mode: `0.9970` (`320` batches, `64.0%` — corresponding to baseline batches whose `age_weight = 0.15` and `age_stress = 0.02`, giving $1 - 0.15 \times 0.02 = 0.9970$).
- **Tier (`cpis_tier`) & Recommendation (`recommendation`) Frequencies:**
  - `intact`: `472` (`94.40%`)
  - `monitor`: `17` (`3.40%`)
  - `assess`: `9` (`1.80%`)
  - `compromised`: `2` (`0.40%`)
- **High-Cardinality Fields:** `cpis_id` (`500` unique), `batch_id` (`500` unique), `computed_at` (`500` unique microsecond UTC timestamps on `2026-11-02T15:48:52...+00:00`).

---

## 2. `ERSL_Results` Descriptive Profile ($N = 500$ Rows $\times 9$ Columns)

- **Granularity & Missingness:** `500` rows (`1` per batch in `Batches`), `0` missing values across all 9 columns (`100%` complete).
- **Constant Columns (`3` columns):**
  - `assessment_date`: `'2024-06-30'` (`500/500`, `100%`)
  - `is_expired_by_calendar`: `False` (`500/500`, `100%`)
  - `is_compromised_to_zero`: `False` (`500/500`, `100%`)
- **Numerical Output Distributions:**
  - `original_remaining_days` (`237` distinct values): `min = 93` days, `Q25 = 555.75` days, `median = 604.0` days, `mean = 585.622` days, `Q75 = 652.25` days, `max = 1,032` days, `std = 247.1437` days, `skewness = -0.1092`.
  - `incident_count` (`5` distinct integer values `{0, 1, 2, 3, 4}`): `0` on `420` batches (`84.0%`), `1..4` on `80` batches (`16.0%`; `mean = 0.3660`, `std = 0.9412`).
  - `penalty_days` (`23` distinct integer values in `[0, 96]`): `0` on `420` batches (`84.0%`), positive (`6..96` days) on `80` batches (`16.0%`; `mean = 4.9800` days, `std = 13.9128` days, `skewness = 3.1630`).
  - `ersl_days` (`264` distinct integer values): `min = 58` days, `Q25 = 549.75` days, `median = 598.50` days, `mean = 580.642` days, `Q75 = 649.25` days, `max = 1,032` days, `std = 248.1433` days, `skewness = -0.1152`.

---

## 3. `MKT_Results` Descriptive Profile ($N = 500$ Rows $\times 10$ Columns)

- **Granularity & Conditional Missingness:** `500` rows (`1` per batch in `Batches`). Partitioned into two equal halves by `mkt_status`:
  1. **`mkt_status == 'VALID'` (`250` rows, `50.00%`):** `reading_count = 40`, `duration_hours = 120`, and `0` nulls in `mkt_celsius`, `mkt_kelvin`, `arithmetic_mean_c` (corresponding 1-to-1 to the 250 batches in `Master_Observations`).
  2. **`mkt_status == 'INSUFFICIENT_DATA'` (`250` rows, `50.00%`):** `reading_count = 0`, `duration_hours = 0`, and `100%` nulls (`250/250`) in `mkt_celsius`, `mkt_kelvin`, `arithmetic_mean_c`.
- **Reconciliation of `MKT_Results.duration_hours = 120` vs. Sensor Timestamp Span (`117.0` Hours):**
  - **Direct Workbook Evidence:** In `Master_Observations`, each of the `250` observed batches has `40` readings separated by `39` intervals of `3.0` hours (`00:00:00` on day 1 of monitoring to `21:00:00` on day 5), giving an actual **first-to-last timestamp elapsed span of `117.0` hours** ($39 \times 3.0\text{ h} = 117.0\text{ h}$). In `MKT_Results`, however, `duration_hours` is recorded as **`120`** for all `250` `VALID` batches.
  - **Documented Metadata Evidence:**
    - `Data_Dictionary` (Row 149): Documents `MKT_Results.duration_hours` with the generic template description `"Duration hours in MKT_Results entity"`, `Data_Type = float64`, `Unit = hours`, `Valid_Range = [0.0, 120.0]`, and **`Formula = NaN`**.
    - `Methodology_Notes` (Row 6): States `"Arrhenius-based prototype calculation using configured activation-energy values and available time series"` without defining `duration_hours`.
    - `FROSTGUARD_brief_Technical_Summary_READABLE (1) (1).pdf` (Section 8, Page 6): Refers to *"40 readings over 120 hours"* and explicitly states: *"The exact internal handling of irregular timestamps, interval defaults, missing samples and minimum sample criteria must be verified in the calculation code before documenting those implementation details."*
  - **Distinction & Limitation (Deferred to Prompt 2B):** A value of `120` hours corresponds arithmetically to $40\text{ readings} \times 3.0\text{ hours per reading slot}$ (or 5 full 24-hour calendar days of 8 three-hour slots/day), whereas `117.0` hours is the point-to-point elapsed difference between the first and 40th timestamps ($39 \times 3.0\text{ h}$). Because the workbook documentation does not state the formal formula for `duration_hours` or whether the Arrhenius MKT calculation weights all `40` readings equally ($\Delta t_i = 3\text{ h}$ per reading) versus `39` intervals, this distinction is documented here as a **preliminary observation** without assuming a calculation rule or modifying the dataset. Full mathematical validation of `MKT_Results` remains deferred to **Prompt 2B**.
- **Temperature Distributions Across the `250` `VALID` Batches:**
  - `mkt_celsius` (`206` distinct values): `min = -17.584°C`, `Q25 = 4.9525°C`, `median = 5.0380°C`, `mean = 4.3184°C`, `Q75 = 5.1418°C`, `max = 9.2360°C`, `std = 5.4655°C`, `skewness = -3.5250`.
    - *Freezer subset (`bOPV`, $N=14$ batches):* `[-17.584°C, -17.349°C]`, `median = -17.4845°C`.
    - *Refrigerated subset (15 products, $N=236$ batches):* `[4.851°C, 9.236°C]`, `median = 5.0445°C`, `mean = 5.6119°C`.
  - `mkt_kelvin` (`206` distinct values): `min = 255.566 K`, `median = 278.188 K`, `mean = 277.4684 K`, `max = 282.386 K`, `std = 5.4655 K`.
  - `arithmetic_mean_c` (`209` distinct values): `min = -17.607°C`, `Q25 = 4.9350°C`, `median = 5.0185°C`, `mean = 4.1249°C`, `Q75 = 5.1228°C`, `max = 7.8420°C`, `std = 5.3503°C`.
  - `activation_energy_dh` ($N=500$, `15` distinct values): `[72,000, 92,000]` J/mol, `median = 83,000`, `mean = 81,829.78`, `std = 4,985.52`.

---

## 4. `BRPE_Results` Descriptive Profile ($N = 6,448$ Rows $\times 26$ Columns)

- **Granularity & Missingness:** `6,448` rows (`assessment_id` `1..6448` at Column 26), spanning `183` distinct `source_event_id` values, `461` distinct `origin_batch_id` values, and all `500` `assessed_batch_id` values. Three columns contain conditional nulls:
  - `parent_batch_id`: `5,788` nulls (`89.76%`), `660` non-null (`10.24%`: all `633` `split_child` rows + `27` `direct`/`co_located` rows involving a split child batch).
  - `shipment_id`: `4,960` nulls (`76.92%`), `1,488` non-null (`23.08%`, spanning `461` distinct shipments in `[3, 1000]`).
  - `exposure_overlap_min`: `633` nulls (`9.82%` — all `633` `split_child` rows), `5,815` non-null (`90.18%` — all `4,996` `direct` + `819` `co_located` rows).
- **Scenario & Rule Distributions (Exact 1:1:1 Alignment):**
  - `direct` / `BRPE-DIR-01` / `SIMULATED_DIRECT_SCENARIO` (`DIRECT_EXPOSURE`, `depth = 0`): `4,996` rows (`77.4814%`)
  - `co_located` / `BRPE-COL-02` / `SIMULATED_COLOCATION_EVIDENCE` (`PROPAGATED_EXPOSURE`, `depth` `1` or `2`): `819` rows (`12.7016%`)
  - `split_child` / `BRPE-SPL-03` / `SIMULATED_LINEAGE_SCENARIO` (`PROPAGATED_EXPOSURE`, `depth` `1` or `2`): `633` rows (`9.8170%`)
- **Propagation Depth (`propagation_depth` and identical `path_length`):**
  - `0`: `4,996` rows (`77.4814%`) | `1`: `1,333` rows (`20.6731%`) | `2`: `119` rows (`1.8455%`).
- **Risk Tier (`risk_tier`) & Recommended Action (`recommended_action`) (Exact 1:1 Alignment):**
  - `possible` → `monitor`: `4,901` (`76.0081%`)
  - `none` → `release`: `1,397` (`21.6656%`)
  - `probable` → `assess`: `126` (`1.9541%`)
  - `confirmed` → `quarantine`: `24` (`0.3722%`)
- **Numerical Outputs in `BRPE_Results`:**
  - `exposure_overlap_min` ($N=5,815$): `min = 17.0` min, `Q25 = 66.0` min, `median = 167.0` min, `mean = 250.0272` min, `Q75 = 416.0` min, `max = 712.0` min, `std = 215.0932` min, `skewness = 0.7418`.
  - `cpis_at_assessment` ($N=6,448$): `78` distinct values in `[0.0773, 0.9980]`, `median = 0.9970`, `mean = 0.9559`, `std = 0.1247`.
- **High-Cardinality & Constant Fields:**
  - High-cardinality: `assessment_id` (`6,448` unique), `propagation_path` (`6,448` unique graph-traversal strings), `assessed_at` (`6,448` unique UTC timestamps), `explanation` (`5,865` distinct narrative strings).
  - Constant: `rule_version` (`'2.0.0-PROTOTYPE'`, `6,448/6,448`).

