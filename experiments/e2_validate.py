"""E2 - validate generated data. Compares normal generated readings (subsampled to the V3 3-hour spacing) with normal V3
readings, per product group, then checks sensitivity of cooling-failure outcomes to assumed parameters.
Writes docs/enhancement/results/E2_validation.json."""
import json, sys, copy
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from experiments.common import *
from synthetic import generator as G
from synthetic.params import P

SEEDS = [20261215 + i for i in range(10)]   # >=10 seeds (experiment plan, common protocol)
v3 = observations()
bad = v3.assign(o=(v3.temperature_c < v3.temp_min_celsius) | (v3.temperature_c > v3.temp_max_celsius)).groupby('batch_id').o.any()
v3n = v3[v3.batch_id.map(~bad)].copy()
v3n['grp'] = np.where(v3n.temp_min_celsius < 0, 'frozen (-20 to -15)', 'refrigerated (2 to 8)')

def normal_sample(seed):
    r, t, _ = G.generate(seed, ROOT / 'work' / f'e2_seed_{seed}')
    prod = table('Product').set_index('product_id')
    t['grp'] = np.where(t.product_id.map(lambda p: float(prod.loc[p, 'temp_min_celsius'])) < 0, 'frozen (-20 to -15)', 'refrigerated (2 to 8)')
    r = r.merge(t[['trip_id', 'grp']], on='trip_id')
    r = r[(r.label == 'normal') & r.trip_id.isin(t[t.scenario == 'normal'].trip_id)]
    return r[r.step % 18 == 0].copy()    # 18 steps x 10 min = the 3-hour spacing of V3

def acf3h(df, col):
    return lag1_autocorr_by_group(df, col, 'trip_id' if 'trip_id' in df else 'batch_id')

signals = [('temperature_c', 'temp_obs_c'), ('humidity_pct', 'humidity_obs_pct'), ('light_lux', 'light_obs_lux'), ('shock_g', 'shock_obs_g')]
rows = []
for seed in SEEDS:
    g = normal_sample(seed)
    for grp, ref in v3n.groupby('grp'):
        gg = g[g.grp == grp]
        for vc, gc in signals:
            if vc != 'temperature_c' and grp.startswith('frozen'): continue   # non-temperature signals are pooled; report once
            a, b = ref[vc].to_numpy(), gg[gc].dropna().to_numpy()
            rows.append({'seed': seed, 'group': grp, 'signal': vc, 'ks': ks_statistic(a, b), 'mean_v3': a.mean(), 'mean_gen': b.mean(), 'sd_v3': a.std(ddof=1), 'sd_gen': b.std(ddof=1),
                         'p95_v3': np.percentile(a, 95), 'p95_gen': np.percentile(b, 95), 'max_v3': a.max(), 'max_gen': b.max(),
                         'acf3h_v3': lag1_autocorr_by_group(ref, vc, 'batch_id'), 'acf3h_gen': lag1_autocorr_by_group(gg.dropna(subset=[gc]).rename(columns={gc: vc}), vc, 'trip_id')})
R = pd.DataFrame(rows)
agg = R.groupby(['group', 'signal']).agg(ks_mean=('ks', 'mean'), ks_sd=('ks', 'std'), mean_v3=('mean_v3', 'first'), mean_gen=('mean_gen', 'mean'), sd_v3=('sd_v3', 'first'), sd_gen=('sd_gen', 'mean'),
        p95_v3=('p95_v3', 'first'), p95_gen=('p95_gen', 'mean'), max_v3=('max_v3', 'first'), max_gen=('max_gen', 'max'), acf3h_v3=('acf3h_v3', 'first'), acf3h_gen=('acf3h_gen', 'mean')).round(4)
agg['ks_ci95'] = (1.96 * R.groupby(['group', 'signal']).ks.std() / np.sqrt(len(SEEDS))).round(4)
print(agg.to_string())

# Sensitivity: share of cooling-failure trips whose true temperature leaves the range, as assumptions change
def breach_share(overrides, seeds=SEEDS[:5]):
    saved = copy.deepcopy({k: P[k]['value'] for k in overrides})
    for k, v in overrides.items(): P[k]['value'] = v
    try:
        out = []
        for s in seeds:
            _, t, _ = G.generate(s, ROOT / 'work' / 'e2_sens')
            c = t[t.scenario == 'cooling_failure']; out.append(c.first_true_breach_step.notna().mean())
        return float(np.mean(out)), float(np.std(out, ddof=1))
    finally:
        for k, v in saved.items(): P[k]['value'] = v
sens = {'baseline': breach_share({})}
for amb in (25, 35, 40): sens[f'ambient_mean={amb}'] = breach_share({'ambient_mean_c': amb})
for f in (0.5, 2.0): sens[f'box_tau x{f}'] = breach_share({'box_tau_h': {k: v * f for k, v in P['box_tau_h']['value'].items()}})
for tau in (15, 60): sens[f'control_tau={tau}min'] = breach_share({'control_tau_min': tau})
print({k: (round(m, 3), round(s, 3)) for k, (m, s) in sens.items()})
json.dump({'seeds': SEEDS, 'comparison': agg.reset_index().to_dict('records'), 'sensitivity_cooling_failure_breach_share': {k: {'mean': m, 'sd': s} for k, (m, s) in sens.items()}},
          open(RESULTS / 'E2_validation.json', 'w'), indent=1, default=float)
