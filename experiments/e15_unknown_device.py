"""E15 - unknown-device detection (plan item B13b). Pre-registered in docs/enhancement/04_experiment_log.md.
Part A reads the stored trips from the database (read-only; same environment as the app). Part B needs only the exported tables.
Writes results/E15_unknown_device.json. All trips and attacks are SIMULATED."""
import json, math, statistics, sys
from pathlib import Path
import numpy as np, pandas as pd
from sqlalchemy import text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from synthetic import generator as G
from synthetic.live import LiveTrip, DT_MIN
from synthetic.params import value as V
from synthetic.devices import vehicle_logger_id
from backend.early_warning import TripMonitor, load_limits
from backend.devices import DeviceRegistry
from experiments.common import RESULTS

SEED = 20261217
L = load_limits()

# ---------------------------------------------------------------- part A: stored trips (pipeline check)
from backend.config import original_engine
with original_engine.connect() as conn:
    trips = pd.read_sql(text("""SELECT t.trip_id, s.vehicle_id, (h.product_id IS NOT NULL) hv, p.temp_min_celsius, p.temp_max_celsius, p.light_max_lux, p.vibration_max_g,
        f1.gps_lat olat, f1.gps_lng olng, f2.gps_lat dlat, f2.gps_lng dlng FROM Trip t JOIN Shipment s ON s.shipment_id=t.shipment_id JOIN Batch b ON b.batch_id=s.batch_id
        JOIN Product p ON p.product_id=b.product_id LEFT JOIN High_Value_Product h ON h.product_id=p.product_id
        JOIN Facility f1 ON f1.location_id=s.origin_location JOIN Facility f2 ON f2.location_id=s.destination_loc ORDER BY t.trip_id"""), conn)
    pts = pd.read_sql(text('SELECT trip_id,step,recorded_at,lat_obs,lng_obs,temp_obs_c,humidity_obs_pct,light_obs_lux,shock_obs_g,moving,device_id FROM Trip_Route_Point ORDER BY trip_id,step'), conn)
    registry = DeviceRegistry([dict(r) for r in conn.execute(text('SELECT device_id, owner_kind, location_id, vehicle_id, status FROM Device_Registry')).mappings()])
groups = dict(tuple(pts.groupby('trip_id'))); unknown = 0; changed = 0
for t in trips.itertuples():
    lim = L['profiles']['strict' if t.hv else 'standard']; prod = {'temp_min_celsius': t.temp_min_celsius, 'temp_max_celsius': t.temp_max_celsius, 'light_max_lux': t.light_max_lux, 'vibration_max_g': t.vibration_max_g}
    a = TripMonitor((t.olat, t.olng), (t.dlat, t.dlng), prod, lim, device_check=lambda d, v=t.vehicle_id: registry.check(d, vehicle_id=v))
    b = TripMonitor((t.olat, t.olng), (t.dlat, t.dlng), prod, lim)
    for x in groups[t.trip_id].itertuples():
        r = {'lat': x.lat_obs, 'lng': x.lng_obs, 'temp': x.temp_obs_c, 'humidity': x.humidity_obs_pct, 'light': x.light_obs_lux, 'shock': x.shock_obs_g, 'moving': x.moving}
        a.update(int(x.step), x.recorded_at, {**r, 'device': x.device_id}); b.update(int(x.step), x.recorded_at, r)
    unknown += any(al.rule == 'unknown_device' for al in a.alerts)
    changed += [(al.rule, al.step) for al in a.alerts if al.rule != 'unknown_device'] != [(al.rule, al.step) for al in b.alerts]
partA = {'trips': len(trips), 'trips_with_unknown_device_alert': unknown, 'trips_whose_other_alerts_changed': changed}
print('A', partA)

# ---------------------------------------------------------------- part B: substitute devices (live engine)
prod = G._table('Product').set_index('product_id'); veh = G._table('Vehicle').set_index('vehicle_id'); fac = G._table('Facility').set_index('location_id')
ships = G._table('Shipment'); batch = G._table('Batch').set_index('batch_id')
reg = DeviceRegistry.for_vehicles(sorted(veh.index, key=int))
LIM = L['profiles']['standard']
rng = np.random.default_rng(SEED)

def est_h(s):
    o, d = fac.loc[s['origin_location']], fac.loc[s['destination_loc']]
    return G.haversine_km(o.gps_lat, o.gps_lng, d.gps_lat, d.gps_lng) * V('road_circuity') / V('road_speed_kmh_median')

