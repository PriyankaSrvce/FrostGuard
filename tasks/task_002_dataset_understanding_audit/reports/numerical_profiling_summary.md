# FROSTGUARD V3 — Numerical Profiling Summary Report (`TASK-002` Prompt 2A)

- **Task ID:** `TASK-002` (Phase: Prompt 2A — Detailed Statistical Profiling)
- **Generated CSV Table:** [05_numerical_profile.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/05_numerical_profile.csv)
- **Visualizations:**
  - [fig03_sensor_measurements_distributions.svg](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/figures/fig03_sensor_measurements_distributions.svg)
  - [fig04_cpis_and_stress_components_profile.svg](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/figures/fig04_cpis_and_stress_components_profile.svg)
  - [fig05_ersl_and_mkt_distributions.svg](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/figures/fig05_ersl_and_mkt_distributions.svg)

---

## 1. Selection & Treatment of Numerical Columns

Out of 83 numeric-typed (`int64`/`float64`) columns in the workbook:
- **`40` columns** represent genuine **quantitative measurements, calculated analytical metrics, physical capacities/quantities, geographic coordinates, or numerical configuration parameters**. Full parametric and non-parametric distributions are profiled below.
- **`43` columns** represent **surrogate integer identifiers (`observation_id`, `product_id`, `location_id`, `zone_id`, `vehicle_id`, `shipment_id`, `event_id`, `cpis_id`, `assessment_id`), foreign-key integer references, binary `0/1` indicator flags (`has_backup_power`), postal pincodes (`Facilities.pincode`), phone numbers (`Vehicles.contact_phone`), or 100%-null float placeholders (`parent_batch_id`, `deleted_at`)**. Consistent with Section 5.2 and Section 7 instructions (*"Do not blindly calculate statistics for unsuitable columns. Do not interpret identifier columns as measurements"*), those 43 columns are profiled in the Identifier and Categorical profiles rather than distorted with meaningless averages.

---

## 2. Complete Statistical Summary of All 40 Quantitative Columns

