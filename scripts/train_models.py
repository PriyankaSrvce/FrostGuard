"""Train the models that experiments E3-E5 selected, on the canonical seed's train split, with cut-offs from its validation split, and write models/.
    python scripts/train_models.py
Selected: gradient boosting for the breach forecast (E3), Isolation Forest as a secondary data-quality score (E4), Random Forest for threat type (E5).
The LSTM models were tested and not selected (E3: lower recall than gradient boosting; E4: no better than rules)."""
import json, math, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import joblib, numpy as np, sklearn
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest, RandomForestClassifier
from ml.data import load_trips, split_ids, SEEDS
from ml.features import forecast_features, forecast_labels, anomaly_features
from ml.threat import run_monitor, features
from ml.runtime import MODELS

seed = SEEDS[0]; FA = 0.05
def cutoff(v):
    s = np.sort(v)[::-1]; m = int(math.floor(FA * len(s))); return float(np.nextafter(s[m], np.inf)) if m < len(s) else float(s.min())
T = load_trips(seed); tr_ids, va_ids, te_ids = split_ids(T.keys(), seed); MODELS.mkdir(exist_ok=True)
lab = {k: forecast_labels(v) for k, v in T.items()}; F = {k: forecast_features(v) for k, v in T.items()}
train = [T[k] for k in sorted(tr_ids) if T[k].scenario != 'door_tamper']; val_normal = [T[k] for k in sorted(va_ids) if T[k].scenario == 'normal']
gb = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, class_weight='balanced', random_state=seed).fit(np.vstack([F[t.trip_id][lab[t.trip_id][1]] for t in train]), np.concatenate([lab[t.trip_id][0][lab[t.trip_id][1]] for t in train]))
c_gb = cutoff([gb.predict_proba(F[t.trip_id])[:, 1][:(t.first_breach or t.n)].max() for t in val_normal])
train_n = [T[k] for k in sorted(tr_ids) if T[k].scenario == 'normal']
iso = IsolationForest(n_estimators=200, random_state=seed, n_jobs=1).fit(np.vstack([anomaly_features(t) for t in train_n]))
c_if = cutoff([(-iso.score_samples(anomaly_features(t))).max() for t in val_normal])
D = {}
for k in tr_ids: m, first = run_monitor(T[k]); D[k] = (features(T[k], m, first), T[k].scenario)
rf = RandomForestClassifier(n_estimators=300, class_weight='balanced', random_state=seed, n_jobs=1).fit([D[k][0] for k in sorted(tr_ids)], [D[k][1] for k in sorted(tr_ids)])
joblib.dump(gb, MODELS / 'forecast_gb.joblib'); joblib.dump(iso, MODELS / 'anomaly_if.joblib'); joblib.dump(rf, MODELS / 'threat_rf.joblib')
R = Path(__file__).resolve().parents[1] / 'docs/enhancement/results'
e3, e4, e5 = (json.load(open(R / f)) for f in ('E3_forecast.json', 'E4_anomaly.json', 'E5_classify.json'))
card = {'trained': str(datetime.date.today()), 'seed': seed, 'data': 'SIMULATED trips, generator 1.1.0; training uses the canonical seed train split only', 'sklearn': sklearn.__version__, 'numpy': np.__version__,
        'forecast': {'experiment': 'E3', 'model': 'HistGradientBoostingClassifier', 'target': 'true breach within 120 min', 'cutoff': c_gb, 'false_alarm_budget': FA, 'trained_on_trips': len(train),
                     'expected_test': {k: e3['summary']['M1'][k] for k in ('recall_seen', 'median_lead_seen', 'false_alarm_normal')}, 'not_selected': 'LSTM (E3): lower recall than gradient boosting; linear trend (E3): lower recall and lead'},
        'anomaly': {'experiment': 'E4', 'model': 'IsolationForest', 'role': 'secondary data-quality score; not used for alerts or the threat score', 'cutoff': c_if, 'false_alarm_budget': FA, 'trained_on_trips': len(train_n),
                    'expected_test_detect_signal_silence': e4['summary']['IF']['detect']['signal_silence'], 'not_selected': 'LSTM autoencoder (E4): no scenario beats the rules by 10 points'},
        'threat': {'experiment': 'E5', 'model': 'RandomForestClassifier', 'classes': list(rf.classes_), 'trained_on_trips': len(tr_ids), 'expected_test_macro_f1': e5['summary']['rf_macro_f1'], 'rule_baseline_macro_f1': e5['summary']['rules_macro_f1']},
        'warning': 'Simulated data only. Models never override the rule-based safety checks. joblib files are pickles: load only files you trained yourself.'}
json.dump(card, open(MODELS / 'model_card.json', 'w'), indent=1, default=float); print('forecast cutoff', round(c_gb, 3), 'anomaly cutoff', round(c_if, 3), 'classes', list(rf.classes_))
