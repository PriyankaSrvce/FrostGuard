# Experiment log

Append one record per run using the template in [03_experiment_plan.md](03_experiment_plan.md). Do not edit earlier records.

Runs so far: E1, E2, E7, E8 (Phase 1, 2026-12-15). Scripts are in `experiments/`; raw results are JSON in `docs/enhancement/results/`.
Generator version 1.0.0, seeds 20261215 to 20261224 (10 seeds) unless stated. Git commit: none yet (work is uncommitted).


---
## E1 run 1 - profile of the current (V3) data per product - 2026-12-15
**Question.** What does the existing data look like, per product, so the generator can be fitted to it?
**Hypothesis (before running).** Readings are autocorrelated within a batch and excursions have varied lengths.
**Data.** 10,000 readings, 250 batches, 16 products, 3-hour spacing; 1,000 shipments; 50 facilities. Script `experiments/e1_profile.py`; results `results/E1_profile.json`.
**Results.**
- Hypothesis **rejected**. In the 208 batches with no excursion, readings are independent and uniform: 2-8 °C products lie in 4.0-6.0 °C (mean 4.998, SD 0.578, lag-1 autocorrelation -0.013, KS distance to uniform 0.011); bOPV lies in -18.5 to -16.5 °C (mean -17.509, SD 0.595). Humidity is uniform 35-52 %, light 0-20 lux, shock 0.02-0.30 g, all with autocorrelation near 0.
- The 42 excursion batches each contain exactly one excursion of exactly 11 consecutive readings (33 h), at 10-17 °C, light 90-300 lux, shock up to 3.5 g. Per-product autocorrelation in the table (0.5-0.8) is produced by these blocks, not by normal behaviour.
- 18 of 61 thermal breach events in the event table are below range (-2.5 °C median), all critical; they are freezing events, not heat.
- Shipment durations are whole hours (4-36) unrelated to distance: implied speed on great-circle distance has median 35.2 km/h but ranges 6.6-171 km/h (5th-95th percentile), which is not physical for the long ones.
- Normal 2-8 °C readings average the range midpoint (5 °C), so the set point is taken as the midpoint.
**Conclusion.** V3 cannot be used to fit autocorrelation, drift or excursion shape; the generator takes those from physical models and states them as assumptions. V3 is used for marginal levels (set point, spread, humidity, light, shock, excursion magnitudes) and median road speed.
**Limitations.** V3 is itself synthetic (`SYNTHETIC_INSPIRED`); no real reference dataset has been obtained yet. Per-product tables are small (8-25 batches).

---
## E2 run 1 - validation of generated data - 2026-12-15
**Question.** Are generated normal readings close enough to V3 normal readings, and which assumptions drive the results?
**Acceptance criteria (before running).** Per signal, KS distance below 0.15 and means within 5 % of V3 on the same 3-hour spacing, for readings with no door, road or attack effect; larger differences allowed only where the generator adds a physical effect V3 lacks, and then stated.
**Data.** 1,000 generated trips (about 190,000 readings) per seed, 10 seeds; normal trips subsampled every 18th reading to match V3's 3-hour spacing. Script `experiments/e2_validate.py`; results `results/E2_validation.json`. Parameters: [06_generator_parameters.md](06_generator_parameters.md).
**Results (mean over seeds; 95% CI on KS in brackets).**
| Group / signal | KS | Mean V3 / gen | SD V3 / gen | Max V3 / gen |
|---|---|---|---|---|
| 2-8 °C temperature | 0.064 (0.003) | 4.998 / 5.008 | 0.578 / 0.586 | 6.0 / 7.4 |
| bOPV temperature | 0.118 (0.006) | -17.509 / -17.482 | 0.595 / 0.580 | -16.51 / -14.8 |
| Humidity % | 0.022 (0.004) | 43.55 / 43.47 | 4.88 / 4.93 | 52 / 71 |
| Light lux | 0.023 (0.004) | 10.13 / 10.13 | 5.8 / 7.6 | 20 / 291 |
| Shock g | 0.073 (0.003) | 0.159 / 0.215 | 0.081 / 0.253 | 0.30 / 4.3 |
- All KS distances are below 0.15. Means of temperature and humidity are within 1 % of V3. Light and shock means and tails differ because the generator adds door openings and road bumps that V3's normal batches do not have (shock mean +35 %): an intended difference.
- KS is higher for temperature than for humidity because V3 is uniform and the generator is Gaussian around the same mean and SD.
- Lag-1 autocorrelation at 3 hours: generated -0.08, V3 -0.01. Both are indistinguishable from zero in the sense that matters (no usable memory at 3 hours). The more negative generated value is probably the small-sample bias of per-trip demeaning (about -1/n with roughly 9 readings per trip against 40 per V3 batch); this explanation was not tested separately.
**Sensitivity: share of cooling-failure trips whose true temperature leaves the product range** (5 seeds): baseline 0.33; ambient 25 / 35 / 40 °C -> 0.23 / 0.40 / 0.48; box time constant x0.5 / x2 -> 0.62 / 0.06; control time constant 15 / 60 min -> 0.33 / 0.35.
**Conclusion.** Marginal levels meet the criteria. Outcomes of equipment failure depend strongly on two assumptions, the insulation time constant and ambient temperature, and not on the control time constant. Any later result about breach prediction or warning time must be reported with these two varied, not at one setting.
**Limitations.** Validation is against V3 only, which is synthetic and has no temporal structure. Of 36 generator parameters, 27 are assumptions, 8 are fitted to V3 and 1 is sourced (the logging interval). It shows the generator is consistent with V3 and with its own physics, not that it matches real vehicles. A real public cold-chain dataset is still to be found.

---
## E7 run 1 - sensitivity of integrity tiers to weights and cut-offs - 2026-12-15
**Question.** How many batch decisions change if score weights or tier cut-offs differ? (No potency ground truth exists, so this is sensitivity, not validation.)
**Hypothesis.** Fewer than 5 % of batches change tier under small weight perturbations.
**Method.** Part A: 500 stored V3 CPIS stress vectors with their weights; weights redrawn from a Dirichlet around the current weights (concentration 20, 50, 100, 200; 200 draws x 10 seeds), equal weights, and all three cut-offs shifted by +-0.05 and +-0.10. Part B: stress accumulated along the 1,000 generated trips with the production rule `update_stress`. Script `experiments/e7_weights_tiers.py`; results `results/E7_weights_tiers.json`.
**Results.**
- V3 baseline: 472 intact, 17 monitor, 9 assess, 2 compromised. Stored scores are reproduced by the formula (largest difference 0.00005).
- Share of all batches changing tier: 1.9 % (concentration 20, widest), 1.3 %, 1.0 %, 0.7 % (narrowest). Among the 28 batches that are not intact: 26 %, 19 %, 14 %, 11 %. Equal weights: 4.0 %. Cut-offs -0.10 / -0.05 / +0.05 / +0.10: 2.2 / 1.4 / 2.2 / 6.2 %.
- Part B: **no generated trip leaves the intact tier.** Final scores range 0.94-0.99 even for door-tamper trips with a real breach; the largest thermal stress on any trip is 0.10.
**Conclusion.** Hypothesis accepted for the stored data: tiers are stable except for batches near a cut-off. Part B is a more important finding: with the current accumulation rule (24-hour saturation), a breach lasting hours barely moves the score, so the score cannot be the early signal for the route colour or attack warning. Those must use direct breach and threat flags, as already planned. Whether the 24-hour constant should change cannot be decided without potency evidence.
**Limitations.** Weights are labelled illustrative in the data (`ILLUSTRATIVE_NORMALIZED`); no external weight source exists to compare with. Part B depends on the generator's assumptions (see E2).

