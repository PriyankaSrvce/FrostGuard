"""E7 - sensitivity of integrity score (CPIS) tiers to weights and tier cut-offs. No potency ground truth exists, so this is a
sensitivity analysis: how many batch decisions change if the weights or cut-offs were somewhat different?
Part A uses the 500 stored V3 CPIS stress values. Part B uses stresses accumulated on generated trips (backend.analytics.update_stress)."""
import json, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from experiments.common import *
from backend.analytics import risk_tier, update_stress, FACTORS

SEEDS = [20261215 + i for i in range(10)]
TIERS = ['compromised', 'assess', 'monitor', 'intact']
CUTS = (0.25, 0.50, 0.75)
def tier_idx(score, cuts=CUTS):
    return np.searchsorted(np.array(cuts), score, side='right')   # 0 compromised .. 3 intact; score==cut goes up, as in risk_tier

def sensitivity(S, W, label):
    """S: n x 5 stresses, W: n x 5 baseline weights (rows sum to 1)."""
    base = 1 - (S * W).sum(1); bt = tier_idx(base)
    out = {'label': label, 'batches': len(S), 'baseline_tier_counts': {TIERS[i]: int((bt == i).sum()) for i in range(4)}}
    # weights: Dirichlet around baseline, concentration kappa (larger = smaller perturbation)
    res = {}
    for kappa in (20, 50, 100, 200):
        shares, nonint = [], []
        for seed in SEEDS:
            rng = np.random.default_rng(seed); ch = []; chn = []
            for _ in range(200):
                Wp = np.vstack([rng.dirichlet(kappa * w) for w in W])
                tp = tier_idx(1 - (S * Wp).sum(1)); diff = tp != bt
                ch.append(diff.mean()); chn.append(diff[bt < 3].mean() if (bt < 3).any() else np.nan)
            shares.append(np.mean(ch)); nonint.append(np.nanmean(chn))
        sd = np.std(shares, ddof=1)
        res[f'kappa={kappa}'] = {'share_changing_tier_mean': float(np.mean(shares)), 'ci95': float(1.96 * sd / np.sqrt(len(SEEDS))), 'share_changing_among_not_intact': float(np.nanmean(nonint))}
    out['weight_perturbation'] = res
    eq = np.full_like(W, 0.2); out['equal_weights_share_changing'] = float((tier_idx(1 - (S * eq).sum(1)) != bt).mean())
    out['cutoff_shift_share_changing'] = {f'{d:+.2f}': float((tier_idx(base, tuple(c + d for c in CUTS)) != bt).mean()) for d in (-0.10, -0.05, 0.05, 0.10)}
    return out

# ---- Part A: stored V3 stresses
cp, wc = table('CPIS_Result'), table('CPIS_Weight_Configuration')
batch = table('Batch')[['batch_id', 'product_id']]
cp = cp.merge(batch, on='batch_id').merge(wc, on='product_id')
S = cp[['thermal_stress', 'humidity_stress', 'light_stress', 'mechanical_stress', 'age_stress']].to_numpy(float)
W = cp[['thermal_weight', 'humidity_weight', 'light_weight', 'mechanical_weight', 'age_weight']].to_numpy(float)
recomputed = 1 - (S * W).sum(1)
A = sensitivity(S, W, 'V3 stored CPIS stresses'); A['formula_check_max_abs_diff_vs_stored'] = float(np.abs(recomputed - cp.cpis_value.astype(float).to_numpy()).max())
# ---- Part B: stresses accumulated along generated trips
trips = pd.read_csv(ROOT / 'data/generated/synthetic_trips_v1/trips.csv', dtype={'product_id': str}); rd = pd.read_csv(ROOT / 'data/generated/synthetic_trips_v1/readings.csv')
prod = table('Product').set_index('product_id'); wcm = wc.set_index('product_id')
rows_S, rows_W, meta = [], [], []
for tid, g in rd.groupby('trip_id'):
    tr = trips.loc[trips.trip_id == tid].iloc[0]; p = prod.loc[tr.product_id]
    pr = {k: float(p[k]) for k in ('temp_min_celsius', 'temp_max_celsius', 'humidity_max_pct', 'light_max_lux', 'vibration_max_g', 'nominal_shelf_days')}
    st = {f: 0.0 for f in FACTORS}
    for r in g.dropna(subset=['temp_obs_c']).itertuples():
        st = update_stress(st, {'temperature_c': r.temp_obs_c, 'humidity_pct': r.humidity_obs_pct, 'light_lux': r.light_obs_lux, 'shock_g': r.shock_obs_g}, pr, 10, 60)
    w = wcm.loc[tr.product_id]
    rows_S.append([st[f] for f in FACTORS]); rows_W.append([float(w[c]) for c in ('thermal_weight', 'humidity_weight', 'light_weight', 'mechanical_weight', 'age_weight')]); meta.append(tr.scenario)
B = sensitivity(np.array(rows_S), np.array(rows_W), 'generated trips (accumulated stress, observed readings)')
cp_b = 1 - (np.array(rows_S) * np.array(rows_W)).sum(1)
B['cpis_after_trip'] = pd.DataFrame({'s': meta, 'c': cp_b}).groupby('s').c.agg(['min', 'median', 'max']).round(4).to_dict('index')
B['max_thermal_stress'] = float(np.array(rows_S)[:, 0].max())
B['by_scenario_baseline_tier'] = pd.crosstab(pd.Series(meta, name='scenario'), pd.Series([TIERS[i] for i in tier_idx(1 - (np.array(rows_S) * np.array(rows_W)).sum(1))], name='tier')).to_dict('index')
def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    return None if isinstance(o, float) and o != o else o
json.dump(clean({'A_v3': A, 'B_generated_trips': B, 'seeds': SEEDS}), open(RESULTS / 'E7_weights_tiers.json', 'w'), indent=1, default=float)
print(json.dumps(clean({'B_cpis': B['cpis_after_trip'], 'max_thermal': B['max_thermal_stress']}), indent=1))
