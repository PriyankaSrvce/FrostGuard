# Experiment plan

Status (2026-12-15): E1, E2, E7, E8 run (see the log); E3-E6 not run.

## 1. Values currently fixed in code
| Value | Where | How it will be justified |
|---|---|---|
| Product temperature, humidity, light, shock limits | `Product` table | Cite product/regulatory source; not tuned by us |
| Score tiers 0.75 / 0.50 / 0.25 | `backend/analytics.py:18-23`, `database/mysql/002_operations.sql:12-14`, `backend/app.py:931` | E7 |
| CPIS weights per product | `CPIS_Weight_Configuration` | E7 (literature or expert ranking) |
| ERSL penalty 3 days, severity weights 1/2/4/8 | `backend/analytics.py:51-61`, `backend/app.py:806`, `database/mysql/003_analytics.sql` | E8 |
| 24-hour stress saturation | `backend/analytics.py:102` | E8 |
| Activation energy 83144 J/mol | `backend/analytics.py:37`, product table | Cite; E8 sensitivity |
| Flatline 3 readings, gap 2× interval, spike 10 °C | `backend/analytics.py:63-72` | E4 |
| Default interval 10 min; batch view assumes 3 h | `backend/app.py:91`, `backend/app.py:592` | Set from device sampling rate |
| Dashboard warning above 8 °C or below -75 °C | `frontend/app.js:378`, `frontend/app.js:553` | Replace with each product's limits (fix) |
| Lineage depth 20 | `backend/analytics.py:75` | Engineering safety limit, not a threshold |

## 2. Common protocol
- Split train / validation / test by whole trip and random seed, never by row.
- Choose any cut-off on validation data only; report once on the test set.
- Keep some attack variants unseen until testing.
- Repeat over at least 10 seeds; report mean and 95% confidence interval.
- State acceptance criteria and the relative cost of a missed event versus a false alarm before running.

## 3. Experiments
| ID | Question and why | Method | Metrics |
|---|---|---|---|
| E1 | What does current data look like per product? Baseline for the generator | Descriptive statistics, plots | Summary table per product | **Run 1 done 2026-12-15**
| E2 | Is generated data realistic enough? Everything later depends on it | Fit parameters, compare with reference | See data method, section 4 | **Run 1 done 2026-12-15**
| E3 | How early can a temperature breach be predicted? | Fixed limit vs linear trend vs gradient boosting vs LSTM | Warning time, precision, recall, false alarms per trip |
| E4 | Which sensor faults and tampering can be detected? | Statistical rules vs Isolation Forest vs LSTM autoencoder | Precision-recall AUC, F1, detection delay |
| E5 | Can the threat type be identified? | Rules vs Random Forest | Macro F1, confusion matrix |
| E6 | What counts as route deviation or unusual stop? | Distributions from normal trips (percentiles of GPS offset and stop duration) | False alarm and detection rates |
| E7 | How much do weights and tiers change batch decisions? No potency ground truth exists | Perturb weights (Monte Carlo), expert ranking, tier sensitivity | Share of batches changing tier | **Run 1 done 2026-12-15**
| E8 | Are penalty and accumulation constants reasonable? | Compare with MKT/Arrhenius from cited stability data, sensitivity | Difference in remaining shelf life | **Run 1 done 2026-12-15**

Data-driven cut-offs are still cut-offs: the aim is that each one has recorded evidence. E7 and E8 cannot
be validated from synthetic data and must be reported as sensitivity analysis on cited assumptions.

## 4. Record template (copy into the experiment log)
```
Experiment ID / run number / date / author
Question and reason
Hypothesis and acceptance criteria (written before running)
Data: generator version, seeds, size, split
Method and parameters; script path; git commit
Results (tables, plot paths)
Conclusion and decision
Limitations and next step
```