---
## E8 run 1 - shelf-life penalty against an Arrhenius estimate - 2026-12-15
**Question.** Is the ERSL penalty (severity weight 1/2/4/8 x 3 days) of a sensible size compared with the shelf life a heat event actually uses up?
**Method.** For each heat event, Arrhenius acceleration against the product's mid-range temperature, `AF = exp(Ea/R (1/Tref - 1/T))`, lost days = (AF-1) x duration, with the product's own activation energy (USP <1079> default 83.144 kJ/mol where unknown; default verified 2026-12-15). Applied to the 43 heat events of the 61 thermal breaches (the 18 freezing events excluded: Arrhenius does not describe freezing damage) and to generated cooling-failure and door-tamper trips. Script `experiments/e8_shelf_life.py`; results `results/E8_shelf_life.json`.
**Results.**
| Severity | Events | Median temp / hours | Penalty days | Arrhenius days (median) | Ratio |
|---|---|---|---|---|---|
| low | 12 | 11.0 °C / 0.96 | 3 | 0.044 | 68 x |
| medium | 15 | 11.0 °C / 0.72 | 6 | 0.032 | 190 x |
| high | 15 | 15.5 °C / 7.0 | 12 | 0.66 | 18 x |
| critical (heat) | 1 | 18.5 °C / 10.7 | 24 | 1.56 | 15 x |
- A single penalty per severity unit that best matches the Arrhenius loss (least squares) is 0.15 days, against 3 used (20 times smaller). [Correction 2026-12-15: an earlier version of this entry said 0.024, a figure computed before the freezing events were excluded.] Generated trips: median loss 0.10 days (95th percentile 0.24) for cooling failure and 0.04 (0.11) for door tampering.
**Conclusion.** The penalty is 15-190 times larger than the thermal-kinetics estimate. It acts as a deliberately conservative quality-review rule, not a physical estimate of lost shelf life, and should be labelled that way in the product. This run does not say it should be lowered: freezing, light, shock and the need for regulatory discard rules are outside the Arrhenius view. The decision is left to the team (decision log).
**Limitations.** First-order Arrhenius with one activation energy is the simplest model; real vaccines can degrade non-linearly and some activation energies in the table are unsourced. Event durations and temperatures in the event table are themselves synthetic. The 24-hour stress saturation constant is not covered here (see E7 part B).


---
## E2 run 2 / E7 run 2 / E8 run 2 - repeat on generator 1.1.0 - 2026-12-15
**Why.** Phase 2 needs realistic nuisance behaviour: benign short signal dropouts (0.1 per hour, mean 1.5 samples) and logger-resolution rounding of temperature (0.1 °C), both assumptions. Without them silence and frozen-sensor alarms could never fire falsely. Generator 1.1.0 draws them last, so true temperatures, positions and attacks are identical to 1.0.0 (same seeds).
**Results.** Same criteria as E2 run 1. KS distances: 2-8 °C temperature 0.086 (was 0.064), bOPV 0.134 (was 0.118), humidity 0.022, light 0.023, shock 0.072; all still below 0.15; the increase comes from rounding to 0.1 °C against V3's 0.01. Cooling-failure sensitivity unchanged (0.33 baseline; 0.23 / 0.40 / 0.48 for ambient 25 / 35 / 40 °C; 0.62 / 0.06 for insulation x0.5 / x2). E7 part B unchanged (largest thermal stress 0.103, all 1,000 trips intact). E8 unchanged. Earlier raw results kept as `results/E2_validation_run1_gen1.0.0.json` and `results/E7_run1_gen1.0.0.json`.
**Conclusion.** The generator change does not alter any earlier conclusion. Parameters are now 1 sourced, 8 fitted, 30 assumptions.

---
## E6 - route deviation, stop, silence, tamper and fake-data limits (PRE-REGISTRATION, written before running) - 2026-12-15
**Question.** What limits for each early-warning rule give an acceptable false-alarm rate on normal trips while still catching the scripted attacks early? No limit is fixed in advance; each is read from the data.
**Method.** For each of 10 seeds (generator 1.1.0) split trips by whole trip into train 50 % / validation 25 % / test 25 %. Per rule, the limit is the weakest setting whose false-alarm rate on **train normal trips** is at most the target; the validation split is used only to check that the false-alarm rate holds. Everything is reported once on the test split. The limits shipped are those calibrated on the canonical dataset (seed 20261215, train split).
**Targets (cost of a missed attack on a high-value batch is higher than a false alarm, so two profiles).** Standard: at most 1 % of normal trips raise each rule. Strict (high-value batches): at most 5 %. A false alarm is any alert on a normal trip or before the onset of an attack.
**Hypotheses and acceptance criteria.** (1) Each scripted attack type is flagged in at least 90 % of its test trips under the strict profile and 80 % under standard, except replay and accident, where lower rates are expected and will be reported. (2) For attacks that end in a real temperature breach, the first alert comes before the breach in at least 50 % of those trips. (3) Median detection delay is reported per type; no target.
**Rules tested.** Route deviation (distance from the planned origin-destination line); stop length; door/light persistence while stopped; shock above the product limit; silence length; unchanged temperature run length; reported speed between fixes; repeated reading tuples. Threshold search is one-dimensional per rule on the quantity named.
**Known limits of this test.** Attacks and normal behaviour both come from the same generator, so detection rates show consistency with the simulated attacks, not real-world performance. The generator has no benign route deviations other than small lateral wander, which makes route deviation easier than reality. No device-identity or network data exists, so "unknown device" detection is not tested.