| Worksheet | Column Name | Non-Null | Distinct | Min | P05 | Q25 | Median | Mean | Q75 | P95 | Max | Std | IQR | Skewness |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Master_Observations` | `age_days` | 10,000 | 5 | 2.00 | 2.00 | 3.00 | 4.00 | 4.0000 | 5.00 | 6.00 | 6.00 | 1.4143 | 2.00 | 0.0000 |
| `Master_Observations` | `gps_lat` | 10,000 | 12 | 12.8392 | 12.8392 | 13.0827 | 17.3056 | 17.2731 | 18.9667 | 28.6358 | 28.6358 | 4.1862 | 5.8840 | 1.1338 |
| `Master_Observations` | `gps_lng` | 10,000 | 12 | 72.8258 | 72.8258 | 73.9318 | 77.5855 | 77.7268 | 80.2425 | 88.3697 | 88.3697 | 4.2569 | 6.3107 | 1.1316 |
| `Master_Observations` | `temperature_c` | 10,000 | 720 | -18.5000 | -16.7100 | 4.4300 | 4.9900 | 4.1250 | 5.5400 | 5.9900 | 16.9900 | 5.6039 | 1.1100 | -2.9805 |
| `Master_Observations` | `humidity_pct` | 10,000 | 383 | 35.0000 | 35.9000 | 39.6000 | 43.9000 | 44.6516 | 48.3000 | 51.9000 | 84.9000 | 7.0950 | 8.7000 | 1.7160 |
| `Master_Observations` | `light_lux` | 10,000 | 624 | 0.0000 | 1.1000 | 5.3000 | 10.7000 | 19.7798 | 15.8000 | 19.9000 | 398.8000 | 49.4013 | 10.5000 | 5.3875 |
| `Master_Observations` | `shock_g` | 10,000 | 695 | 0.0200 | 0.0340 | 0.0920 | 0.1650 | 0.2389 | 0.2380 | 0.2980 | 3.4930 | 0.4265 | 0.1460 | 5.3539 |
| `Master_Observations` | `temp_min_limit` | 10,000 | 2 | -20.00 | -20.00 | 2.00 | 2.00 | 0.7680 | 2.00 | 2.00 | 2.00 | 5.0585 | 0.00 | -3.8628 |
| `Master_Observations` | `temp_max_limit` | 10,000 | 2 | -15.00 | -15.00 | 8.00 | 8.00 | 6.7120 | 8.00 | 8.00 | 8.00 | 5.2885 | 0.00 | -3.8628 |
| `Master_Observations` | `mkt_celsius` | 10,000 | 206 | -17.5840 | -17.3940 | 4.9520 | 5.0380 | 4.3184 | 5.1420 | 8.4910 | 9.2360 | 5.4548 | 0.1900 | -3.5043 |
| `Master_Observations` | `cpis_current` | 10,000 | 42 | 0.2662 | 0.6211 | 0.9960 | 0.9970 | 0.9545 | 0.9970 | 0.9980 | 0.9980 | 0.1248 | 0.0010 | -3.3764 |
| `Master_Observations` | `ersl_days` | 10,000 | 174 | 80.00 | 134.00 | 535.00 | 598.00 | 569.9200 | 648.00 | 1002.00 | 1031.00 | 254.7958 | 113.00 | -0.1152 |
| `Products` | `nominal_shelf_days` | 16 | 4 | 270.00 | 341.25 | 730.00 | 730.00 | 724.0625 | 730.00 | 1095.00 | 1095.00 | 241.8210 | 0.00 | -0.1782 |
| `Products` | `temp_min_celsius` | 16 | 2 | -20.00 | -3.50 | 2.00 | 2.00 | 0.6250 | 2.00 | 2.00 | 2.00 | 5.5000 | 0.00 | -4.0000 |
| `Products` | `temp_max_celsius` | 16 | 2 | -15.00 | 2.25 | 8.00 | 8.00 | 6.5625 | 8.00 | 8.00 | 8.00 | 5.7500 | 0.00 | -4.0000 |
| `Products` | `humidity_max_pct` | 16 | 4 | 50.00 | 50.00 | 50.00 | 55.00 | 55.6250 | 60.00 | 61.25 | 65.00 | 5.1235 | 10.00 | 0.1461 |
| `Products` | `light_max_lux` | 16 | 5 | 50.00 | 50.00 | 80.00 | 100.00 | 101.8750 | 127.50 | 150.00 | 150.00 | 35.2550 | 47.50 | 0.0209 |
| `Products` | `vibration_max_g` | 16 | 2 | 2.00 | 2.00 | 2.00 | 2.00 | 2.0938 | 2.00 | 2.50 | 2.50 | 0.2016 | 0.00 | 1.7719 |
| `Products` | `mkt_activation_energy` | 16 | 15 | 72000.0 | 74250.0 | 78750.0 | 82500.0 | 81759.0 | 84250.0 | 89750.0 | 92000.0 | 5068.7240 | 5500.0 | -0.0320 |
| `CPIS_Weight_Config` | `thermal_weight` | 16 | 5 | 0.4000 | 0.4000 | 0.4375 | 0.4750 | 0.4750 | 0.5000 | 0.5625 | 0.6000 | 0.0606 | 0.0625 | 0.3861 |
| `CPIS_Weight_Config` | `humidity_weight` | 16 | 4 | 0.1000 | 0.1375 | 0.1500 | 0.2000 | 0.1812 | 0.2000 | 0.2125 | 0.2500 | 0.0359 | 0.0500 | -0.5001 |
| `CPIS_Weight_Config` | `light_weight` | 16 | 3 | 0.0500 | 0.0500 | 0.0500 | 0.0500 | 0.0656 | 0.0625 | 0.1125 | 0.1500 | 0.0301 | 0.0125 | 1.8900 |
| `CPIS_Weight_Config` | `mechanical_weight` | 16 | 3 | 0.0500 | 0.0875 | 0.1000 | 0.1500 | 0.1250 | 0.1500 | 0.1500 | 0.1500 | 0.0316 | 0.0500 | -0.9035 |
| `CPIS_Weight_Config` | `age_weight` | 16 | 3 | 0.1000 | 0.1375 | 0.1500 | 0.1500 | 0.1531 | 0.1500 | 0.2000 | 0.2000 | 0.0221 | 0.0000 | 0.3915 |
| `CPIS_Weight_Config` | `weight_sum` | 16 | 1 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.0000 |
| `Batches` | `quantity_initial` | 500 | 497 | 1149.0 | 3281.6 | 12060.2 | 24784.0 | 24831.2 | 36738.5 | 47004.2 | 49492.0 | 14294.3 | 24678.2 | 0.0110 |
| `Batches` | `quantity_current` | 500 | 498 | 1149.0 | 3236.4 | 11733.8 | 24706.5 | 24576.8 | 36153.5 | 46888.9 | 49492.0 | 14218.2 | 24419.8 | 0.0230 |
| `Batches` | `cpis_current` | 500 | 78 | 0.0773 | 0.6775 | 0.9960 | 0.9970 | 0.9587 | 0.9970 | 0.9980 | 0.9980 | 0.1224 | 0.0010 | -4.0346 |
| `Batches` | `ersl_days` | 500 | 264 | 58.00 | 142.85 | 549.75 | 598.50 | 580.6420 | 649.25 | 1004.05 | 1032.00 | 248.1433 | 99.50 | -0.1152 |
| `Facilities` | `gps_lat` | 50 | 50 | 8.5241 | 9.9482 | 12.9264 | 15.3614 | 16.6449 | 18.8551 | 26.8851 | 29.6857 | 5.1868 | 5.9287 | 0.8741 |
| `Facilities` | `gps_lng` | 50 | 50 | 72.6369 | 73.0468 | 75.6376 | 76.9290 | 77.3016 | 78.1800 | 85.5123 | 91.7478 | 3.4240 | 2.5424 | 2.2208 |
| `Storage_Zones` | `capacity_vials` | 102 | 7 | 5000.0 | 10000.0 | 40000.0 | 40000.0 | 87745.1 | 100000.0 | 300000.0 | 500000.0 | 107368.7 | 60000.0 | 2.8477 |
| `Vehicles` | `max_load_vials` | 50 | 3 | 2000.0 | 2000.0 | 15000.0 | 15000.0 | 26400.0 | 50000.0 | 50000.0 | 50000.0 | 20046.9 | 35000.0 | 0.2322 |
| `Sensor_Events` | `measured_value` | 183 | 17 | -14.0000 | 0.0000 | 9.0000 | 9.0000 | 59.8224 | 15.5000 | 400.0000 | 400.0000 | 119.2167 | 6.5000 | 2.1523 |
| `Sensor_Events` | `threshold_value` | 183 | 11 | -15.0000 | 0.0000 | 8.0000 | 8.0000 | 24.7350 | 8.0000 | 150.0000 | 150.0000 | 38.4339 | 0.0000 | 2.1181 |
| `Sensor_Events` | `breach_duration_min` | 183 | 153 | 17.00 | 26.10 | 67.00 | 156.00 | 242.9071 | 403.50 | 619.90 | 712.00 | 210.5480 | 336.50 | 0.8040 |
| `CPIS_Results` | `thermal_stress` | 500 | 4 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0441 | 0.0000 | 0.3000 | 1.0000 | 0.1733 | 0.0000 | 4.3863 |
| `CPIS_Results` | `humidity_stress` | 500 | 3 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0230 | 0.0000 | 0.0000 | 1.0000 | 0.1379 | 0.0000 | 6.3063 |
| `CPIS_Results` | `light_stress` | 500 | 3 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0290 | 0.0000 | 0.0000 | 1.0000 | 0.1540 | 0.0000 | 5.5585 |
| `CPIS_Results` | `mechanical_stress` | 500 | 4 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0354 | 0.0000 | 0.0000 | 1.0000 | 0.1721 | 0.0000 | 4.7707 |
| `CPIS_Results` | `age_stress` | 500 | 71 | 0.0200 | 0.0200 | 0.0200 | 0.0200 | 0.0675 | 0.0200 | 0.3547 | 0.9329 | 0.1322 | 0.0000 | 3.3257 |
| `CPIS_Results` | `cpis_value` | 500 | 78 | 0.0773 | 0.6775 | 0.9960 | 0.9970 | 0.9587 | 0.9970 | 0.9980 | 0.9980 | 0.1224 | 0.0010 | -4.0346 |
| `ERSL_Results` | `original_remaining_days` | 500 | 237 | 93.00 | 145.85 | 555.75 | 604.00 | 585.6220 | 652.25 | 1004.05 | 1032.00 | 247.1437 | 96.50 | -0.1092 |
| `ERSL_Results` | `penalty_days` | 500 | 23 | 0.00 | 0.00 | 0.00 | 0.00 | 4.9800 | 0.00 | 36.00 | 96.00 | 13.9128 | 0.00 | 3.1630 |
| `ERSL_Results` | `ersl_days` | 500 | 264 | 58.00 | 142.85 | 549.75 | 598.50 | 580.6420 | 649.25 | 1004.05 | 1032.00 | 248.1433 | 99.50 | -0.1152 |
| `ERSL_Results` | `incident_count` | 500 | 5 | 0.00 | 0.00 | 0.00 | 0.00 | 0.3660 | 0.00 | 3.00 | 4.00 | 0.9412 | 0.00 | 2.6285 |
| `MKT_Results` | `mkt_celsius` | 250 | 206 | -17.5840 | -17.3673 | 4.9525 | 5.0380 | 4.3184 | 5.1418 | 8.4773 | 9.2360 | 5.4655 | 0.1893 | -3.5250 |
| `MKT_Results` | `mkt_kelvin` | 250 | 206 | 255.5660 | 255.7827 | 278.1025 | 278.1880 | 277.4684 | 278.2918 | 281.6273 | 282.3860 | 5.4655 | 0.1893 | -3.5250 |
| `MKT_Results` | `reading_count` | 500 | 2 | 0.00 | 0.00 | 0.00 | 20.00 | 20.0000 | 40.00 | 40.00 | 40.00 | 20.0200 | 40.00 | 0.0000 |
| `MKT_Results` | `duration_hours` | 500 | 2 | 0.00 | 0.00 | 0.00 | 60.00 | 60.0000 | 120.00 | 120.00 | 120.00 | 60.0601 | 120.00 | 0.0000 |
| `MKT_Results` | `arithmetic_mean_c` | 250 | 209 | -17.6070 | -17.3924 | 4.9350 | 5.0185 | 4.1249 | 5.1228 | 7.3600 | 7.8420 | 5.3503 | 0.1878 | -3.7078 |
| `MKT_Results` | `activation_energy_dh` | 500 | 15 | 72000.0 | 75000.0 | 79000.0 | 83000.0 | 81829.8 | 85000.0 | 90000.0 | 92000.0 | 4985.5197 | 6000.0 | -0.1339 |
| `BRPE_Results` | `exposure_overlap_min` | 5,815 | 153 | 17.00 | 25.00 | 66.00 | 167.00 | 250.0272 | 416.00 | 620.00 | 712.00 | 215.0932 | 350.00 | 0.7418 |
| `BRPE_Results` | `path_length` | 6,448 | 3 | 0.00 | 0.00 | 0.00 | 0.00 | 0.2436 | 0.00 | 1.00 | 2.00 | 0.4703 | 0.00 | 1.7137 |
| `BRPE_Results` | `propagation_depth` | 6,448 | 3 | 0.00 | 0.00 | 0.00 | 0.00 | 0.2436 | 0.00 | 1.00 | 2.00 | 0.4703 | 0.00 | 1.7137 |
| `BRPE_Results` | `cpis_at_assessment` | 6,448 | 78 | 0.0773 | 0.6775 | 0.9960 | 0.9970 | 0.9559 | 0.9970 | 0.9980 | 0.9980 | 0.1247 | 0.0010 | -3.7998 |
| `Provenance_Report` | `Count` | 14 | 9 | 16.00 | 16.00 | 63.00 | 500.00 | 1535.9286 | 875.00 | 7691.20 | 10000.00 | 2951.9496 | 812.00 | 2.4466 |

*(Note: In [05_numerical_profile.csv](file:///Users/apple/Documents/5th%20sem%20el/DBMS_EL/tasks/task_002_dataset_understanding_audit/outputs/prompt_2a_statistical_profiling/05_numerical_profile.csv), all 57 non-ID numeric columns including the repeated/cached columns across sheets are stored for completeness; the table above displays all 57 rows).*

---

## 3. Deep-Dive Observations on Key Numerical Distributions

1. **Multi-Modal / Heterogeneous Units in `Sensor_Events.measured_value` and `threshold_value`:**
   - Across `183` rows in `Sensor_Events`, `measured_value` ranges from `-14.0` to `400.0` (`mean = 59.82`, `std = 119.22`, `median = 9.0`), and `threshold_value` ranges from `-15.0` to `150.0`.
   - **Why:** `Sensor_Events` stores multiple `event_type` categories in a single table (`thermal_breach` in `°C` [`-14.0..17.0`], `humidity_breach` in `%` [`72.0..85.0`], `light_breach` in `lux` [`250.0..400.0`], `mechanical_shock` in `g` [`3.2..3.5`], and `sensor_flatline`/`timestamp_gap` with `0.0` or temperature values). Therefore, `measured_value` and `threshold_value` must always be conditioned on `event_type` before interpreting magnitudes.
2. **Batch Quantities (`Batches.quantity_initial` vs. `quantity_current`):**
   - `quantity_initial` ($N=500$) is approximately uniformly distributed across `[1,149, 49,492]` vials (`mean = 24,831.16`, `median = 24,784.0`, `std = 14,294.27`, `skewness = 0.0110`).
   - `quantity_current` ($N=500$) has `mean = 24,576.81`, `median = 24,706.50`, `std = 14,218.19`.
3. **Storage Zone & Vehicle Capacities (`discrete stepped tiers`):**
   - `Storage_Zones.capacity_vials` ($N=102$) takes `7` discrete values: `5,000`, `10,000`, `25,000`, `40,000` (mode, `38` zones), `100,000`, `200,000`, and `500,000` vials.
   - `Vehicles.max_load_vials` ($N=50$) takes `3` discrete values mapped 1-to-1 to `vehicle_type`: `2,000` vials (`motorcycle`, `10` rows), `15,000` vials (`van`, `20` rows), and `50,000` vials (`truck`, `20` rows).
4. **Configuration Weights & Thresholds (`Products` & `CPIS_Weight_Config`):**
   - In `CPIS_Weight_Config` ($N=16$), `thermal_weight` dominates (`[0.40, 0.60]`, `mean = 0.4750`), followed by `humidity_weight` (`[0.10, 0.25]`, `mean = 0.1812`), `age_weight` (`[0.10, 0.20]`, `mean = 0.1531`), `mechanical_weight` (`[0.05, 0.15]`, `mean = 0.1250`), and `light_weight` (`[0.05, 0.15]`, `mean = 0.0656`). `weight_sum` is identically `1.0` (`std = 0.0`) across all 16 profiles.
   - In `Products` ($N=16$), `nominal_shelf_days` takes 4 discrete values: `270` days (`1` product), `365` days (`3` products), `730` days (`9` products — mode), and `1,095` days (`3` products).

