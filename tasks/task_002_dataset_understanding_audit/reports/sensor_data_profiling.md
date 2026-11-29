# FROSTGUARD V3 — Sensor Data Profiling Report (`TASK-002` Prompt 2A)

- **Task ID:** `TASK-002` (Phase: Prompt 2A — Detailed Statistical Profiling)
- **Generated CSV Tables:**
  - [09_sensor_observations_profile.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/09_sensor_observations_profile.csv)
  - [09b_sensor_by_device_location.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/09b_sensor_by_device_location.csv)
  - [09c_sensor_by_product.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/09c_sensor_by_product.csv)
- **Visualization:** [fig03_sensor_measurements_distributions.svg](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/figures/fig03_sensor_measurements_distributions.svg)

---

## 1. Sensor Telemetry Overview (`Master_Observations`, $N = 10,000$)

The `Master_Observations` worksheet contains `10,000` timestamped multi-sensor readings across cuatro physical telemetry channels (`temperature_c`, `humidity_pct`, `light_lux`, `shock_g`) plus `age_days` and batch-level summary metrics (`mkt_celsius`, `cpis_current`, `ersl_days`).

### 1.1 Batch Observation Density & First-to-Last Timestamp Span (250 Observed vs. 250 Unobserved Batches)
- **Total Batches in `Batches`:** `500` batches (`450` root batches of ID length 21 + `50` split child batches of ID length 31).
- **Batches with Observations in `Master_Observations`:** Exactly **`250` batches (`50.00%`)**, all of which are **root batches** (`0` split child batches have sensor observations).
- **Observations & Intervals per Observed Batch:** Constant **`40` observations per batch** (`min = 40`, `median = 40`, `max = 40`, `std = 0`), producing **`39` consecutive inter-reading intervals** per batch (`250 × 39 = 9,750` intervals total). Every consecutive interval equals **exactly `3.0` hours** (`9,750 / 9,750` intervals).
- **First-to-Last Timestamp Elapsed Span (`117.0` Hours) vs. `MKT_Results.duration_hours` (`120` Hours):**
  - Across all `250` observed batches, the actual first-to-last elapsed timestamp span (`max(timestamp) - min(timestamp)`) is **exactly `117.0` hours** ($39\text{ intervals} \times 3.0\text{ hours} = 117.0\text{ hours}$, from `00:00:00` on the batch's first observed calendar day [`age_days = 2`] to `21:00:00` on its fifth observed calendar day [`age_days = 6`], with `8` readings per day $\times 5$ calendar days $= 40$ readings).
  - By contrast, `MKT_Results.duration_hours` records **`120` hours** for all `250` `VALID` batches (corresponding to $40\text{ readings} \times 3.0\text{ hours/slot} = 120\text{ hours}$, or `5 × 24` hours). Because neither `Data_Dictionary` nor `Methodology_Notes` specifies whether `duration_hours = 120` is defined as $N_{\text{readings}} \times 3\text{ h}$ (`120` h) rather than the point-to-point timestamp difference (`117.0` h), this distinction is documented as a **preliminary observation** for **Prompt 2B**.
- **Batches with Zero Observations:** Exactly **`250` batches (`50.00%`)**, comprising `200` root batches and all `50` split child batches. These 250 unobserved batches correspond 1-to-1 to the `250` `INSUFFICIENT_DATA` rows in `MKT_Results`.

---

## 2. Statistical Distribution of Sensor Signals ($N = 10,000$)

| Signal Column | Unit | Distinct | Granularity (Decimals) | Min | P01 | P05 | Q25 | Median | Mean | Q75 | P95 | P99 | Max | Std | IQR | Skewness | Mode (Count) |
| :--- | :---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `temperature_c` | `°C` | 720 | 2 (`0.01`) | -18.50 | -18.15 | -16.71 | 4.43 | 4.99 | 4.1250 | 5.54 | 5.99 | 15.47 | 16.99 | 5.6039 | 1.11 | -2.9805 | `4.21` (62) |
| `humidity_pct` | `%` | 383 | 1 (`0.1`) | 35.00 | 35.20 | 35.90 | 39.60 | 43.90 | 44.6516 | 48.30 | 51.90 | 73.10 | 84.90 | 7.0950 | 8.70 | 1.7160 | `41.4` (82) |
| `light_lux` | `lux` | 624 | 1 (`0.1`) | 0.00 | 0.20 | 1.10 | 5.30 | 10.70 | 19.7798 | 15.80 | 19.90 | 316.63 | 398.80 | 49.4013 | 10.50 | 5.3875 | `14.5` (73) |
| `shock_g` | `g` | 695 | 3 (`0.001`) | 0.020 | 0.023 | 0.034 | 0.092 | 0.165 | 0.2389 | 0.238 | 0.298 | 2.832 | 3.493 | 0.4265 | 0.146 | 5.3539 | `0.084` (52) |
| `age_days` | `days` | 5 | 0 (`int`) | 2 | 2 | 2 | 3 | 4 | 4.0000 | 5 | 6 | 6 | 6 | 1.4143 | 2 | 0.0000 | `2..6` (2000 ea) |

### Physical Interpretation of Signal Distributions
1. **Temperature (`temperature_c`) — Two Distinct Storage Regimes + Excursion Tail:**
   - **Freezer Regime (`product_id = 2`, `bOPV Oral Polio Vaccine`, limits `[-20°C, -15°C]`):** `560` readings (`5.60%`, across `14` batches) lie strictly between **`-18.50°C` and `-16.51°C`** (`mean = -17.5093°C`, `median = -17.540°C`, `std = 0.5948°C`, `0` temperature excursions).
   - **Standard Refrigerated Regime (15 Products, limits `[2°C, 8°C]`):** `9,440` readings (`94.40%`, across `236` batches) lie between **`4.00°C` and `16.99°C`**. Normal baseline readings cluster tightly in `[4.00°C, 6.00°C]`, while `462` excursion readings (`4.62%` of total dataset) form an upper tail reaching `16.99°C`.
2. **Relative Humidity (`humidity_pct`):**
   - Baseline readings cluster between `35.0%` and `52.0%` (`Q25 = 39.6%`, `median = 43.9%`, `Q75 = 48.3%`), with a right-skewed excursion tail (`skewness = 1.7160`, `912` excursion readings) extending up to `84.9%`.
3. **Light Exposure (`light_lux`):**
   - Strongly right-skewed (`skewness = 5.3875`): `95%` of readings lie below `19.9 lux` (`median = 10.7 lux`, dark enclosed cold storage), while `378` door-opening/exposure excursion readings spike up to `398.8 lux` (`P99 = 316.63 lux`).
4. **Mechanical Shock (`shock_g`):**
   - Strongly right-skewed (`skewness = 5.3539`): `95%` of readings lie below `0.298 g` (`median = 0.165 g`, ambient compressor/handling vibration), while `217` shock excursion readings spike up to `3.493 g` (`P99 = 2.832 g`).

---

## 3. Sensor Observations by Device, Facility & Storage Zone (12 Devices)

Full CSV table: [09b_sensor_by_device_location.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/09b_sensor_by_device_location.csv)

Only **12 of the 50 facilities** (and **12 of the 102 storage zones**) appear in `Master_Observations`, with a strict **1-to-1-to-1 mapping** between `device_id`, `location_id`, and `zone_id` (`DEV-TEL-{location_id:02d}`):

| `device_id` | `location_id` | `zone_id` | Facility Name | Type | State | Readings | Batches | Products | Temp Min (°C) | Temp Mean (°C) | Temp Max (°C) | Hum Mean (%) | Light Mean (lux) | Shock Mean (g) | `in_excursion` Rows (%) |
| :--- | :---: | :---: | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `DEV-TEL-04` | 4 | 10 | Sanofi Bio-Park Verna | manufacturer | Goa | 1,360 | 34 | 13 | -18.47 | 4.828 | 16.77 | 44.91 | 22.87 | 0.254 | 164 (12.06%) |
| `DEV-TEL-09` | 9 | 25 | GMSD Chennai Central | hub | Tamil Nadu | 1,160 | 29 | 14 | -18.45 | 4.726 | 16.94 | 45.28 | 21.40 | 0.260 | 118 (10.17%) |
| `DEV-TEL-07` | 7 | 19 | GMSD Mumbai Depot | hub | Maharashtra | 960 | 24 | 15 | -18.48 | 3.296 | 16.61 | 43.79 | 14.32 | 0.198 | 73 (7.60%) |
| `DEV-TEL-08` | 8 | 22 | GMSD Kolkata Central | hub | West Bengal | 920 | 23 | 13 | -18.48 | 4.509 | 16.80 | 45.03 | 24.14 | 0.267 | 80 (8.70%) |
| `DEV-TEL-02` | 2 | 4 | Bharat Biotech Genome Valley | manufacturer | Telangana | 880 | 22 | 12 | -18.47 | 3.280 | 16.97 | 44.31 | 17.99 | 0.223 | 86 (9.77%) |
| `DEV-TEL-01` | 1 | 1 | SII Hadapsar Plant | manufacturer | Maharashtra | 800 | 20 | 11 | 4.01 | 5.672 | 16.94 | 45.72 | 25.23 | 0.304 | 90 (11.25%) |
| `DEV-TEL-13` | 13 | 37 | Karnataka State Vaccine Depot | warehouse | Karnataka | 760 | 19 | 12 | -18.50 | 4.339 | 16.81 | 45.01 | 21.03 | 0.260 | 75 (9.87%) |
| `DEV-TEL-15` | 15 | 41 | Tamil Nadu State Drug Depot | warehouse | Tamil Nadu | 720 | 18 | 10 | -18.39 | 3.780 | 6.00 | 43.59 | 10.14 | 0.161 | 29 (4.03%) |
| `DEV-TEL-03` | 3 | 7 | Biological E Gaganpahad Plant | manufacturer | Telangana | 680 | 17 | 9 | -18.49 | 2.758 | 16.39 | 44.81 | 21.26 | 0.235 | 61 (8.97%) |
| `DEV-TEL-06` | 6 | 16 | GMSD New Delhi Depot | hub | Delhi | 640 | 16 | 12 | -18.48 | 2.451 | 16.65 | 44.31 | 18.68 | 0.216 | 42 (6.56%) |
| `DEV-TEL-14` | 14 | 39 | Maharashtra State Vaccine Store | warehouse | Maharashtra | 640 | 16 | 9 | -18.48 | 3.832 | 16.99 | 44.52 | 16.78 | 0.227 | 62 (9.69%) |
| `DEV-TEL-05` | 5 | 13 | Biocon Biologics Park | manufacturer | Karnataka | 480 | 12 | 9 | 4.00 | 5.312 | 16.81 | 43.71 | 19.71 | 0.231 | 32 (6.67%) |

---

## 4. Sensor Observations by Product (All 16 Products)

Full CSV table: [09c_sensor_by_product.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/09c_sensor_by_product.csv)

| `product_id` | Product Name | Type | Limits (°C) | Readings | Observed Batches | Temp Min | Temp Mean | Temp Med | Temp Max | Temp Exc | Hum Exc | Light Exc | Mech Exc | `in_excursion` |
| :---: | :--- | :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | BCG Vaccine (Freeze-Dried) | vaccine | `[2, 8]` | 640 | 16 | 4.00 | 5.130 | 5.000 | 16.26 | 11 | 88 | 11 | 5 | 88 |
| 2 | bOPV (Oral Polio Vaccine) | vaccine | `[-20, -15]` | 560 | 14 | -18.50 | -17.509 | -17.540 | -16.51 | 0 | 64 | 0 | 0 | 64 |
| 3 | Hepatitis B Vaccine | vaccine | `[2, 8]` | 520 | 13 | 4.00 | 5.174 | 5.030 | 16.66 | 11 | 11 | 6 | 5 | 11 |
| 4 | Pentavalent Vaccine (DTP-HepB-Hib) | vaccine | `[2, 8]` | 680 | 17 | 4.00 | 5.174 | 5.060 | 16.50 | 11 | 11 | 9 | 6 | 11 |
| 5 | Measles-Rubella (MR) Vaccine | vaccine | `[2, 8]` | 640 | 16 | 4.00 | 5.691 | 5.130 | 16.81 | 55 | 119 | 55 | 25 | 119 |
| 6 | Rotavirus Vaccine (Rotasiil) | vaccine | `[2, 8]` | 400 | 10 | 4.00 | 5.479 | 5.030 | 16.94 | 22 | 22 | 14 | 10 | 22 |
| 7 | Rabies Vaccine (Rabivax-S) | vaccine | `[2, 8]` | 440 | 11 | 4.00 | 5.371 | 5.000 | 16.97 | 22 | 22 | 20 | 7 | 22 |
| 8 | Typhoid Conjugate Vaccine (Typbar) | vaccine | `[2, 8]` | 840 | 21 | 4.01 | 5.221 | 5.015 | 16.14 | 22 | 22 | 17 | 7 | 22 |
| 9 | Covaxin (BBV152) | vaccine | `[2, 8]` | 720 | 18 | 4.00 | 5.398 | 5.055 | 16.81 | 33 | 105 | 29 | 17 | 105 |
| 10 | Covishield (ChAdOx1-nCoV-19) | vaccine | `[2, 8]` | 1,000 | 25 | 4.00 | 5.458 | 5.055 | 16.77 | 55 | 165 | 45 | 28 | 165 |
| 11 | Corbevax (Protein Subunit) | vaccine | `[2, 8]` | 680 | 17 | 4.00 | 5.982 | 5.140 | 16.89 | 77 | 77 | 54 | 36 | 77 |
| 12 | Human Insulin Regular (Insugen-R) | biologic | `[2, 8]` | 320 | 8 | 4.01 | 5.522 | 5.115 | 15.86 | 22 | 22 | 20 | 14 | 22 |
| 13 | Insulin Glargine (Basalog) | biologic | `[2, 8]` | 600 | 15 | 4.01 | 5.728 | 5.050 | 16.99 | 55 | 55 | 46 | 28 | 55 |
| 14 | Oxytocin Injection | medicine | `[2, 8]` | 640 | 16 | 4.00 | 5.149 | 5.010 | 15.97 | 11 | 11 | 11 | 3 | 11 |
| 15 | Tetanus Toxoid (TT) | vaccine | `[2, 8]` | 760 | 19 | 4.01 | 5.362 | 5.020 | 16.52 | 33 | 33 | 24 | 15 | 33 |
| 16 | Japanese Encephalitis (JENVAC) | vaccine | `[2, 8]` | 560 | 14 | 4.01 | 5.345 | 5.010 | 16.94 | 22 | 85 | 17 | 11 | 85 |
| **Total** | **16 Products** | **3 Types** | **2 Regimes** | **10,000** | **250** | **-18.50** | **4.125** | **4.990** | **16.99** | **462** | **912** | **378** | **217** | **912** |

