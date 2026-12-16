"""E1 - profile the current (V3) data per product. Writes docs/enhancement/results/E1_profile.json and .md."""
import json
import numpy as np, pandas as pd
from common import *

df = observations()
rows = []
for (pid, name), g in df.groupby(['product_id', 'name']):
    t = g['temperature_c']
    lo, hi = g['temp_min_celsius'].iloc[0], g['temp_max_celsius'].iloc[0]
    out = ((t < lo) | (t > hi))
    rows.append({
        'product_id': pid, 'name': name, 'range_c': f'{lo} to {hi}', 'batches': g['batch_id'].nunique(), 'readings': len(g),
        'temp_mean': t.mean(), 'temp_sd': t.std(), 'temp_p05': t.quantile(.05), 'temp_p50': t.quantile(.5), 'temp_p95': t.quantile(.95),
        'temp_min': t.min(), 'temp_max': t.max(), 'lag1_acf_3h': lag1_autocorr_by_group(g, 'temperature_c', 'batch_id'),
        'share_outside_range': out.mean(),
        'hum_mean': g['humidity_pct'].mean(), 'hum_sd': g['humidity_pct'].std(),
        'light_median': g['light_lux'].median(), 'light_p95': g['light_lux'].quantile(.95),
        'shock_median': g['shock_g'].median(), 'shock_p95': g['shock_g'].quantile(.95), 'shock_max': g['shock_g'].max()})
per_product = pd.DataFrame(rows)

# Excursion structure: runs of consecutive out-of-range readings (3-hour spacing)
runs = []
for _, g in df.groupby('batch_id'):
    t, lo, hi = g['temperature_c'].to_numpy(), g['temp_min_celsius'].iloc[0], g['temp_max_celsius'].iloc[0]
    flag = (t < lo) | (t > hi); n = 0
    for f in flag:
        if f: n += 1
        elif n: runs.append(n); n = 0
    if n: runs.append(n)
runs = np.array(runs) if runs else np.array([0])

# Shipments: duration, great-circle distance, implied speed (route length is >= great-circle distance)
S, F = table('Shipment'), table('Facility')
f = F.set_index('location_id')[['gps_lat', 'gps_lng']]
S = S.join(f.add_prefix('o_'), on='origin_location').join(f.add_prefix('d_'), on='destination_loc')
S['hours'] = (pd.to_datetime(S.arrived_at) - pd.to_datetime(S.departed_at)).dt.total_seconds() / 3600
S['km'] = haversine_km(S.o_gps_lat, S.o_gps_lng, S.d_gps_lat, S.d_gps_lng)
S['kmh'] = S.km / S.hours
ship = {'shipments': len(S), 'hours_p05': S.hours.quantile(.05), 'hours_median': S.hours.median(), 'hours_p95': S.hours.quantile(.95),
        'km_p05': S.km.quantile(.05), 'km_median': S.km.median(), 'km_p95': S.km.quantile(.95),
        'kmh_median': S.kmh.replace([np.inf], np.nan).median(), 'kmh_p05': S.kmh.quantile(.05), 'kmh_p95': S.kmh.quantile(.95),
        'zero_distance_shipments': int((S.km < 0.01).sum()), 'hours_distinct_values': sorted(S.hours.round(2).unique().tolist())[:15]}
summary = {'readings': len(df), 'batches_with_readings': int(df.batch_id.nunique()),
           'spacing_hours': sorted(df.groupby('batch_id').timestamp.diff().dropna().dt.total_seconds().div(3600).unique().tolist()),
           'excursion_run_lengths_readings': {'count': int(len(runs)), 'mean': float(runs.mean()), 'median': float(np.median(runs)), 'max': int(runs.max())},
           'shipments': ship}
RESULTS.mkdir(parents=True, exist_ok=True)
json.dump({'per_product': per_product.round(4).to_dict('records'), **summary}, open(RESULTS / 'E1_profile.json', 'w'), indent=1, default=float)
pd.set_option('display.width', 250)
print(per_product.round(3).to_string()); print(json.dumps(summary, indent=1, default=float))
