# TASK-024 Phase 3: AI/ML (2026-12-15)

Prompt: "Start Phase 3". The team lead approved installing scikit-learn 1.9.1 and PyTorch 2.15.0 (CPU) from PyPI through the question dialog.

## Built
- `ml/` package: features, shared threat features, PyTorch LSTM classifier and autoencoder, runtime loader.
- Experiments E3, E4, E5 (and post-hoc E5b) pre-registered then run over 10 seeds; records in the experiment log; results in `docs/enhancement/results/`.
- `scripts/train_models.py` writes `models/` (gradient boosting forecast, Isolation Forest secondary score, Random Forest threat type, `model_card.json`); `.gitignore` excludes the pickles.
- `scripts/run_early_warning.py` now also raises `breach_forecast` events (detector `model:E3:gb`) and adds a threat-type estimate to incident reports: 1,351 events, 574 incidents.
- Tests: `tests/test_ml_models.py` (5). Full suite 117 passed.

## Results
- Forecast: gradient boosting beat the linear trend by +0.20 recall and +102 minutes of lead; LSTM lower than gradient boosting. Breakdown: on pure cooling failure the gain is lead time (about 130 against 35-70 minutes); the pooled recall gain comes largely from frozen-sensor trips.
- Anomaly detection: rules win on 6 of 8 scenarios; Isolation Forest better only on silence (+12 points, probably an operating-point effect); the autoencoder finds 94-97 % of spoofing and route deviation without any rule.
- Threat type: Random Forest macro F1 0.88 against 0.61 for the fixed mapping; ablation shows no leak through trip length.

## Open
- One LSTM configuration was tried; "not adopted" means not better in that configuration.
- Everything is simulated; models are advisory and never replace rule checks.
- Docker and containers running. Nothing committed.
