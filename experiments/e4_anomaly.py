"""E4 - fake-data and tamper detection: E6 rules vs Isolation Forest vs LSTM autoencoder. Pre-registered in the experiment log. Writes results/E4_anomaly.json."""
import json, math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from sklearn.ensemble import IsolationForest
from experiments.common import RESULTS
from ml.data import load_trips, split_ids, SEEDS
from ml.features import anomaly_features, anomaly_sequences
from ml.models import fit_autoencoder, reconstruction_error

FA = 0.05
e6 = json.load(open(RESULTS / 'E6_limits.json'))['per_seed']

def cutoff(vals):
    s = np.sort(vals)[::-1]; m = int(math.floor(FA * len(s))); return float(np.nextafter(s[m], np.inf)) if m < len(s) else float(s.min())

def evaluate(trips, S, c):
    rows = []
    for t in trips:
        s = S[t.trip_id]; o = t.onset
        before = (s[:o] >= c).any() if o is not None else (s >= c).any()
        after = np.nonzero(s[o:] >= c)[0] if o is not None else []
        rows.append({'scenario': t.scenario, 'false_alarm': bool(before), 'detected': (len(after) > 0) if o is not None else None, 'delay': (after[0] * 10) if len(after) else None})
    return pd.DataFrame(rows)

def summarize(df):
    nor = df[df.scenario == 'normal']; att = df[df.scenario != 'normal']
    return {'false_alarm_normal': float(nor.false_alarm.mean()), 'by_scenario': {sc: {'detect': float(g.detected.mean()), 'delay': float(g.delay.median()) if g.delay.notna().any() else None} for sc, g in att.groupby('scenario')}}

res = {}
for seed in SEEDS:
    t0 = time.time(); T = load_trips(seed); tr_ids, va_ids, te_ids = split_ids(T.keys(), seed)
    F = {k: anomaly_features(v) for k, v in T.items()}
    train_n = [T[k] for k in sorted(tr_ids) if T[k].scenario == 'normal']; val = [T[k] for k in sorted(va_ids)]; test = [T[k] for k in sorted(te_ids)]
    Xtr = np.vstack([F[t.trip_id] for t in train_n]); iso = IsolationForest(n_estimators=200, random_state=seed, n_jobs=1).fit(Xtr)
    ae = fit_autoencoder(np.concatenate([anomaly_sequences(t) for t in train_n]), seed)
    S = {'IF': {}, 'AE': {}}
    for t in val + test:
        S['IF'][t.trip_id] = -iso.score_samples(F[t.trip_id]); S['AE'][t.trip_id] = reconstruction_error(ae, anomaly_sequences(t))
    out = {}
    for m in S:
        c = cutoff(np.array([S[m][t.trip_id].max() for t in val if t.scenario == 'normal'])); out[m] = {'cutoff': c, 'test': summarize(evaluate(test, S[m], c))}
    r6 = e6[str(seed)]['standard']; out['R'] = {'test': {'false_alarm_normal': r6['test_false_alarm_rate_normal'], 'by_scenario': {sc: {'detect': v['detect_rate'], 'delay': v['median_delay_min']} for sc, v in r6['by_scenario'].items()}}}
    res[seed] = out; print(seed, {m: round(out[m]['test']['false_alarm_normal'], 3) for m in out}, f'{time.time() - t0:.0f}s', flush=True)

def agg(f):
    v = np.array([f(res[s]) for s in SEEDS], float); v = v[~np.isnan(v)]
    return None if not len(v) else {'mean': float(v.mean()), 'ci95': float(1.96 * v.std(ddof=1) / math.sqrt(len(v))) if len(v) > 1 else None}
scs = sorted({sc for s in SEEDS for sc in res[s]['R']['test']['by_scenario']})
g = lambda m, sc, k: (lambda r: r[m]['test']['by_scenario'].get(sc, {}).get(k) if r[m]['test']['by_scenario'].get(sc, {}).get(k) is not None else float('nan'))
summary = {m: {'false_alarm_normal': agg(lambda r, m=m: r[m]['test']['false_alarm_normal']), 'detect': {sc: agg(g(m, sc, 'detect')) for sc in scs}, 'delay': {sc: agg(g(m, sc, 'delay')) for sc in scs}} for m in ('R', 'IF', 'AE')}
paired = {f'{m}_minus_R': {sc: agg(lambda r, m=m, sc=sc: g(m, sc, 'detect')(r) - g('R', sc, 'detect')(r)) for sc in scs} for m in ('IF', 'AE')}
json.dump({'seeds': SEEDS, 'fa_budget': FA, 'summary': summary, 'paired_detect_minus_rules': paired, 'per_seed': {str(s): res[s] for s in SEEDS}}, open(RESULTS / 'E4_anomaly.json', 'w'), indent=1, default=float)
f = lambda d: '-' if d is None else f"{d['mean']:.2f}" + (f"±{d['ci95']:.2f}" if d.get('ci95') is not None else '')
for m in summary: print(m, 'FA', f(summary[m]['false_alarm_normal']), {sc: f(summary[m]['detect'][sc]) for sc in scs})
for k, v in paired.items(): print(k, {sc: f(x) for sc, x in v.items()})