---
## E6 run 1 - early-warning limits and held-out test (results; protocol is the pre-registration above) - 2026-12-15
**Data and code.** Generator 1.1.0, 10 seeds (20261215-20261224), 1,000 trips each; split by whole trip 50/25/25; limits calibrated per seed on train normal trips, checked on validation, reported on test. Scripts `experiments/e6_limits.py`, `experiments/e6b_door_light_persistence.py`; rules `backend/early_warning.py`; shipped limits `backend/early_warning_limits.json` (calibrated on seed 20261215). Raw results `results/E6_limits.json`, `results/E6b_door_light_persistence.json`.
**Run history (nothing hidden).** The script was run three times. Run A had a bug (the trip-id column was shuffled in place, so trips were paired with the wrong routes and labels): its limits were absurd (120 km route deviation) and it was discarded. Run B fixed it. Run C added add-one smoothing to rule precision so no rule scores exactly 0 or 1; results below are run C.
**Deviation from the pre-registration.** The shock-above-product-limit rule (`impact`) fires on 27-34 % of normal trips (about a third), because the generator's road bumps (rate 0.5 per hour, Pareto tail; both assumptions) often exceed product shock limits of 2.0-2.5 g. Counting it as a false alarm would have made every other result unreadable. It is therefore reported separately as a mechanical-stress event and excluded from the threat false-alarm rate and the threat score. Its limit is the product's own shock limit (1.0 x), not a tuned value. This was decided after seeing the first results.
**Shipped limits (10-minute samples).**
| Rule | Standard | Strict (high-value) |
|---|---|---|
| Route deviation (km from planned line) | 0.55 | 0.50 |
| Stationary run | 5 (50 min) | 4 (40 min) |
| Light above product limit, consecutive | 2 | 2 |
| No reading | 7 (70 min) | 5 (50 min) |
| Temperature unchanged | 6 | 5 |
| Speed between fixes (km/h) | 42.8 | 37.5 |
| Repeated reading tuples | 1 | 1 |
| Combined score for "alert" level | 0.86 | 0.94 |
**False alarms on test normal trips (mean of 10 seeds).** Per rule, standard: route deviation 1.5 %, stop 1.1 %, silence 0.8 %, frozen 0.5 %, speed 1.6 %, others 0 % (target 1 % each); strict: 6.1 %, 2.0 %, 3.0 %, 0.8 %, 4.8 %, others 0 % (target 5 %). Any threat rule on a trip: **5 % (+-2) standard, 16 % (+-2) strict**, higher than the per-rule targets because seven rules are combined. Reaching the combined "alert" level: 2 % (+-2) standard, 1 % (+-1) strict.
**Detection on test attack trips (mean of 10 seeds; standard / strict).**
| Scenario | Detected | Median delay | Warned before temperature breach |
|---|---|---|---|
| Route deviation | 100 % / 100 % | 10 min | no breach |
| Location spoof | 100 % / 100 % | 0 min | no breach |
| Replayed readings | 100 % / 100 % | 0 min | 100 % (median lead 3.9 h) |
| Frozen sensor | 100 % / 99 % | 33 / 30 min | 98 % (median lead 3.3 h) |
| Signal silence | 83 % / 89 % | 56 / 42 min | too few breach trips |
| Door tamper | 61 % / 65 % | 20 min | **1 %** |
| Cooling failure | 23 % / 30 % | 137 / 197 min | **3-4 %** |
| Accident (shock rule) | 73 % / 73 % | 30-38 min | no breach |
**E6b: door/light persistence of 1 sample** (canonical dataset): false alarms on normal trips 11.6 % (against 0 % at 2), tamper detection 83 % (against 56 %), but the median lead before the breach is 0 minutes and only 6 % of breach trips are warned first.
**Hypotheses.** (1) 90 % / 80 % detection: met for route deviation, spoof, replay, frozen sensor and silence; **not met** for door tamper and cooling failure; accident 73 % as expected. (2) Warned before breach in at least 50 % of breach trips: met for frozen sensor and replay; **not met** for door tamper and cooling failure. (3) Delays reported above.
**Conclusions.** Rules on the vehicle's own data catch attacks on the data (replay, frozen values, location spoofing, silence) and on the route, early and with low false alarms; for the two hidden-data attacks they warn about 3 to 4 hours before the real breach. They **cannot** warn ahead of a pure cooling failure, which looks normal until the temperature actually moves, and cannot beat a door held open by more than the sampling interval, because the breach follows within the same 10-minute sample (E6b). Early warning for those needs a forecast of the temperature trend (plan item B17, Phase 3), and a door-open sensor or shorter sampling for tampering.
**Limitations.** Attack and normal behaviour come from the same generator, so this shows the rules find the attacks as simulated, not real ones. The generator has only small lateral road wander, which makes route deviation far easier than on real roads. Limits for route deviation (0.5 km) are tied to that. Test splits hold about 100 normal trips per seed, so single-seed rates are noisy (see the CI). The false-alarm rate on a vehicle with ten sampling hours is per trip, not per hour. Alert-level thresholds depend on rule precision estimated on about 25 % of trips.


---
## E3 / E4 / E5 - AI/ML experiments (PRE-REGISTRATION, written before running) - 2026-12-15
Libraries approved by the team lead and installed 2026-12-15: scikit-learn 1.9.1 and PyTorch 2.15.0 (CPU), with their dependencies, from PyPI. Common protocol as in the experiment plan: generator 1.1.0, 10 seeds (20261215-20261224), whole-trip split 50/25/25 (same split function as E6), choices made on validation only, one report on test, means with 95 % CI over seeds, paired differences between methods over the same seeds.

### E3 - how early can a temperature breach be forecast (plan items F1, B17)
**Question.** Can a model warn that the true temperature will leave the product range within 120 minutes, earlier than simple methods, with few false alarms? 120 minutes is a chosen response time (time to call the driver or divert to a facility); it is an assumption.
**Inputs.** Only what a device reports: the observed temperature history (last value carried forward over dropouts), light, shock, motion, product limits, vehicle insulation and refrigeration type, hour of day. No ground truth. Label at sample t: the first true breach lies in (t, t+120 min]; samples already in breach are not scored.
**Methods, simplest first.** B0 alert on observed breach (no lead by construction). B1 alert when the observed temperature is within m degrees of a limit (m chosen on validation). B2 linear trend: least-squares slope over the last w samples, alert on predicted time to the limit (w in {3, 6, 12} chosen on validation). M1 gradient boosting (scikit-learn HistGradientBoosting) on hand-built features. M2 LSTM (PyTorch, one layer of 32 units, window 24 samples = 4 h).
**Unseen variant.** Door-tamper trips are excluded from training and appear only in validation and test, to see whether the models generalise to a fast, different cause.
**Operating point.** Each method's alert cut-off is the weakest one for which at most 5 % of validation normal trips raise any alert (same budget as the strict profile in E6).
**Metrics (test).** Share of breach trips warned before the breach ("recall"); median lead time in minutes; share of normal trips with any alert; reported per scenario.
**Hypotheses and adoption rule.** H1: M1 beats B2 by at least 10 percentage points of recall and 20 minutes of median lead. H2: M2 beats M1 by the same margins. H3: door tamper is warned in under 20 % of trips by every method (the breach follows within a sample). A model is adopted only if the paired 95 % interval of its improvement over the next simpler method excludes zero and meets the margins; otherwise the simpler method is adopted. Safety checks stay rule-based whatever the result.

### E4 - detecting fake data and tampering with learned models (plan item F2)
**Question.** Does a model detect attacks that the E6 rules miss, at the same false-alarm budget?
**Methods.** R: the E6 standard rules (per-seed results of E6, same splits). M1: Isolation Forest (scikit-learn) on trailing-window features; trained on train normal trips only. M2: LSTM autoencoder (PyTorch) on 3-hour windows of sensor channels, trained on train normal windows only; the score is reconstruction error. Both are unsupervised, so every attack is "unseen".
**Operating point.** Trip-level: cut-off on the largest score in a trip such that at most 5 % of validation normal trips exceed it (rules at standard profile give about 5 %). An alert before the attack onset counts as a false alarm.
**Metrics (test).** Detection rate and median delay per scenario; false-alarm share of normal trips.
**Hypotheses.** H4: a learned model adds value only if it exceeds the rules by at least 10 percentage points of detection on some scenario (the candidates are cooling failure, door tamper and signal silence). H5: on replay, frozen values and location spoofing the rules are at least as good as both models. Where a model adds value it is shipped as a secondary score next to the rules, never replacing them.

