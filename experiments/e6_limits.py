"""E6 - derive early-warning limits from normal trips and test them on held-out trips. Protocol and criteria: docs/enhancement/04_experiment_log.md (pre-registered).
Writes backend/early_warning_limits.json (calibrated on the canonical seed) and docs/enhancement/results/E6_limits.json (all seeds)."""
import json, math, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from experiments.common import *
from synthetic import generator as G, GENERATOR_VERSION
from backend.early_warning import TripMonitor, RULES, threat_score

SEEDS = [20261215 + i for i in range(10)]; CANON = SEEDS[0]
TARGETS = {'standard': 0.01, 'strict': 0.05}
THREAT = [r for r in RULES if r != 'impact']   # impact is reported separately (see log: deviation from pre-registration)
TUNED = THREAT      # impact uses the product's own shock limit (spec), not a tuned value
INTEGER_RULES = {'long_stop', 'door_light_persistent', 'signal_silence', 'frozen_sensor', 'replayed_readings'}
PROD, FAC = table('Product').set_index('product_id'), table('Facility').set_index('location_id')

def run_dataset(seed, limits_by_trip=None):
    r, t, _ = G.generate(seed, ROOT / 'work' / f'e6_seed_{seed}')
    out = {}
    for tid, g in r.groupby('trip_id', sort=False):
        tr = t.loc[t.trip_id == tid].iloc[0]; o, d = FAC.loc[tr.origin], FAC.loc[tr.destination]
        mon = TripMonitor((o.gps_lat, o.gps_lng), (d.gps_lat, d.gps_lng), PROD.loc[tr.product_id], limits_by_trip)
        for x in g.itertuples():
            mon.update(int(x.step), x.ts, {'lat': x.lat_obs, 'lng': x.lng_obs, 'temp': x.temp_obs_c, 'humidity': x.humidity_obs_pct, 'light': x.light_obs_lux, 'shock': x.shock_obs_g, 'moving': x.moving})
        out[tid] = mon
    return t, out

def calibrate(stats, target, rule):
    """Weakest limit whose false-alarm share on the given normal trips is at most target."""
    s = np.sort(np.array(stats))[::-1]; m = int(math.floor(target * len(s)))
    if m >= len(s): return 1.0
    return float(s[m] + 1) if rule in INTEGER_RULES else float(np.nextafter(s[m], np.inf))

