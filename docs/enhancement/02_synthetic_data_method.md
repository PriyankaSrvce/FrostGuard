# Synthetic data: source and method

## 1. Existing data (V3 workbook)
- Source file: `data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx`,
  SHA-256 `a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d`.
- Its provenance sheet labels observations `SYNTHETIC_INSPIRED`: synthetic, inspired by GoMask and Kaggle
  cold-chain datasets, not direct records.
- **Gap:** no exact dataset names or links, and no generation method, were found in the files read. This is still open; no real public cold-chain dataset has been used, so validation is against V3 only.

Profile computed 2026-12-13 from `data/raw/csv_exports/01_Master_Observations.csv`
(10,000 readings, 250 batches, median 40 per batch, 3-hour spacing in the sample inspected):

| Signal | Mean | SD | Min | Median | 95th pct | Max |
|---|---|---|---|---|---|---|
| Temperature °C | 4.12 | 5.60 | -18.5 | 4.99 | 5.99 | 16.99 |
| Humidity % | 44.65 | 7.09 | 35.0 | 43.9 | 51.9 | 84.9 |
| Light lux | 19.78 | 49.4 | 0 | 10.7 | 19.9 | 398.8 |
| Shock g | 0.24 | 0.43 | 0.02 | 0.165 | 0.298 | 3.493 |

Excursion flags: any 9.12%, temperature 4.62%. Temperature pools products with different storage ranges
(including frozen), so later analysis must be done per product.

## 2. Generator (built 2026-12-15; version 1.1.0 added benign dropouts and 0.1 °C logger resolution for Phase 2)
Code: `synthetic/generator.py`; parameters and their basis: `synthetic/params.py`, rendered in [06_generator_parameters.md](06_generator_parameters.md). Output: `data/generated/synthetic_trips_v1/` (not committed; recreate with `python -m synthetic.generator --seed 20261215`, checksums in its `manifest.json`). One trip per V3 shipment (1,000 trips, about 190,000 readings at 10-minute spacing), using the real product, vehicle and facility rows. Results: E1 and E2 in [04_experiment_log.md](04_experiment_log.md).

**Version 1.2.0 (2026-12-16, plan item B13b).** Adds `device_id` to every reading: the vehicle's one registered logger, `DEV-VLOG-<vehicle>` (`synthetic/devices.py`). The source data has no vehicle devices, so one logger per vehicle is an **assumption**. No random number is drawn for it, and a regeneration was checked against 1.1.0: every other column of all 190,346 readings and the whole `trips.csv` are identical. The 1.1.0 manifest is kept as `manifest_1.1.0.json`. Substitute-device attacks exist only in the live engine (`synthetic/live.py`, experiment E15), so the stored dataset and every earlier result are unchanged.

**What the first experiments changed in this plan.** E1 showed V3's normal readings are independent and uniform, so AR(1) behaviour cannot be fitted to it; the autocorrelation time (30 min) is an assumption bounded by the 3-hour V3 spacing. V3 shipment durations are unrelated to distance, so only the median speed is used. Scenario shares (40 % normal at design) are for training balance, and trips under 4 hours are always normal, so the normal share is 42 %.

### Original design table
| Behaviour | Model | Reason |
|---|---|---|
| Normal temperature | Mean-reverting autoregressive AR(1) around the product set point | Consecutive readings are correlated |
| Cooling failure / door open | Newton's law of warming towards ambient, then recovery | Physical heat transfer |
| Door openings, stops | Poisson arrivals | Occasional independent events |
| Shock | Low background with rare heavy-tailed spikes | Road travel |
| Humidity, light | Conditional on door/seal state | Physical dependence |
| GPS | Route interpolation plus Gaussian noise | Receiver error |
| Attacks | Scripted scenarios with start and end times | Gives ground-truth labels |

Each parameter needs a table entry: value, source or fitting method, and date.

## 3. Reference sources to obtain and verify before citing
- WHO guidance on time- and temperature-sensitive pharmaceutical products (TRS 961, Annex 9) and WHO PQS
- CDC Vaccine Storage and Handling Toolkit
- ICH Q1A(R2) stability testing; USP <1079> (mean kinetic temperature)
- A real public cold-chain sensor dataset (to be found; record link, licence and download date)
- Manufacturer storage ranges per product

## 4. Validation
Compare generated data with the reference, per product: mean, SD, percentiles, lag-1 autocorrelation,
excursion rate and duration, two-sample Kolmogorov–Smirnov statistic. Readings are autocorrelated, so
KS p-values are not reliable alone; report the statistic and plots. Record the random seed and generator
version with every dataset.

## 5. Limits to state
Labels come from the injected scenarios, not from thresholds, to avoid circular results. Results on
synthetic data show detection of the patterns we generated, not real-world performance.