### E5 - identifying the type of threat (plan item F3)
**Question.** After a trip, can the threat type be named better than by a fixed mapping from rules to types?
**Classes.** normal, cooling_failure, door_tamper, route_deviation, signal_silence, frozen_sensor, replay, location_spoof, accident.
**Methods.** Rule baseline, written before running: speed_jump fired -> location_spoof; else route_deviation fired -> route_deviation; else replayed_readings -> replay; else frozen_sensor -> frozen_sensor; else signal_silence -> signal_silence; else door_light_persistent -> door_tamper; else impact (shock above limit) -> accident; else temperature out of range -> cooling_failure; else normal. Random Forest (300 trees, balanced class weights) on features of the whole observed trip: per rule fired, time of first firing, largest statistic, temperature margin and trend summaries, dropout count, vehicle and product metadata. E6 standard limits (canonical seed) are used for every seed.
**Metric.** Macro F1 on test and the confusion matrix, mean over seeds with 95 % CI.
**Hypothesis.** H6: the Random Forest beats the rules by at least 0.05 macro F1, mostly on cooling failure, door tamper and accident (which the rules confuse with normal trips that have bumps or breaches). Adopted only if the paired 95 % interval excludes zero.

### Known limits before running
Everything is generated from one simulator, so models can learn the simulator's quirks; all results show behaviour on simulated attacks only. Sampling is every 10 minutes, so anything that happens within one interval cannot be forecast.


---
## E3 run 1 - temperature breach forecast, results - 2026-12-15
**Data and code.** Generator 1.1.0, 10 seeds, 50/25/25 whole-trip split, door-tamper trips excluded from training. `experiments/e3_forecast.py`, `ml/features.py`, `ml/models.py`; results `results/E3_forecast.json`. Cut-off per method set on validation normal trips for at most 5 % false alarms; reported on test (mean of 10 seeds, 95 % CI). "Recall" = share of trips with a real breach, other than door tamper, warned before it.
| Method | Recall | Median lead (min) | Normal trips with an alert | Door-tamper recall |
|---|---|---|---|---|
| B0 alert on observed breach | 0.00 | none | 0.00 | 0.00 |
| B1 margin to limit | 0.48 +-0.09 | 70 +-6 | 0.05 +-0.02 | 0.08 |
| B2 linear trend | 0.47 +-0.09 | 37 +-9 | 0.06 +-0.02 | 0.08 |
| M1 gradient boosting | **0.67 +-0.08** | **138 +-14** | 0.06 +-0.02 | 0.06 |
| M2 LSTM (1 layer, 32 units) | 0.51 +-0.09 | 133 +-15 | 0.05 +-0.01 | 0.03 |
Paired differences (test, 10 seeds): B2 minus B1: recall -0.01 +-0.02, lead -34 +-12 min. **M1 minus B2: recall +0.20 +-0.07, lead +102 +-19 min.** M2 minus M1: recall -0.16 +-0.03, lead -6 +-22 min.
**By scenario (recall / median lead in minutes).** Pure cooling failure: B1 1.00 / 70, B2 0.97 / 35, M1 0.92 / 131, M2 0.97 / 124. Frozen sensor (real warming hidden by a constant reading): B1 0.07, B2 0.05, M1 0.80 / 197, M2 0.16. Replay: 0.02 to 0.07 for all. Door tamper: 0.03 to 0.08 for all.
**Hypotheses.** H1 (M1 beats B2 by 10 points and 20 minutes): **met**, interval excludes zero. H2 (M2 beats M1): **not met**, M2 is lower. H3 (door tamper under 20 % for all methods): **met**.
**Decision.** Gradient boosting (M1) is adopted as the breach forecast; the LSTM is not. The linear trend adds nothing over a simple distance-to-limit alert.
**What the breakdown shows (not hidden by the pooled number).** The pooled recall advantage of M1 comes mostly from frozen-sensor trips (0.80 against 0.05-0.16): the model treats a long constant reading as a warning sign, which is also what the E6 frozen-sensor rule already catches. On pure cooling failure, simple margin alerts reach 0.97-1.00 recall, M1 0.92, and M1's gain there is lead time: about 130 minutes against 35-70. So the model buys earlier warning at a small cost in recall on that scenario. On cooling failure alone the LSTM (0.97 / 124 min) is about equal to M1, so there is no evidence the LSTM adds anything; the simpler, faster model is kept.
**Limitations.** One LSTM configuration was tried (one layer, 32 units, 6 epochs, no tuning), so "not adopted" means "not better in this configuration". Test-split false-alarm rates for a single seed ranged from 1 % to 15 % against the 5 % budget (about 100 normal test trips). The 120-minute horizon is an assumption; the breach label uses true temperature, which a frozen or replayed sensor does not show, and the model has to infer it from other signs. Door tamper cannot be forecast at 10-minute sampling. Cooling failure outcomes depend on the generator's insulation and ambient assumptions (E2).

---
## E4 run 1 - fake-data and tamper detection with learned models, results - 2026-12-15
**Data and code.** As E3; `experiments/e4_anomaly.py`; results `results/E4_anomaly.json`. Isolation Forest (200 trees) and LSTM autoencoder (16 units, 3-hour windows) trained on train normal trips only; trip-level cut-off for 5 % false alarms on validation normal trips; rules are the E6 standard results on the same splits.
**Detection rate on test (mean of 10 seeds; rules / Isolation Forest / autoencoder).**
| Scenario | Rules | Isolation Forest | LSTM autoencoder |
|---|---|---|---|
| Replay | 1.00 | 0.05 | 0.01 |
| Frozen sensor | 1.00 | 0.18 | 0.03 |
| Location spoof | 1.00 | 0.00 | 0.97 |
| Route deviation | 1.00 | 0.02 | 0.94 |
| Signal silence | 0.83 | **0.95** | 0.29 |
| Door tamper | 0.61 | 0.48 | 0.65 |
| Cooling failure | 0.23 | 0.04 | 0.07 |
| Accident | 0.73 | 0.03 | 0.06 |
False alarms on normal trips: rules 0.05 +-0.02, Isolation Forest 0.06 +-0.02, autoencoder 0.06 +-0.02. Paired differences against the rules: Isolation Forest on silence +0.12 +-0.03; autoencoder on door tamper +0.05 +-0.05; every other pairing is negative or zero.
**Hypotheses.** H4 (a model beats the rules by 10 points on some scenario): met only by the Isolation Forest on signal silence (+12 points); not met for cooling failure or door tamper. H5 (rules at least as good on replay, frozen values and spoofing): met against both models; the autoencoder is close on spoofing (0.97 against 1.00).
**Decision.** Rules stay the primary detector. The Isolation Forest is shipped only as a secondary data-quality score (never used for alerts or the threat score), following the pre-registered rule. The autoencoder is not shipped.
**Caution.** The Isolation Forest gain on silence is probably an effect of operating point, not of learning: its features include the number of missing readings, and the strict E6 rule profile already reaches 0.89 on silence. This was not tested separately. The autoencoder finding on spoofing and route deviation is useful in a different way: with no rule written, an unsupervised model trained only on normal trips finds 94-97 % of these attacks, which suggests it would flag attack types nobody has written a rule for. That was not tested here (all attacks are known types).
**Limitations.** Same simulator for training and test; no real attack data. Feature design for the Isolation Forest reuses the signals the rules look at.