def run(s, kind, seed, onset_frac):
    pid = batch.loc[s['batch_id'], 'product_id']; p = {**prod.loc[pid].to_dict(), 'product_id': pid}; v = str(s['vehicle_id'])
    o, d = fac.loc[s['origin_location']], fac.loc[s['destination_loc']]
    t = LiveTrip((o.gps_lat, o.gps_lng), (d.gps_lat, d.gps_lng), veh.loc[s['vehicle_id'], 'insulation_rating'], p['temp_min_celsius'], p['temp_max_celsius'], s['departed_at'], seed,
                 device_id=vehicle_logger_id(v), other_device_id=reg.other_vehicle_logger(v))
    n_est = int(math.ceil(t.road_km / t.speed / (DT_MIN / 60) * 1.15)) + 6; onset = int(onset_frac * n_est)
    f0 = t.trigger(kind, at_step=onset)
    fr = []
    while True:
        f = t.step(); fr.append(f)
        if f['arrived'] or len(fr) >= 24 * 6 * 6: break
    lo, hi = float(p['temp_min_celsius']), float(p['temp_max_celsius'])
    out = {'onset': onset, 'end': f0['end'], 'n': len(fr)}
    out['first_reading'] = next((f['step'] for f in fr if f['step'] >= onset and (f['temp'] is not None or f['lat'] is not None)), None)
    out['first_true_breach'] = next((f['step'] for f in fr if not lo <= f['truth']['temp'] <= hi), None)
    for pol, mode in (('P1', 'use'), ('P2', 'ignore')):
        m = TripMonitor((o.gps_lat, o.gps_lng), (d.gps_lat, d.gps_lng), p, LIM, device_check=lambda dv, vv=v: reg.check(dv, vehicle_id=vv), untrusted=mode)
        for f in fr:
            m.update(f['step'], f['ts'], {'lat': f['lat'], 'lng': f['lng'], 'temp': f['temp'], 'humidity': f['humidity'], 'light': f['light'], 'shock': f['shock'], 'moving': f['moving'], 'device': f['device']})
        first = {}
        for a in m.alerts: first.setdefault(a.rule, a.step)
        out[pol] = first
    return out

eligible = [s for s in ships.to_dict('records') if est_h(s) >= G.MIN_ATTACK_TRIP_H]
pick = [eligible[i] for i in rng.choice(len(eligible), 150, replace=False)]
VARIANTS = {'U_unregistered': 'rogue_device', 'O_other_vehicle': 'cloned_device', 'S_own_id_copy': 'copied_device'}
partB = {}
for name, kind in VARIANTS.items():
    res = [run(s, kind, SEED * 13 + j, rng.uniform(V('attack_onset_fraction')['low'], V('attack_onset_fraction')['high'])) for j, s in enumerate(pick)]
    n = len(res); breach = [r for r in res if r['first_true_breach'] is not None]
    row = {'trips': n, 'true_breach_share': round(len(breach) / n, 3)}
    for pol in ('P1', 'P2'):
        ud = [r for r in res if 'unknown_device' in r[pol]]
        delays = [r[pol]['unknown_device'] - r['first_reading'] for r in ud if r['first_reading'] is not None]
        other = lambda r: {k: s for k, s in r[pol].items() if k not in ('unknown_device',) and s >= r['onset']}
        any_other = [r for r in res if other(r)]
        before = lambda r, rules: any(st < r['first_true_breach'] for k, st in r[pol].items() if k in rules and st >= r['onset'])
        leads = [(r['first_true_breach'] - r[pol]['unknown_device']) * DT_MIN / 60 for r in breach if 'unknown_device' in r[pol] and r[pol]['unknown_device'] < r['first_true_breach']]
        counts = {}
        for r in any_other:
            for k in other(r): counts[k] = counts.get(k, 0) + 1
        row[pol] = {'unknown_device_detected': round(len(ud) / n, 3), 'delay_after_first_reading_samples': {'max': max(delays) if delays else None, 'median': statistics.median(delays) if delays else None},
                    'other_rule_after_onset': round(len(any_other) / n, 3), 'other_rules_fired_after_onset': dict(sorted(counts.items(), key=lambda kv: -kv[1])),
                    'detected_by_anything': round(sum(1 for r in res if 'unknown_device' in r[pol] or other(r)) / n, 3),
                    'breach_trips_warned_before_breach_by_unknown_device': round(sum(1 for r in breach if before(r, {'unknown_device'})) / len(breach), 3) if breach else None,
                    'breach_trips_warned_before_breach_by_other_rules': round(sum(1 for r in breach if before(r, set(r[pol]) - {'unknown_device', 'temperature_out_of_range'})) / len(breach), 3) if breach else None,
                    'breach_shown_on_temperature_line': round(sum(1 for r in breach if 'temperature_out_of_range' in r[pol]) / len(breach), 3) if breach else None,
                    'median_lead_hours': round(statistics.median(leads), 2) if leads else None}
    partB[name] = row
    print(name, json.dumps(row))
h = {'H1_U_and_O_detected_all_at_first_reading': all(partB[v]['P2']['unknown_device_detected'] == 1.0 and partB[v]['P2']['delay_after_first_reading_samples']['max'] == 0 for v in ('U_unregistered', 'O_other_vehicle')),
     'H2_S_never_detected_by_registry': partB['S_own_id_copy']['P2']['unknown_device_detected'] == 0.0,
     'H3_other_rules_under_P1_below_20pct': {v: partB[v]['P1']['other_rule_after_onset'] < 0.2 for v in partB},
     'H4_P2_never_fewer_detections_than_P1': all(partB[v]['P2']['detected_by_anything'] >= partB[v]['P1']['detected_by_anything'] for v in partB)}
print('hypotheses', h)
out = {'part_A_stored_trips': partA, 'part_B_substitute_device': partB, 'hypotheses': h, 'seed': SEED, 'profile': 'standard', 'note': 'SIMULATED attacks; perfect registry.'}
(RESULTS / 'E15_unknown_device.json').write_text(json.dumps(out, indent=2, default=lambda x: bool(x) if isinstance(x, np.bool_) else float(x)))
