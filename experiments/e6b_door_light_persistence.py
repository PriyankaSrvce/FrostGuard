"""E6b - what would a door/light persistence of 1 sample cost? Door-tamper is the attack whose breach follows the first sign within minutes."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from experiments.common import *
from backend.early_warning import TripMonitor, load_limits

t = pd.read_csv(ROOT / 'data/generated/synthetic_trips_v1/trips.csv', dtype={'origin': str, 'destination': str, 'product_id': str}); r = pd.read_csv(ROOT / 'data/generated/synthetic_trips_v1/readings.csv')
PROD, FAC = table('Product').set_index('product_id'), table('Facility').set_index('location_id'); base = load_limits()['profiles']['standard']; out = {}
for N in (1, 2, 3):
    lim = {**{k: 1e9 for k in base}, 'door_light_persistent': float(N), 'impact': 1e9}; fa = []; tam = []
    for tid, g in r.groupby('trip_id', sort=False):
        tr = t.loc[t.trip_id == tid].iloc[0]
        if tr.scenario not in ('normal', 'door_tamper'): continue
        o, d = FAC.loc[tr.origin], FAC.loc[tr.destination]; m = TripMonitor((o.gps_lat, o.gps_lng), (d.gps_lat, d.gps_lng), PROD.loc[tr.product_id], lim)
        for x in g.itertuples(): m.update(int(x.step), x.ts, {'lat': x.lat_obs, 'lng': x.lng_obs, 'temp': x.temp_obs_c, 'humidity': x.humidity_obs_pct, 'light': x.light_obs_lux, 'shock': x.shock_obs_g, 'moving': x.moving})
        a = [x for x in m.alerts if x.rule == 'door_light_persistent']
        if tr.scenario == 'normal': fa.append(bool(a))
        else:
            first = min((x.step for x in a if x.step >= tr.onset_step), default=None)
            tam.append((first is not None, None if first is None or pd.isna(tr.first_true_breach_step) else (tr.first_true_breach_step - first) * 10))
    leads = [l for _, l in tam if l is not None]
    out[f'persistence={N}'] = {'normal_trips': len(fa), 'false_alarm_rate': float(np.mean(fa)), 'tamper_trips': len(tam), 'detect_rate': float(np.mean([d for d, _ in tam])), 'breach_trips_warned': len(leads), 'warned_before_breach': float(np.mean([l > 0 for l in leads])) if leads else None, 'median_lead_min': float(np.median(leads)) if leads else None}
json.dump(out, open(RESULTS / 'E6b_door_light_persistence.json', 'w'), indent=1); print(json.dumps(out, indent=1))