---
## E5 run 1 - threat-type classification, results - 2026-12-15
**Data and code.** As E3; `experiments/e5_classify.py`, `ml/threat.py`; results `results/E5_classify.json`. Features come from the standard-profile rule monitor run on each finished trip. The rule baseline is the mapping written before the run.
**Result (test, mean of 10 seeds).** Macro F1: rule mapping **0.61 +-0.01**, Random Forest **0.88 +-0.01**; paired difference **+0.26 +-0.02**. Per class (rules / forest): normal 0.73 / 0.88; cooling failure 0.27 / 0.62; door tamper 0.73 / 0.86; route deviation 0.28 / 0.99; signal silence 0.86 / 0.88; frozen sensor 0.92 / 0.99; replay 0.98 / 1.00; location spoof 0.49 / 1.00; accident 0.26 / 0.67.
**Hypothesis H6** (forest better by at least 0.05, mostly on cooling failure, door tamper, accident): **met**; the largest gains were on route deviation (+0.71) and location spoof (+0.51), cooling failure (+0.35) and accident (+0.41) also gained.
**Decision.** The Random Forest is adopted for naming the likely threat type in incident reports, shown as an advisory estimate with its confidence. It does not trigger alerts.
**Why the rule baseline is weak.** The pre-registered mapping puts "speed jump" first, so a route deviation that also produces a fast ramp is labelled a spoof, and it ignores how large each statistic is. A better hand-written ordering would narrow the gap; this was not tried. The forest's weakest classes are cooling failure (0.62) and accident (0.67), which look like normal trips with bumps or breaches.
**E5b ablation (post-hoc, labelled as such).** Short trips are always normal in the generator, so trip length could leak the label. Macro F1 with all features 0.877 +-0.014; without trip length 0.874; without length, first-alert fraction and vehicle/product metadata 0.874. No leak through these features.
**Limitations.** Classes are the nine simulated scenarios; real incidents can combine causes. Trained and tested on one simulator.

---
## E9 - index comparison with EXPLAIN (plan item D28), pre-registration - 2026-12-15
**Question.** Which extra indexes make the queries behind the new dashboard pages meaningfully faster on the current data, and which are not worth their write cost?
**Queries (all used by the Phase 4 API).** Q1 route points of all trips in a one-day window (`Trip_Route_Point` by `recorded_at`, 190,346 rows). Q2 open threat events of one severity in a time window (`Threat_Event` by `severity`, `detected_at`, 1,351 rows). Q3 incidents not yet acknowledged, ordered by escalation (`Incident_Report`, 574 rows). Q4 shipments of other batches on the same vehicle in an overlapping interval (`Shipment` self-join, 1,000 rows, the risk-spread graph). Q5 trips near a point (MongoDB `trip_route_points`, 185,135 documents, geospatial query with and without the 2dsphere index).
**Method.** For each MySQL query: `EXPLAIN` before, create the candidate index, `EXPLAIN` after, drop it again unless adopted. Time 30 runs per condition after 3 warm-up runs, report the median and the interquartile range. Q5 compares the same search radius as an indexed `$geoNear` against an unindexed `$geoWithin` over `$centerSphere` (collection scan).
**Adoption rule (written now).** Adopt an index if the median time falls to at most half and the EXPLAIN plan stops scanning the whole table. On tables under a few thousand rows differences are expected to be small whatever the plan; a plan change on such a table is reported but the index is not adopted for speed alone.
**Limits.** One machine, one data size, local Docker databases, no concurrent load. Results show the shape of the benefit, not production numbers.

### E9 results - 2026-12-15 (`experiments/e9_index_comparison.py`, `results/E9_indexes.json`)
| Query | Rows in table | Before (median ms) | After | Rows examined (EXPLAIN) | Adopted |
|---|---|---|---|---|---|
| Q1 route points in a one-day window, index on `recorded_at` | 190,346 | 30.5 | 4.9 (ratio 0.16) | 189,397 -> 1,703 | **yes** (`ix_trp_time`) |
| Q2 critical threats in a time window, index on severity and time | 1,351 | 0.75 | 0.42 (0.57) | 1,351 -> 23 | no (table too small to matter) |
| Q3 unacknowledged incidents | 574 | 0.64 | 0.60 (0.94) | 544 -> 574 | no (no benefit) |
| Q4 shipments on the same vehicle, overlap | 1,000 | 0.39 | 0.45 (1.16) | 1,021 -> 1,021 | no (no benefit) |
| Q5 trips near a point, MongoDB 2dsphere against a collection scan | 185,135 documents | 202 (scan) | 5.7 (0.03) | not applicable | **yes** (2dsphere index, created by the loader) |
**Reading.** Only the two large collections gain: the time index cut a day-window query to a sixth, and the geospatial index made the location query about 35 times faster (same 172 trips found). On the small tables an index changes the plan (Q2 reads 23 rows instead of 1,351) but saves under a millisecond, so by the rule written beforehand they were not adopted. The scan form of Q5 uses a flat-earth approximation, so it is a comparison of cost, not of exact results.
**Incident during the run.** The first run of the Q4 case failed: creating a wider index on `Shipment.vehicle_id` let MySQL drop the original single-column index that the foreign key needs, so my own index could not then be dropped. I recreated the `vehicle_id` index by hand, added a guard to the script that restores it before any drop, and reran. All Shipment indexes are as before. Results above are from the rerun. Q1-Q3 were also re-measured in that run.
**Limits.** One machine, one data size, no concurrent load, 30 repetitions.

---
## Phase 5 pre-registration (G1, G3, G4, G7) - 2026-12-15
Written before any Phase 5 experiment was run. G2 (barcode check) is deterministic and is covered by unit tests, not an experiment. None of the four experiments tunes a threshold: G1, G3 and G4 test hard rules and report counts; G7 reports a curve over the response time instead of choosing one.

### E10 - nearest suitable facility on a breach (G1)
**Question.** When a trip breaches or is flagged, how often would the geographically nearest facility be unusable, and how much further is the nearest *suitable* one?
**Suitability rule (physical constraints, not tuned).** A zone qualifies if (1) it has backup power, (2) its type matches the product (freezer-type zones `DF`, `WIF` for products whose upper limit is below 0 degrees C; all other zones for 2-8 degree products; this assumption is read from the zone label prefix because the table has no temperature column), (3) free space (`capacity_vials` minus the current quantity of batches stored there) is at least the batch quantity. A facility qualifies if any zone does.
**Method.** For every synthetic trip with a true breach, take the position at the first alert (or at the true breach step if no alert) and rank facilities by straight-line distance. Report: share of trips whose nearest facility of any kind is unsuitable; median and interquartile range of extra straight-line distance of the nearest suitable facility over the nearest any facility; distance to the nearest suitable facility compared with the distance to the planned destination.
**Expected.** A large share (about one in two, since 38 of 102 zones lack backup power and 12 are freezers) of nearest facilities are unsuitable for some product. This is an expectation, not a pass mark.
**Limits.** Straight-line distance, not road distance; capacity from the snapshot data; no opening hours; the synthetic trips run between existing facilities only.