def split(trips, seed):
    ids = trips.trip_id.to_numpy().copy(); rng = np.random.default_rng(seed + 99); rng.shuffle(ids); n = len(ids)
    return set(ids[:n // 2]), set(ids[n // 2:3 * n // 4]), set(ids[3 * n // 4:])

def evaluate(trips, mons, limits, ids):
    rows = []
    for _, tr in trips[trips.trip_id.isin(ids)].iterrows():
        m = mons[tr.trip_id]; rule_alerts = [a for a in m.alerts if a.rule in THREAT]; imp = [a for a in m.alerts if a.rule == 'impact']
        onset = tr.onset_step if tr.scenario != 'normal' else None
        before = [a for a in rule_alerts if onset is None or a.step < onset]; after = [a for a in rule_alerts if onset is not None and a.step >= onset]
        first = min((a.step for a in after), default=None)
        row = {'trip_id': tr.trip_id, 'scenario': tr.scenario, 'false_alarm': bool(before), 'detected': bool(after) if onset is not None else None,
               'delay_min': None if first is None else (first - onset) * 10, 'rules': sorted({a.rule for a in after}),
               'fired_before': sorted({a.rule for a in before}), 'fired_all': sorted({a.rule for a in rule_alerts}),
               'impact_hit': bool([a for a in imp if onset is not None and a.step >= onset]), 'impact_any': bool(imp)}
        b = tr.first_true_breach_step
        row['breach'] = None if (pd.isna(b) or onset is None) else int(b)
        row['lead_min'] = None if (row['breach'] is None or first is None) else (row['breach'] - first) * 10
        rows.append(row)
    return pd.DataFrame(rows)

all_results, canonical = {}, None
for seed in SEEDS:
    trips, base = run_dataset(seed)                      # pass 1: largest statistic per rule per trip (no limits)
    tr_ids, va_ids, te_ids = split(trips, seed); normal = set(trips[trips.scenario == 'normal'].trip_id)
    profiles = {}
    for name, target in TARGETS.items():
        lim = {r: calibrate([base[t].stats[r] for t in tr_ids & normal], target, r) for r in TUNED}; lim['impact'] = 1.0
        profiles[name] = lim
    res = {}
    for name, lim in profiles.items():
        trips2, mons = run_dataset(seed, lim)            # pass 2: alerts with the calibrated limits
        va, te = evaluate(trips2, mons, lim, va_ids), evaluate(trips2, mons, lim, te_ids)
        # precision of each rule on validation: share of trips where it fired that were attacked and fired after onset
        prec = {}
        for r in THREAT:
            fired = va[va.fired_all.map(lambda x: r in x)]; hit = fired[fired.rules.map(lambda x: r in x)]
            prec[r] = float((len(hit) + 1) / (len(fired) + 2))   # add-one smoothing: no rule is ever scored as exactly 0 or 1
        def score(row): return threat_score(set(row.fired_all), prec)
        va_norm = va[va.scenario == 'normal'].apply(score, axis=1).to_numpy()
        s = np.sort(va_norm)[::-1]; m = int(math.floor(0.01 * len(s))); alert_score = float(np.nextafter(s[m], np.inf)) if m < len(s) and s[m] > 0 else 0.5
        te['score'] = te.apply(score, axis=1); te['alert_level'] = te.score >= alert_score
        att, nor = te[te.scenario != 'normal'], te[te.scenario == 'normal']
        by = {}
        for sc, g in att.groupby('scenario'):
            b = g[g.breach.notna()]
            by[sc] = {'trips': len(g), 'detect_rate': float(g.impact_hit.mean()) if sc == 'accident' else float(g.detected.mean()), 'impact_detect_rate': float(g.impact_hit.mean()), 'alert_level_rate': float(g.alert_level.mean()), 'median_delay_min': float(g.delay_min.median()) if g.delay_min.notna().any() else None,
                      'breach_trips': len(b), 'warned_before_breach': float((b.lead_min > 0).mean()) if len(b) else None, 'median_lead_min': float(b.lead_min.median()) if b.lead_min.notna().any() else None}
        res[name] = {'limits': lim, 'precision': prec, 'alert_score': alert_score, 'val_false_alarm_rate': float(va[va.scenario == 'normal'].false_alarm.mean()),
                     'test_false_alarm_rate_normal': float(nor.false_alarm.mean()), 'test_alert_level_rate_normal': float(nor.alert_level.mean()), 'test_false_alarm_per_rule': {**{r: float(nor.fired_all.map(lambda x: r in x).mean()) for r in THREAT}, 'impact': float(nor.impact_any.mean())},
                     'by_scenario': by, 'test_normal_trips': len(nor)}
        if seed == CANON: canonical = (name, lim, prec, alert_score)
    all_results[seed] = res
    print(seed, {n: round(res[n]['test_false_alarm_rate_normal'], 3) for n in res}, flush=True)

# aggregate across seeds
agg = {}
for name in TARGETS:
    scen = sorted({sc for s in SEEDS for sc in all_results[s][name]['by_scenario']})
    def stat(f):
        v = np.array([f(all_results[s][name]) for s in SEEDS], float); v = v[~np.isnan(v)]
        return None if len(v) == 0 else {'mean': float(v.mean()), 'ci95': float(1.96 * v.std(ddof=1) / math.sqrt(len(v))) if len(v) > 1 else None}
    agg[name] = {'false_alarm_normal': stat(lambda r: r['test_false_alarm_rate_normal']), 'alert_level_normal': stat(lambda r: r['test_alert_level_rate_normal']),
                 'limits_mean': {r: float(np.mean([all_results[s][name]['limits'][r] for s in SEEDS])) for r in RULES}, 'limits_sd': {r: float(np.std([all_results[s][name]['limits'][r] for s in SEEDS], ddof=1)) for r in RULES},
                 'by_scenario': {sc: {k: stat(lambda r, sc=sc, k=k: (r['by_scenario'].get(sc, {}).get(k) if r['by_scenario'].get(sc, {}).get(k) is not None else float('nan'))) for k in ('detect_rate', 'impact_detect_rate', 'alert_level_rate', 'median_delay_min', 'warned_before_breach', 'median_lead_min')} for sc in scen}}
json.dump({'seeds': SEEDS, 'targets': TARGETS, 'aggregate': agg, 'per_seed': {str(k): v for k, v in all_results.items()}}, open(RESULTS / 'E6_limits.json', 'w'), indent=1, default=float)
name, lim, prec, alert_score = canonical
profiles_out = {}
for n in TARGETS:
    r = all_results[CANON][n]; profiles_out[n] = {**r['limits'], 'alert_score': r['alert_score']}
json.dump({'meta': {'experiment': 'E6', 'calibrated_on_seed': CANON, 'generator_version': GENERATOR_VERSION, 'date': str(datetime.date.today()), 'targets': TARGETS,
                    'note': 'Limits are samples (10 min each) for run rules, km for route_deviation, km/h for speed_jump, a multiple of the product shock limit for impact. SIMULATED data.'},
           'profiles': profiles_out, 'precision': {n: all_results[CANON][n]['precision'] for n in TARGETS}}, open(ROOT / 'backend/early_warning_limits.json', 'w'), indent=1)
print(json.dumps(agg, indent=1, default=float))
