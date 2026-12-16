"""E8 - compare the ERSL penalty (days = severity weight x 3) with the shelf life an Arrhenius model says is used up by the same
thermal event. Sensitivity analysis on cited assumptions; it does not prove which penalty is 'right'.
Arrhenius acceleration vs reference storage temperature: AF = exp(Ea/R * (1/Tref - 1/T)); aging lost = (AF-1) x duration.
Ea 83.144 kJ/mol is the USP <1079> default (verified 2026-12-15); products' own Ea values are in the Product table."""
import json, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from experiments.common import *

R = 8.314
SEV = {'low': 1, 'medium': 2, 'high': 4, 'critical': 8}
def lost_days(temp_c, hours, tref_c, ea):
    af = np.exp(ea / R * (1 / (tref_c + 273.15) - 1 / (np.asarray(temp_c, float) + 273.15)))
    return (af - 1) * hours / 24

ev = table('Sensor_Breach_Event'); br = table('BRPE_Result'); batch = table('Batch'); prod = table('Product').set_index('product_id')
th = ev[ev.event_type == 'thermal_breach'].copy()
th['hours'] = th.breach_duration_min / 60; th['measured'] = th.measured_value.astype(float)
th['penalty_days'] = th.severity.map(SEV) * 3
# link the event to a product through a batch assessed on it; keep events with one unambiguous product
link = br.dropna(subset=['source_event_id']).merge(batch[['batch_id', 'product_id']], left_on='assessed_batch_id', right_on='batch_id')
pm = link.groupby('source_event_id').product_id.agg(lambda s: s.mode().iloc[0]).rename('product_id'); th = th.join(pm, on='event_id')
th['ea'] = th.product_id.map(lambda p: float(prod.loc[p, 'mkt_activation_energy']) if p in prod.index else 83144.0)
th['tref'] = th.product_id.map(lambda p: (float(prod.loc[p, 'temp_min_celsius']) + float(prod.loc[p, 'temp_max_celsius'])) / 2 if p in prod.index else 5.0)
th['arrhenius_days'] = lost_days(th.measured, th.hours, th.tref, th.ea)
th['arrhenius_default_ea'] = lost_days(th.measured, th.hours, th.tref, 83144.0)
th['hi'] = th.product_id.map(lambda p: float(prod.loc[p, 'temp_max_celsius']) if p in prod.index else 8.0)
cold = th[th.measured < th.tref]   # below the set point: freezing damage is a different mechanism, Arrhenius does not apply
th = th[(th.measured > th.hi) & th.arrhenius_days.notna()]
sev = th.groupby('severity').agg(events=('event_id', 'size'), measured_c=('measured', 'median'), hours=('hours', 'median'), penalty_days=('penalty_days', 'first'),
                                  arrhenius_days_median=('arrhenius_days', 'median'), arrhenius_days_p95=('arrhenius_days', lambda x: x.quantile(.95)))
sev['penalty_over_arrhenius_median'] = sev.penalty_days / sev.arrhenius_days_median
print(sev.round(3).to_string())
# Sensitivity: which penalty per severity unit would match the Arrhenius loss on average (least squares through origin on weight)?
w = th.severity.map(SEV).to_numpy(float); y = th.arrhenius_days.to_numpy(float)
fit = float((w * y).sum() / (w * w).sum())
# Same on generated cooling-failure trips: loss accumulated over true breach samples
tr = pd.read_csv(ROOT / 'data/generated/synthetic_trips_v1/trips.csv', dtype={'product_id': str}); rd = pd.read_csv(ROOT / 'data/generated/synthetic_trips_v1/readings.csv')
cf = tr[tr.scenario.isin(['cooling_failure', 'door_tamper'])]; rows = []
for _, t in cf.iterrows():
    g = rd[rd.trip_id == t.trip_id]; p = prod.loc[t.product_id]; lo, hi = float(p.temp_min_celsius), float(p.temp_max_celsius); ref = (lo + hi) / 2
    out = g[(g.temp_true_c > hi) | (g.temp_true_c < lo)]
    if len(out): rows.append({'scenario': t.scenario, 'hours_out': len(out) / 6, 'max_c': out.temp_true_c.max(), 'arrhenius_days': float(lost_days(g.temp_true_c.to_numpy(), 1 / 6, ref, float(p.mkt_activation_energy)).sum())})
gt = pd.DataFrame(rows)
res = {'thermal_events_used_warm': int(len(th)), 'thermal_events_excluded_cold': int(len(cold)), 'cold_events_by_severity': cold.severity.value_counts().to_dict(), 'per_severity': sev.round(4).reset_index().to_dict('records'), 'penalty_per_severity_unit_matching_arrhenius_least_squares_days': fit,
       'current_penalty_per_unit_days': 3,
       'generated_trips_with_breach': {k: {'trips': int(len(v)), 'arrhenius_days_median': float(v.arrhenius_days.median()), 'arrhenius_days_p95': float(v.arrhenius_days.quantile(.95)), 'hours_out_median': float(v.hours_out.median())} for k, v in gt.groupby('scenario')}}
json.dump(res, open(RESULTS / 'E8_shelf_life.json', 'w'), indent=1, default=float); print(json.dumps(res, indent=1, default=float))