### E11 - hash-chained records detect tampering (G3)
**Question.** Does a SHA-256 chain over route points and audit rows detect edits, deletions, insertions, reordering and truncation, and what does it cost?
**Method.** Build one chain per trip over its route points in step order, and one over `audit_log`. Each entry hash covers the previous hash, the sequence number and the canonical record text. For 1,000 random trials per tamper type, apply the change in memory to a copy and run the verifier. Tamper types: change one value, delete one record, insert one record, swap two records, truncate the tail. Also time the build over all 190,346 route points and measure the extra storage.
**Pre-registered expectation.** 100 % detection for edit, delete (not last), insert and swap. Tail truncation is **not** detectable from the chain alone; it is detected only when the head hash was stored elsewhere. The experiment reports both cases, so the limit is measured, not assumed.
**Limits.** Protects against accidental or undetected edits, not against an attacker who can rewrite the whole chain and the stored head. The head hash should be printed on the incident report or kept off the database server.

### E12 - offline buffer and ordered sync (G4)
**Question.** If a vehicle loses connectivity, does the buffer deliver every reading once, in order, and what does the outage cost in detection delay?
**Method.** Replay 200 synthetic trips through the buffer with link outages of 30, 60, 120, 240 and 480 minutes starting at random points, plus a case where the sync is interrupted half-way and restarted, and a case where the whole batch is sent twice. Check: readings delivered, duplicates stored, order violations, bytes held at the peak. Then run the rule monitor on the delivered data and compare its first alert time with the online run.
**Pass condition (correctness, written now).** 0 lost, 0 duplicates stored, 0 order violations in every case. Detection delay is reported, not judged: data that arrives late cannot be alerted before it arrives, so the delay for an event during an outage is at most the outage length.
**Limits.** The link model is on or off; the buffer is a file-like list in memory/JSON lines, not a real in-vehicle device.

### E13 - with and without early warning (G7)
**Question.** How much earlier does the added early warning raise the first alert than the original system, and how many doses could be acted on?
**Definitions.** Without early warning: the first alert is the first reading that breaches the product temperature limit (what the original ingestion does). With early warning: the first alert of the rules or the forecast model, run on the same trip. Lead time = true breach time minus first alert time (the true breach comes from the hidden ground truth, which the detectors never read). Doses at risk of a trip = quantity of its batch.
**Method.** Over all synthetic trips that contain a true breach, per condition: share warned before the breach, median and interquartile lead time. Doses acted on as a function of response time R from 0 to 240 minutes: a trip counts as saved at R if its lead time is at least R. No single R is chosen because response time depends on the carrier; the curve is reported. Warnings on trips that never breach are counted as false alarms, so the cost is shown next to the benefit.
**Limits.** "Saved" means the alert arrives early enough to act, not that the doses are guaranteed intact. Attack scenarios that never raise the temperature (spoof, replay) are not in the breach set and are reported separately as events detected with no temperature breach at all. Uses the same synthetic data the detectors were tuned on in E6; the model results come from the held-out seeds of E3.

---
## Phase 5 results - 2026-12-15 (scripts `experiments/e10_*.py` to `e13_*.py`, results in `docs/enhancement/results/`)

### E10 run 1 - nearest suitable facility (G1)
158 synthetic trips with a true breach (139 cold products, 19 freezer products). **The nearest facility of any kind could not take the batch in 64 trips (40.5 %).** Reasons listed for those nearest facilities (a facility may fail for several reasons, so these overlap): no backup power 64, not enough free space 59, wrong temperature type 15. When the nearest was unsuitable, the nearest suitable facility was a median **51 km** further (interquartile range 14-111 km, maximum 437 km, straight line). A suitable facility existed for every trip. The median distance to the nearest suitable facility was 122 km, against 367 km to the planned destination; it was closer than the destination in 90.5 % of the trips.
**Data observation.** In the snapshot, 16 of 102 zones already hold more doses than their recorded capacity (largest over-fill 1.27 million doses), so the free-space rule excludes them. This comes from the source dataset, not from the rule. The expectation in the pre-registration (about one in two) was close but a little high (40.5 %).
**Decision.** Adopted as a recommendation shown in the batch window and API (`/api/batches/{id}/nearest-facility`). It lists the facilities it skipped and why. It does not move anything.

### E11 run 1 - hash chain (G3)
190,346 route points in 1,000 trip chains plus the audit log. Building every hash took 0.7 s; the hashes need about 12 MB as stored text (64 characters per record). All untouched chains verified. 1,000 trials per tamper type: changing a value, deleting a record, inserting a record, swapping two records and removing records while leaving their hashes were **detected 1,000 / 1,000**. Removing the tail records *together with their hashes* was detected **0 / 1,000** by the chain alone and **1,000 / 1,000** when the head hash was saved elsewhere. This matches the pre-registered expectation.
**Decision.** Adopted: trip chains are written by `scripts/seal_records.py`, the audit chain is extended by `POST /api/chain/audit/seal`, both checked by the verify endpoints. `scripts/seal_records.py` prints a combined head hash; to be useful it must be stored outside the database (for example on a printed incident report).
**Limits.** Anyone who can rewrite all rows and all hashes defeats the chain unless the head is stored elsewhere. Rows added to a sealed trip after sealing are reported as inserted. The audit chain only covers rows that were sealed; newer rows count as unsealed until the next seal.

### E12 run 1 - offline buffer (G4)
200 trips (37,570 readings) per outage length; outages of 30, 60, 120, 240 and 480 minutes at random positions, a sync interrupted at one third and restarted, and the whole batch sent a second time. **0 lost, 0 duplicates stored, 0 order violations in all five cases (pass).** Largest buffer for one trip: 1.2 KB (30 min) rising to 8.1 KB (480 min). Delay: a reading made during an outage reaches the server at the end of it, so an alert caused by that reading is late by up to the outage length. Among trips whose first alert fell inside an outage the mean extra delay was 28 min (30 min outage), 28 (60), 80 (120), 133 (240) and 250 (480); maxima 30, 50, 120, 240, 480.
**Decision.** Adopted: `OfflineBuffer` (vehicle side) and `POST /api/sync/readings` (server side: increasing sequence order required, idempotency key `veh-<vehicle>-<seq>`, repeats counted as already present). Alerts for events during an outage cannot come earlier than the sync; the vehicle should also raise its own local alarm, which is not built.
**Limits.** Link model on/off only; the buffer lives in memory in the experiment; the sync endpoint was tested with real database writes by `tests/test_extras.py`.

