"""E14 - the live simulation engine (synthetic/live.py) against the batch generator (synthetic/generator.py). Pre-registered in the experiment log.
Parts A and B need only the exported tables; part C needs the database (same environment as the app). Writes results/E14_live_engine.json."""
import json, math, statistics, sys, time
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from synthetic import generator as G
from synthetic.live import LiveTrip, DT_MIN
from synthetic.params import value as V
from backend.early_warning import TripMonitor, load_limits
from experiments.common import RESULTS, ks_statistic

SEED = 20261216
prod = G._table('Product').set_index('product_id'); veh = G._table('Vehicle').set_index('vehicle_id'); fac = G._table('Facility').set_index('location_id')
ships = G._table('Shipment'); batch = G._table('Batch').set_index('batch_id')
rng = np.random.default_rng(SEED)
def parts(s):
    pid = batch.loc[s['batch_id'], 'product_id']
    return {**prod.loc[pid].to_dict(), 'product_id': pid}, {**veh.loc[s['vehicle_id']].to_dict(), 'vehicle_id': s['vehicle_id']}, fac.loc[s['origin_location']], fac.loc[s['destination_loc']]
def est_h(s):
    o, d = fac.loc[s['origin_location']], fac.loc[s['destination_loc']]
    return G.haversine_km(o.gps_lat, o.gps_lng, d.gps_lat, d.gps_lng) * V('road_circuity') / V('road_speed_kmh_median')

def gen_trip(s, scenario, seed):
    p, v, o, d = parts(s); df, m = G.generate_trip(s, p, v, o, d, scenario, seed)
    return {'temp': df.temp_obs_c.to_numpy(float), 'hum': df.humidity_obs_pct.to_numpy(float), 'light': df.light_obs_lux.to_numpy(float), 'shock': df.shock_obs_g.to_numpy(float),
            'lat': df.lat_obs.to_numpy(float), 'lng': df.lng_obs.to_numpy(float), 'moving': df.moving.to_numpy(bool), 'true_breach': bool(df.true_breach.any()), 'ts': df.ts.astype(str).tolist()}, p, o, d

def live_trip(s, trigger, seed, onset_frac=None):
    p, v, o, d = parts(s)
    t = LiveTrip((o.gps_lat, o.gps_lng), (d.gps_lat, d.gps_lng), v['insulation_rating'], p['temp_min_celsius'], p['temp_max_celsius'], s['departed_at'], seed)
    if trigger:
        n_est = int(math.ceil(t.road_km / t.speed / (DT_MIN / 60) * 1.15)) + 6
        t.trigger(trigger, at_step=int(onset_frac * n_est))
    fr = []
    while True:
        f = t.step()
        if f['buffered']:   # power cut: the server receives nothing until power returns (server view, as in backend/simulation.py)
            f = {**f, **{k: None for k in ('temp', 'humidity', 'light', 'shock', 'lat', 'lng')}}
        fr.append(f)
        if f['arrived'] or len(fr) >= 24 * 6 * 6: break
    g = lambda k: np.array([np.nan if x[k] is None else x[k] for x in fr], float)
    lo, hi = float(p['temp_min_celsius']), float(p['temp_max_celsius'])
    return {'temp': g('temp'), 'hum': g('humidity'), 'light': g('light'), 'shock': g('shock'), 'lat': g('lat'), 'lng': g('lng'), 'moving': np.array([x['moving'] for x in fr]),
            'true_breach': any(not lo <= x['truth']['temp'] <= hi for x in fr), 'ts': [x['ts'] for x in fr]}, p, o, d

def pools(trips, sets):
    out = {'temp_minus_setpoint': [], 'humidity': [], 'light': [], 'shock': [], 'trip_samples': [], 'share_moving': [], 'share_no_reading': []}
    for tr, p in zip(trips, sets):
        # rounded to 0.01 so equal 0.1-step readings compare equal (5.3 and 5.300000000000001 were counted as different values in run 2)
        t = tr['temp'][~np.isnan(tr['temp'])]; out['temp_minus_setpoint'] += list(np.round(t - (p['temp_min_celsius'] + p['temp_max_celsius']) / 2, 2))
        for k, c in (('humidity', 'hum'), ('light', 'light'), ('shock', 'shock')): out[k] += list(tr[c][~np.isnan(tr[c])])
        out['trip_samples'].append(len(tr['temp'])); out['share_moving'].append(tr['moving'].mean()); out['share_no_reading'].append(np.isnan(tr['temp']).mean())
    return out

# ---- part A
sample = ships.sample(200, random_state=SEED).to_dict('records')
for s in sample: s['shipment_id'] = int(s['shipment_id'])
def run_gen(seed): r = [gen_trip(s, 'normal', seed) for s in sample]; return pools([x[0] for x in r], [x[1] for x in r])
live = [live_trip(s, None, SEED * 7 + s['shipment_id']) for s in sample]; L = pools([x[0] for x in live], [x[1] for x in live])
g0 = run_gen(SEED)
ref = {k: [] for k in L}
for i in range(10):
    a, b = run_gen(SEED + 100 + 2 * i), run_gen(SEED + 101 + 2 * i)
    for k in ref: ref[k].append(ks_statistic(a[k], b[k]))
partA = {k: {'ks_live_vs_generator': round(ks_statistic(L[k], g0[k]), 4), 'ks_generator_pairs_max': round(max(ref[k]), 4), 'ks_generator_pairs_median': round(statistics.median(ref[k]), 4),
             'pass': ks_statistic(L[k], g0[k]) <= max(ref[k]), 'mean_live': round(float(np.mean(L[k])), 4), 'mean_generator': round(float(np.mean(g0[k])), 4)} for k in L}
