"""E3 - forecast a temperature breach within 120 minutes. Pre-registered in docs/enhancement/04_experiment_log.md. Writes results/E3_forecast.json."""
import json, math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from experiments.common import RESULTS
from ml.data import load_trips, split_ids, SEEDS
from ml.features import forecast_features, forecast_sequences, forecast_labels, FEATURE_NAMES
from ml.models import fit_lstm_classifier, predict_lstm

FA_BUDGET = 0.05; BIG = -1e6

def trend_score(X, w_col):
    s, mh, ml_ = X[:, w_col], X[:, 0], X[:, 1]
    steps = np.where(s > 1e-9, mh / np.maximum(s, 1e-9), np.where(s < -1e-9, ml_ / np.maximum(-s, 1e-9), np.inf))
    return np.where(np.isfinite(steps), -steps, BIG)

def cutoff(trip_max_normal):
    s = np.sort(trip_max_normal)[::-1]; m = int(math.floor(FA_BUDGET * len(s)))
    return float(np.nextafter(s[m], np.inf)) if m < len(s) else float(s.min())

def trip_alert(scores, trip, c):
    """first sample with score >= c and not yet in true breach; None if no alert"""
    b = trip.first_breach; lim = trip.n if b is None else b
    idx = np.nonzero(scores[:lim] >= c)[0]; return int(idx[0]) if len(idx) else None

def evaluate(trips, S, c):
    rows = []
    for t in trips:
        a = trip_alert(S[t.trip_id], t, c); b = t.first_breach
        rows.append({'scenario': t.scenario, 'alert': a is not None, 'breach': b is not None, 'warned': (a is not None) if b is not None else None, 'lead': None if (a is None or b is None) else (b - a) * 10})
    return pd.DataFrame(rows)

def summarize(df):
    br = df[df.breach]; seen = br[br.scenario != 'door_tamper']; door = br[br.scenario == 'door_tamper']; nor = df[df.scenario == 'normal']
    f = lambda d, k: float(d[k].mean()) if len(d) else float('nan')
    return {'recall_seen': f(seen, 'warned'), 'median_lead_seen': float(seen.lead.median()) if seen.lead.notna().any() else float('nan'), 'recall_door_tamper': f(door, 'warned'),
            'median_lead_door': float(door.lead.median()) if door.lead.notna().any() else float('nan'), 'false_alarm_normal': f(nor, 'alert'), 'n_breach_seen': len(seen), 'n_normal': len(nor),
            'by_scenario': {sc: {'trips': int(len(g)), 'warned': float(g.warned.mean()), 'median_lead': float(g.lead.median()) if g.lead.notna().any() else None} for sc, g in br.groupby('scenario')}}