### E13 run 1 - with and without early warning (G7)
158 synthetic trips contain a true breach (3,998,941 doses). **Without early warning** (first reading outside the limit): 132 of 158 trips ever alert, **none before the breach** (median lead 0 min, interquartile range -10 to 0). **With early warning** (rules plus forecast model, alerts that belong to an incident): all 158 alert, **100 (63 %) before the breach**, median lead 140 min (interquartile range 0 to 380).
Doses on trips warned at least R minutes before the breach (out of 3,998,941): R = 0 minutes 2.64 M (100 trips); 30 min 2.57 M (98); 60 min 2.57 M (98); 90 min 2.51 M (96); 120 min 2.40 M (93); 180 min 1.80 M (69); 240 min 1.20 M (49). Without early warning the value is 0 at every R. The full curve is in `E13_with_without_warning.json`; no single response time is chosen. In 33 trips the forecast model raised the first alert.
**Cost.** On the 423 normal trips, 71 (16.8 %) received an alert that belongs to an incident (false alarms at the operating point chosen in E3/E6). Scenarios that never reach the product limit were alerted by the new checks (route deviation 96/96, frozen sensor 53/53, replay 38/38, location spoof 38/38, signal silence 60/77, cooling failure 38/62, accident 20/38, door tamper 2/17) and **by the original system 0 times**.
**Reading.** The benefit is large in this simulation, and so is the false alarm rate on normal trips. "Doses acted on" means the alert came early enough, not that the doses would have been saved. These rules were tuned on the same simulator (E6), and the model results are from held-out seeds, so the benefit will be smaller on real data. Door tamper is the weakest case (2/17), consistent with E6b.

---
## E14 - does the live simulation behave like the batch generator? Pre-registration - 2026-12-16
**Why.** The live screen (Phase 6) uses `synthetic/live.py`, a step-by-step rewrite of `synthetic/generator.py` that accepts triggers while running. Every limit and model in the project was set on the batch generator's data (E2-E6), so the live engine must produce statistically the same trips, or what the demo shows would not match the evidence.
**Part A, normal trips.** 200 real shipments (origin, destination, vehicle, product), chosen with seed 20261216. For each, one normal trip from the batch generator and one from the live engine with the same start time. Pooled over trips, compare with the two-sample Kolmogorov-Smirnov distance: temperature minus set point, humidity, light, shock, trip length in samples, share of samples moving, share of samples with no reading.
**Reference for "same" (written now, no fixed number).** Sampling noise alone makes two generator runs differ. For 10 pairs of generator seeds, compute the same KS distances between two generator runs of the same shipments. **Criterion:** for each variable, the live-vs-generator distance must not exceed the largest generator-vs-generator distance of the 10 pairs. A variable that fails is reported with its likely cause; it is not tuned away.
**Part B, faults and attacks.** For each scenario that both engines have (cooling failure, door held open, accident, route deviation, jamming = signal silence, GPS spoof, frozen sensor, replay), 150 trips each, onset uniform over 20-70 % of the expected trip as in the generator. Measure the share of trips in which the E6 rules (standard profile) raise the scenario's own rule, and the share with a true temperature breach. **Criterion:** the 95 % confidence interval of the difference between the two engines (normal approximation) contains 0. Long delay and power cut exist only in the live engine; their detection is reported without a comparison.
**Part C, engineering checks (pass/fail).** The same scenario file run twice gives identical frames. Time per simulated sample with the forecast model loaded is measured (median and 95th percentile) to choose how many samples the screen asks for per tick.
**Limits.** Both engines share the same parameters, so E14 checks the rewrite, not realism (E2 covers realism).

## E14 - results - 2026-12-16
Script `experiments/e14_live_engine.py`, results `results/E14_live_engine.json` (final), earlier runs kept as `E14_live_engine_run1.json` and `E14_live_engine_run2.json`. Part C: `experiments/e14c_session_checks.py`, `results/E14c_session.json`. All data simulated.

**Run 1 (failed two criteria, both traced to the live engine, fixed).**
- Door held open: detection live 0.86 vs generator 0.61 (CI of difference [0.151, 0.342]); true breach 1.00 vs 0.85. Cause: the live engine opened the door from the first sample of the window, the generator from the second (onset + 1). Fixed in `synthetic/live.py` (`f['start'] < k`).
- Signal silence (jamming): detection live 0.833 vs generator 0.74 (CI [0.001, 0.185]). One cause found and fixed: random dropouts paused their countdown inside a trigger window. A difference remained (see run 3).
- Power cut: detection 0.0. Cause in the experiment, not the engine: power-cut frames were scored as the vehicle sees them, not as the server does (no readings arrive). Fixed in the experiment; the engine was unchanged.
- Temperature KS 0.0535 against a reference maximum of 0.0186 (fail); see run 2.

**Run 2 (temperature still failed; cause was the measurement).** Door: 0.613 vs 0.667, CI [-0.055, 0.162], pass. Power cut detected 0.92. Temperature KS unchanged at 0.0535. Cause: floating-point ties. The generator computes 5.3 and the live engine 5.300000000000001 for the same reading, so values that are equal at the logger's 0.1 °C resolution sort apart and the KS statistic counts every tie as a difference. Fix (in the experiment only, stated as a measurement change): both samples rounded to 0.01 °C before KS. The engines were not changed between runs 2 and 3.

**Run 3 (final).** Part A, KS distance live vs generator / largest generator-vs-generator distance over 10 seed pairs: temperature 0.0076 / 0.018, humidity 0.0063 / 0.0114, light 0.008 / 0.0101, shock 0.0063 / 0.0111, trip length 0.04 / 0.075, share moving 0.03 / 0.14, share with no reading 0.07 / 0.155. **All 7 pass.**

Part B, share of 150 trips in which the scenario's own rule fired (generator / live, 95 % CI of difference), and true breach share:

| Scenario | Rule | Detected gen / live | CI | True breach gen / live | Result |
|---|---|---|---|---|---|
| Cooling failure | temperature_out_of_range | 0.347 / 0.300 | [-0.152, 0.059] | 0.347 / 0.313 | pass |
| Door held open | door_light_persistent | 0.613 / 0.667 | [-0.055, 0.162] | 0.853 / 0.887 | pass |
| Accident | impact | 1.000 / 0.993 | [-0.020, 0.006] | 0.007 / 0.007 | pass |
| Route deviation | route_deviation | 1.000 / 1.000 | [0, 0] | 0.000 / 0.007 | pass |
| Jamming | signal_silence | 0.740 / 0.833 | [0.001, 0.185] | 0.000 / 0.007 | **fail (pre-registered run)** |
| GPS spoof | speed_jump | 1.000 / 1.000 | [0, 0] | 0 / 0 | pass |
| Frozen sensor | frozen_sensor | 0.987 / 1.000 | [-0.005, 0.032] | 0.347 / 0.367 | pass |
| Replay | replay | 1.000 / 1.000 | [0, 0] | 0.347 / 0.313 | pass |

Live-only triggers (no comparison): long delay raises long_stop in 1.00 of trips (true breach 0.007); power cut raises signal_silence in 0.92 (true breach 0.067).

**Jamming, post-hoc check (labelled post-hoc, not part of the pre-registered result).** Signal silence fires only when a jamming window lasts at least as long as the silence limit (7 samples in the standard profile). In run 3 the sampled window was long enough in 115/150 generator trips and 124/150 live trips, so the difference follows from the duration draws, which use separate random streams in the two engines. The share expected from the duration range alone is 0.786, between the two. With 600 trips per engine (`--posthoc-silence`): generator 0.803, live 0.757, CI [-0.093, 0.0], which contains 0. **Reading:** no evidence of a behaviour difference; the pre-registered failure is reported as it happened and not hidden.

