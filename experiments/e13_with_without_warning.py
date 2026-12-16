"""E13 - with and without early warning (G7). Pre-registered in the experiment log. Writes results/E13_with_without_warning.json."""
import json, statistics, sys
from pathlib import Path
import numpy as np, pandas as pd
from sqlalchemy import text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.config import original_engine
from experiments.common import RESULTS

with original_engine.connect() as c:
    t = pd.read_sql(text("""SELECT t.trip_id, t.scenario, t.sample_interval_min iv, t.first_true_breach_step fb, b.quantity_current q, p.temp_min_celsius tmin, p.temp_max_celsius tmax,
        (h.product_id IS NOT NULL) hv, (SELECT MIN(detected_step) FROM Threat_Event e WHERE e.trip_id=t.trip_id AND e.incident_id IS NOT NULL) first_alert,
        (SELECT MIN(detected_step) FROM Threat_Event e WHERE e.trip_id=t.trip_id AND e.incident_id IS NOT NULL AND e.detector LIKE 'model:%') first_model
        FROM Trip t JOIN Shipment s ON s.shipment_id=t.shipment_id JOIN Batch b ON b.batch_id=s.batch_id JOIN Product p ON p.product_id=b.product_id LEFT JOIN High_Value_Product h ON h.product_id=p.product_id"""), c)
    pts = pd.read_sql(text('SELECT trip_id,step,temp_obs_c FROM Trip_Route_Point ORDER BY trip_id,step'), c)
lim = t.set_index('trip_id')[['tmin', 'tmax']]
first_obs = {}
for k, g in pts.groupby('trip_id'):
    lo, hi = lim.loc[k]; bad = g[(g.temp_obs_c < lo) | (g.temp_obs_c > hi)]
    first_obs[k] = int(bad.step.iloc[0]) if len(bad) else None
t['first_obs'] = t.trip_id.map(first_obs)
b = t[t.fb.notna()].copy(); b['fb'] = b.fb.astype(int)
def lead(col): return ((b.fb - b[col]) * b.iv).where(b[col].notna())     # minutes before the true breach; NaN = never alerted
b['lead_without'] = lead('first_obs'); b['lead_with'] = lead('first_alert')
def summ(s):
    v = s.dropna(); q = statistics.quantiles(v, n=4) if len(v) > 1 else [np.nan] * 3
    return {'alerted': int(len(v)), 'of': int(len(s)), 'warned_before_breach': int((v > 0).sum()), 'median_lead_min': float(v.median()), 'q1': q[0], 'q3': q[2]}
out = {'trips_with_true_breach': len(b), 'without_early_warning': summ(b.lead_without), 'with_early_warning': summ(b.lead_with)}
curve = []
for R in range(0, 241, 15):
    out_row = {'response_min': R}
    for name, col in (('without', 'lead_without'), ('with', 'lead_with')):
        ok = b[col] >= R if R else b[col] > 0
        out_row[f'trips_{name}'] = int(ok.sum()); out_row[f'doses_{name}'] = int(b.q[ok].sum())
    curve.append(out_row)
out['curve'] = curve; out['doses_total_breaching_trips'] = int(b.q.sum())
no_b = t[t.fb.isna()]
out['false_alarms'] = {'trips_without_breach': len(no_b), 'with_any_alert': int(no_b.first_alert.notna().sum()), 'by_scenario': {k: [int(len(g)), int(g.first_alert.notna().sum())] for k, g in no_b.groupby('scenario')}}
out['attacks_with_no_temperature_breach'] = {k: {'trips': int(len(g)), 'alerted_with_rules_or_model': int(g.first_alert.notna().sum()), 'alerted_by_original_system': int(g.first_obs.notna().sum())}
                                             for k, g in no_b.groupby('scenario') if k != 'normal'}
out['model_only_earlier'] = {'trips_where_model_forecast_is_the_first_alert': int(((b.first_model == b.first_alert) & b.first_model.notna()).sum())}
(RESULTS / 'E13_with_without_warning.json').write_text(json.dumps(out, indent=2, default=float)); print(json.dumps(out, indent=2, default=float))