print('A', json.dumps(partA, indent=1))

# ---- part B
LIM = load_limits()['profiles']['standard']
OWN = {'cooling_failure': 'temperature_out_of_range', 'door_tamper': 'door_light_persistent', 'accident': 'impact', 'route_deviation': 'route_deviation', 'signal_silence': 'signal_silence',
       'location_spoof': 'speed_jump', 'frozen_sensor': 'frozen_sensor', 'replay': 'replayed_readings'}
LIVE_NAME = {'cooling_failure': 'cooling_failure', 'door_tamper': 'door_open', 'accident': 'accident', 'route_deviation': 'route_deviation', 'signal_silence': 'jamming',
             'location_spoof': 'gps_spoof', 'frozen_sensor': 'sensor_freeze', 'replay': 'replay'}
def fired(tr, p, o, d):
    m = TripMonitor((o.gps_lat, o.gps_lng), (d.gps_lat, d.gps_lng), p, LIM)
    for i in range(len(tr['temp'])):
        m.update(i, tr['ts'][i], {'lat': tr['lat'][i], 'lng': tr['lng'][i], 'temp': tr['temp'][i], 'humidity': tr['hum'][i], 'light': tr['light'][i], 'shock': tr['shock'][i], 'moving': tr['moving'][i]})
    return {a.rule for a in m.alerts}
eligible = [s for s in ships.to_dict('records') if est_h(s) >= G.MIN_ATTACK_TRIP_H]
for s in eligible: s['shipment_id'] = int(s['shipment_id'])
pick = [eligible[i] for i in rng.choice(len(eligible), 150, replace=False)]
partB = {}
for scen, own in OWN.items():
    rg = rl = bg = bl = 0
    for j, s in enumerate(pick):
        tr, p, o, d = gen_trip(s, scen, SEED + j); f = fired(tr, p, o, d); rg += own in f; bg += tr['true_breach']
        tr, p, o, d = live_trip(s, LIVE_NAME[scen], SEED * 3 + j, rng.uniform(V('attack_onset_fraction')['low'], V('attack_onset_fraction')['high'])); f = fired(tr, p, o, d); rl += own in f; bl += tr['true_breach']
    n = len(pick); pg, pl = rg / n, rl / n; se = math.sqrt(pg * (1 - pg) / n + pl * (1 - pl) / n); diff = pl - pg
    qg, ql = bg / n, bl / n; se2 = math.sqrt(qg * (1 - qg) / n + ql * (1 - ql) / n); d2 = ql - qg
    partB[scen] = {'rule': own, 'detected_generator': round(pg, 3), 'detected_live': round(pl, 3), 'diff_ci95': [round(diff - 1.96 * se, 3), round(diff + 1.96 * se, 3)], 'pass_detection': diff - 1.96 * se <= 0 <= diff + 1.96 * se,
                   'true_breach_generator': round(qg, 3), 'true_breach_live': round(ql, 3), 'breach_diff_ci95': [round(d2 - 1.96 * se2, 3), round(d2 + 1.96 * se2, 3)], 'pass_breach': d2 - 1.96 * se2 <= 0 <= d2 + 1.96 * se2}
    print(scen, partB[scen])
live_only = {}
for trig, rules in (('long_delay', ('long_stop',)), ('power_cut', ('signal_silence',))):
    hit = br = 0
    for j, s in enumerate(pick):
        tr, p, o, d = live_trip(s, trig, SEED * 5 + j, rng.uniform(.2, .7))
        f = fired(tr, p, o, d); hit += any(r in f for r in rules); br += tr['true_breach']
    live_only[trig] = {'rules': rules, 'detected': round(hit / len(pick), 3), 'true_breach': round(br / len(pick), 3)}
print('live only', live_only)
# ---- post-hoc (added after run 2, labelled as such): signal silence with 600 trips per engine, because run 2 failed it narrowly
post = {}
if '--posthoc-silence' in sys.argv:
    big = [eligible[i] for i in np.random.default_rng(SEED + 9).choice(len(eligible), 600, replace=len(eligible) < 600)]
    rg = rl = 0
    for j, s in enumerate(big):
        tr, p, o, d = gen_trip(s, 'signal_silence', SEED + 10000 + j); rg += 'signal_silence' in fired(tr, p, o, d)
        tr, p, o, d = live_trip(s, 'jamming', SEED * 11 + j, rng.uniform(.2, .7)); rl += 'signal_silence' in fired(tr, p, o, d)
    n = len(big); pg, pl = rg / n, rl / n; se = math.sqrt(pg * (1 - pg) / n + pl * (1 - pl) / n); diff = pl - pg
    expected = (V('attack_duration_min')['high'] - 10 * LIM['signal_silence']) / (V('attack_duration_min')['high'] - V('attack_duration_min')['low'])
    post = {'trips': n, 'detected_generator': round(pg, 3), 'detected_live': round(pl, 3), 'diff_ci95': [round(diff - 1.96 * se, 3), round(diff + 1.96 * se, 3)],
            'pass': diff - 1.96 * se <= 0 <= diff + 1.96 * se, 'expected_from_duration_range': round(expected, 3)}
    print('post-hoc', post)
out = {'posthoc_signal_silence': post, 'part_A_normal_trips': partA, 'part_B_scenarios': partB, 'live_only': live_only, 'trips_A': len(sample), 'trips_B_per_scenario': len(pick)}
(RESULTS / 'E14_live_engine.json').write_text(json.dumps(out, indent=2, default=lambda x: bool(x) if isinstance(x, np.bool_) else float(x)))