**Part C (pass).** Same scenario run twice gives identical frames in both cases. Time per simulated sample with the forecast model loaded: median 1.92 ms and 1.41 ms, 95th percentile 3.83 ms and 3.77 ms. The screen asks for at most 30 samples per tick (about 115 ms in the worst case), so 30 samples per second is the top speed offered.

**Observation (not a criterion).** In Part C case 1 (well-insulated active van, cooling failure) the frozen-sensor rule also fired. Likely cause, not examined further: the box warmed so slowly that the logger's 0.1 °C resolution repeated the same value. So a slow real cooling failure can be reported as a frozen sensor; the threat-type estimate and the temperature line are there to tell the two apart. Listed in the demo notes.

**Decision.** The live engine is accepted for the demo: it reproduces the generator's normal trips on all 7 variables and every scenario's detection and breach rates within sampling noise. Limits and models set on generator data (E2-E6) therefore apply to what the screen shows. E14 checks the rewrite only, not realism.

## E15 - unknown-device detection (plan item B13b). Pre-registration - 2026-12-16
**Why.** Every rule so far trusts whichever device sends the readings. An attacker who disables the vehicle's logger and switches off cooling can plant a substitute device that reports normal values; the frozen-sensor and replay rules do not see this, because the fake values are neither constant nor repeated. B13b adds a device registry (`Device_Registry`: owner facility or vehicle, status) and a check on every reading.
**Registry (data, not tuned).** The 12 telemetry gateways and 183 incident loggers of the source data are registered to the one facility each appears at (checked: every device appears at exactly one facility). The source data has no vehicle devices, so one logger per vehicle is created (`DEV-VLOG-<vehicle>`, assumption: one logger per vehicle, as the trip generator already assumes one sensor stream per trip). Generator 1.2.0 writes this id on every trip reading and changes nothing else (checked: all other columns identical to 1.1.0).
**Check (exact, no threshold).** A reading is untrusted if its device is not registered, is registered but not active, or is registered to a different vehicle (in trips) or a different facility owner. Because the check is exact there is no limit to choose; its only errors are registry errors, which simulated data cannot measure.
**Attack, simulated (live engine only, so the stored dataset and every earlier result stay unchanged).** At onset cooling is switched off (as in the frozen-sensor and replay scenarios) and a substitute device sends plausible normal readings: temperature from a separate normal-operation process around the set point, normal humidity, light and shock, and the true position. Duration drawn from the cooling-failure range, as for the other data attacks. Three variants: **U** substitute id not registered; **O** id of a logger registered to another vehicle (a copied id); **S** the vehicle's own logger id (a perfect copy).
**Part A, false alarms (pipeline check).** Run the check over all 1,000 stored trips with their device ids. Expected 0 alerts by construction; reported as a check that the pipeline does not misfire, not as a real-world false-alarm rate.
**Part B, detection.** 150 trips per variant (real shipments, seed 20261217, onset uniform over 20-70 % of the expected trip, standard profile, as E14). Two server policies for untrusted readings: **P1** use them like any reading; **P2** record them but treat them as missing for every other rule and for the integrity score. Measure: share of trips where the unknown-device rule fires and its delay after onset; share with a true breach; of those, share warned before the true breach by the unknown-device rule and by any other rule; share where the breach is ever shown on the temperature line.
**Hypotheses (written now).** H1: U and O are detected in every trip at the first reading after onset (a check of the implementation). H2: S is never detected by the registry (the known limit: a perfect copy needs per-device keys and signed readings). H3: under P1, other rules detect U, O and S in under 20 % of trips, i.e. the registry adds detection the existing rules lack. H4: P2 never gives fewer detections than P1.
**Decision rule.** Adopt P2 if H4 holds (security principle: readings that cannot be attributed to the right device must not drive safety decisions). The unknown-device alert sets the threat level to alert by policy, because an exact check has no measured precision to put in the combined score.
**Limits.** Simulated attacks and a perfect registry; real false alarms come from devices replaced without a registry update. Copies of a device's own id (S) are out of reach of any registry.

## E15 - results (run 1) - 2026-12-16
Script `experiments/e15_unknown_device.py`, results `results/E15_unknown_device.json`. Seed 20261217, standard profile, 150 trips per variant. All attacks simulated; the registry is perfect by construction.

**Part A (stored trips, pipeline check).** 1,000 trips with their device ids (generator 1.2.0): **0** unknown-device alerts, and **0** trips whose other alerts changed when the device check was switched on. As pre-registered, this shows the pipeline does not misfire; it is not a real-world false-alarm rate.

**Part B (substitute device).** True breach in 29-30 % of trips.

| Variant | Policy | Unknown-device alert | Delay after first reading | Any other rule after onset | Warned before true breach: device rule / other rules | Breach later shown on the line | Median lead before breach |
|---|---|---|---|---|---|---|---|
| U unregistered id | P1 | 100 % | 0 samples | 26 % | 100 % / 0 % | 42 % | 3.2 h |
| U unregistered id | P2 | 100 % | 0 samples | 100 % (signal silence 149/150) | 100 % / 93 % | 42 % | 3.2 h |
| O another vehicle's id | P1 | 100 % | 0 samples | 24 % | 100 % / 2 % | 47 % | 3.8 h |
| O another vehicle's id | P2 | 100 % | 0 samples | 99 % (signal silence 149/150) | 100 % / 98 % | 47 % | 3.8 h |
| S copy of own id | P1 = P2 | 0 % | - | 35 % | 0 % / 0 % | 62 % | - |

What the "other rule after onset" share is made of (P1): the observed breach once the attack ends and the real logger reports again (18-28 trips), shock above the product limit from ordinary road bumps (16-23 trips, unrelated to the attack) and route deviation (2-5 trips). None of these warns before the breach except in 1 trip of variant O.

**Hypotheses.** H1 (U and O detected in every trip at the first reading): **met**. H2 (S never detected by the registry): **met**, the known limit. H3 (other rules under P1 detect under 20 %): **not met as worded**, 24-35 %, because the measure written in the pre-registration counts any rule after onset, including the late breach and unrelated road-shock alerts; the before-breach measure, also pre-registered, is 0-2 %, which is what H3 was meant to show. Reported as a failure of the wording, not re-scored. H4 (P2 never fewer detections than P1): **met**; P2 also adds a signal-silence alert in 99-100 % of trips, because the server has no trusted reading during the attack.

**Decision.** P2 adopted: readings from an untrusted device are kept as evidence and treated as missing everywhere else (rules, forecast, integrity score, shelf life). The unknown-device alert counts as certain in the combined score by policy, so the threat level becomes alert. Variants were run with independent onset draws (not paired), so differences between variants, such as the 42 % against 62 % of breaches later shown on the line, include sampling noise and are not interpreted.

**Limits.** A perfect copy of a device's own id (S) is invisible to any registry; it needs per-device keys and signed readings (not built). Real false alarms come from devices replaced without a registry update; simulated data cannot measure that.