results = {}
for seed in SEEDS:
    t0 = time.time(); T = load_trips(seed); tr_ids, va_ids, te_ids = split_ids(T.keys(), seed)
    feats = {k: forecast_features(v) for k, v in T.items()}; seqs = {}
    lab = {k: forecast_labels(v) for k, v in T.items()}
    train = [T[k] for k in sorted(tr_ids) if T[k].scenario != 'door_tamper']      # door tamper is the unseen variant
    val = [T[k] for k in sorted(va_ids)]; test = [T[k] for k in sorted(te_ids)]
    Xtr = np.vstack([feats[t.trip_id][lab[t.trip_id][1]] for t in train]); ytr = np.concatenate([lab[t.trip_id][0][lab[t.trip_id][1]] for t in train])
    gb = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, class_weight='balanced', random_state=seed).fit(Xtr, ytr)
    Str = np.concatenate([forecast_sequences(t)[lab[t.trip_id][1]] for t in train]); lstm = fit_lstm_classifier(Str, ytr.astype(float), seed)
    scores = {}
    for name in ('B0', 'B1', 'B2_3', 'B2_6', 'B2_12', 'M1', 'M2'): scores[name] = {}
    for t in val + test:
        X = feats[t.trip_id]; k = t.trip_id
        scores['B0'][k] = np.where((np.minimum(X[:, 0], X[:, 1]) < 0), 1.0, 0.0)           # observed breach
        scores['B1'][k] = -np.minimum(X[:, 0], X[:, 1])                                   # closeness to a limit
        for w, col in ((3, 2), (6, 3), (12, 4)): scores[f'B2_{w}'][k] = trend_score(X, col)
        scores['M1'][k] = gb.predict_proba(X)[:, 1]; scores['M2'][k] = predict_lstm(lstm, forecast_sequences(t))
    res = {}
    for name in scores:
        if name == 'B0':
            c = 0.5
        else:
            c = cutoff(np.array([scores[name][t.trip_id][:(t.first_breach or t.n)].max() for t in val if t.scenario == 'normal']))
        res[name] = {'cutoff': c, 'val': summarize(evaluate(val, scores[name], c)), 'test': summarize(evaluate(test, scores[name], c))}
    # choose the trend window on validation: highest recall on seen breach trips at the false-alarm budget
    best = max(('B2_3', 'B2_6', 'B2_12'), key=lambda n: (res[n]['val']['recall_seen'], res[n]['val']['median_lead_seen']))
    res['B2'] = {**res[best], 'window': best}; results[seed] = res
    print(seed, {k: (round(v['test']['recall_seen'], 2), round(v['test']['median_lead_seen'], 0), round(v['test']['false_alarm_normal'], 2)) for k, v in res.items() if k in ('B0', 'B1', 'B2', 'M1', 'M2')}, f'{time.time() - t0:.0f}s', flush=True)

def agg(f):
    v = np.array([f(results[s]) for s in SEEDS], float); v = v[~np.isnan(v)]
    return None if not len(v) else {'mean': float(v.mean()), 'ci95': float(1.96 * v.std(ddof=1) / math.sqrt(len(v))) if len(v) > 1 else None}
methods = ['B0', 'B1', 'B2', 'M1', 'M2']
summary = {m: {k: agg(lambda r, m=m, k=k: r[m]['test'][k]) for k in ('recall_seen', 'median_lead_seen', 'recall_door_tamper', 'median_lead_door', 'false_alarm_normal')} for m in methods}
paired = {f'{a}_minus_{b}': {k: agg(lambda r, a=a, b=b, k=k: r[a]['test'][k] - r[b]['test'][k]) for k in ('recall_seen', 'median_lead_seen', 'recall_door_tamper')} for a, b in (('B2', 'B1'), ('M1', 'B2'), ('M2', 'M1'), ('M2', 'B2'))}
sc_all = sorted({sc for s in SEEDS for m in methods for sc in results[s][m]['test']['by_scenario']})
by_sc = {m: {sc: {'warned': agg(lambda r, m=m, sc=sc: r[m]['test']['by_scenario'].get(sc, {}).get('warned', float('nan'))), 'median_lead': agg(lambda r, m=m, sc=sc: r[m]['test']['by_scenario'].get(sc, {}).get('median_lead') or float('nan'))} for sc in sc_all} for m in methods}
json.dump({'seeds': SEEDS, 'fa_budget': FA_BUDGET, 'summary': summary, 'paired_differences': paired, 'by_scenario': by_sc, 'b2_window_choice': {str(s): results[s]['B2']['window'] for s in SEEDS},
           'per_seed': {str(s): {m: {'cutoff': results[s][m]['cutoff'], 'test': results[s][m]['test']} for m in methods} for s in SEEDS}}, open(RESULTS / 'E3_forecast.json', 'w'), indent=1, default=float)
f = lambda d: '-' if d is None else f"{d['mean']:.2f}" + (f"±{d['ci95']:.2f}" if d.get('ci95') is not None else '')
for m in methods: print(m, {k: f(v) for k, v in summary[m].items()})
for k, v in paired.items(): print(k, {a: f(b) for a, b in v.items()})
