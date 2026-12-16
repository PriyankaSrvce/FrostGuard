"""Synthetic trip generator. Physical model, scripted attacks, ground-truth labels.
Run: python -m synthetic.generator --seed 20261215 --out data/generated/synthetic_trips_v1
All parameters and their basis are in synthetic/params.py. GPS, movement and attacks are SIMULATED."""
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np, pandas as pd
from . import GENERATOR_VERSION
from .params import value as V, P
from .devices import vehicle_logger_id

ROOT = Path(__file__).resolve().parents[1]
EXPORTS = ROOT / 'data' / 'normalized' / 'exports'
DT_MIN = V('sample_interval_min'); DT_H = DT_MIN / 60
SCENARIOS = list(V('scenario_mix'))
MIN_ATTACK_TRIP_H = 4.0  # an attack needs time to unfold inside the trip

def _table(name):
    return pd.DataFrame(json.load(open(EXPORTS / f'{name}.json')))

def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(a))

def assign_scenarios(ids, seed, eligible=None):
    """Exact shares of each scenario among eligible trips, shuffled by seed (stratified, not independent draws).
    Trips too short for an attack to unfold (see MIN_ATTACK_TRIP_H) are always normal, so the normal share is above the stated mix."""
    eligible = list(ids) if eligible is None else list(eligible)
    mix = V('scenario_mix'); n = len(eligible)
    counts = {k: int(round(v * n)) for k, v in mix.items()}
    counts['normal'] += n - sum(counts.values())
    labels = [k for k, c in counts.items() for _ in range(c)]
    order = np.random.default_rng(seed).permutation(n)
    plan = {i: 'normal' for i in ids}
    plan.update({eligible[i]: labels[j] for j, i in enumerate(order)})
    return plan

def generate_trip(ship, prod, veh, org, dst, scenario, seed):
    rng = np.random.default_rng(np.random.SeedSequence([seed, int(ship['shipment_id'])]))
    lo, hi = float(prod['temp_min_celsius']), float(prod['temp_max_celsius']); tset = (lo + hi) / 2
    tau_box = V('box_tau_h').get(veh['insulation_rating'], V('box_tau_h')['medium'])
    gc = haversine_km(org['gps_lat'], org['gps_lng'], dst['gps_lat'], dst['gps_lng'])
    road_km = gc * V('road_circuity'); speed = V('road_speed_kmh_median') * math.exp(rng.normal(0, V('road_speed_sigma')))
    n_est = int(math.ceil(road_km / speed / DT_H * 1.15)) + 6
    # ---- scenario schedule (in sample steps) ----
    a = V('attack_onset_fraction'); onset = int(rng.uniform(a['low'], a['high']) * n_est); dur = 0
    if scenario != 'normal':
        d = {'cooling_failure': V('cooling_failure_duration_min'), 'frozen_sensor': V('cooling_failure_duration_min'),
             'replay': V('cooling_failure_duration_min'), 'door_tamper': V('door_tamper_duration_min'),
             'accident': V('accident_stop_min')}.get(scenario, V('attack_duration_min'))
        dur = max(1, int(rng.uniform(d['low'], d['high']) / DT_MIN))
    end = onset + dur
    hidden_failure = scenario in ('frozen_sensor', 'replay')
    forced_stop = scenario in ('door_tamper', 'accident')
    # ---- movement ----
    moving, door, cooling = [], [], []
    dist = 0.0; since_stop = 0.0; stop_left = 0; k = 0; progress = []
    while dist < road_km and k < 24 * 6 * 6:
        in_win = onset <= k < end
        if stop_left > 0:
            stop_left -= 1; mv = False
        elif forced_stop and in_win:
            mv = False
        elif since_stop >= V('planned_stop_every_h'):
            stop_left = max(1, int(V('planned_stop_min') / DT_MIN)) - 1; since_stop = 0.0; mv = False
        elif rng.random() < 1 - math.exp(-V('unplanned_stop_rate_per_h') * DT_H):
            stop_left = max(1, int(rng.lognormal(math.log(V('unplanned_stop_median_min')), 0.6) / DT_MIN)) - 1; mv = False
        else:
            mv = True
        if mv:
            dist = min(road_km, dist + speed * DT_H); since_stop += DT_H
        moving.append(mv); progress.append(dist / road_km)
        if scenario == 'door_tamper' and in_win and k >= onset + 1:
            frac = 1.0                                   # held open for the whole sample interval
        elif rng.random() < 1 - math.exp(-V('door_open_rate_per_h_transit') * DT_H):
            frac = min(1.0, V('door_open_min') / DT_MIN)  # routine opening: only part of the interval
        else:
            frac = 0.0
        door.append(frac)
        cooling.append(not ((scenario == 'cooling_failure' or hidden_failure) and in_win))
        k += 1
    n = len(moving); moving = np.array(moving); door = np.array(door, float); cooling = np.array(cooling); progress = np.array(progress)
    start = pd.Timestamp(ship['departed_at']); ts = start + pd.to_timedelta(np.arange(n) * DT_MIN, unit='m')
    # ---- temperature (true) ----
    phi = math.exp(-DT_MIN / V('control_tau_min')); sd = V('normal_temp_sd')
    hours = (ts.hour + ts.minute / 60).to_numpy()
    tamb = V('ambient_mean_c') + V('ambient_daily_amplitude_c') * np.sin(2 * math.pi * (hours - 9) / 24) + rng.normal(0, .3, n)
    temp = np.empty(n); dev = rng.normal(0, sd); t = tset + dev
    for i in range(n):
        if cooling[i]:
            dev = t - tset; dev = phi * dev + sd * math.sqrt(1 - phi ** 2) * rng.normal(); t = tset + dev
            if door[i] > 0:
                t += (tamb[i] - t) * (1 - math.exp(-DT_H * door[i] / V('door_inflow_tau_h')))
        else:
            t = tamb[i] - (tamb[i] - t) * math.exp(-DT_H / tau_box) + rng.normal(0, .05)
        temp[i] = t
    # ---- other sensors (true) ----
    hn, ln, sn = V('humidity_normal'), V('light_normal'), V('shock_normal'); dl = V('door_open_light_lux')
    seen = (door >= 1.0) | (rng.random(n) < door)   # a short opening is caught by the logger with probability = its share of the interval
    hum = rng.uniform(hn['low'], hn['high'], n) + seen * rng.uniform(5, 20, n)
    light = rng.uniform(ln['low'], ln['high'], n) + seen * rng.uniform(dl['low'], dl['high'], n)
    shock = rng.uniform(sn['low'], sn['high'], n)
    bump = rng.random(n) < 1 - math.exp(-V('road_shock_rate_per_h') * DT_H)
    shock += bump * np.minimum(4.0, V('road_shock_scale_g') * (1 + rng.pareto(2.5, n))) * moving
    if scenario == 'door_tamper':
        shock[onset:end] += rng.uniform(.3, 1.2, min(end, n) - onset) if onset < n else 0
    if scenario == 'accident' and onset < n:
        s = V('accident_shock_g'); shock[onset] += rng.uniform(s['low'], s['high'])
    # ---- position (true) ----
    lat0, lng0, lat1, lng1 = org['gps_lat'], org['gps_lng'], dst['gps_lat'], dst['gps_lng']
    lat = lat0 + (lat1 - lat0) * progress; lng = lng0 + (lng1 - lng0) * progress
    bearing = math.atan2((lng1 - lng0) * math.cos(math.radians(lat0)), lat1 - lat0)
    w = V('lateral_wander_km'); ph = math.exp(-DT_H / w['tau_h']); off = np.empty(n); o = 0.0
    for i in range(n):
        o = ph * o + w['sd'] * math.sqrt(1 - ph ** 2) * rng.normal(); off[i] = o
    if scenario == 'route_deviation':
        D = rng.uniform(V('deviation_offset_km')['low'], V('deviation_offset_km')['high']) * rng.choice([-1, 1]); ramp = 3
        for i in range(n):
            f = min(1.0, max(0.0, (i - onset) / ramp)) * min(1.0, max(0.0, (end - i) / ramp)) if onset <= i < end + ramp else 0.0
            off[i] += D * f
    nlat, nlng = -math.sin(bearing), math.cos(bearing)  # perpendicular unit vector in (north, east) terms
    lat_t = lat + off * nlat / 111.2; lng_t = lng + off * nlng / (111.2 * math.cos(math.radians(lat0)))
    # ---- observation layer ----
    gm = V('gps_noise_m') / 1000
    lat_o = lat_t + rng.normal(0, gm / 111.2, n); lng_o = lng_t + rng.normal(0, gm / (111.2 * math.cos(math.radians(lat0))), n)
    t_o, h_o, l_o, s_o = temp.copy(), hum.copy(), light.copy(), shock.copy()
    w_idx = np.arange(n); win = (w_idx >= onset) & (w_idx < end) & (scenario != 'normal')
    if scenario == 'signal_silence':
        for arr in (t_o, h_o, l_o, s_o, lat_o, lng_o): arr[win] = np.nan
    elif scenario == 'frozen_sensor' and onset < n:
        t_o[win] = t_o[onset - 1] if onset > 0 else t_o[onset]
    elif scenario == 'replay':
        lag = V('replay_lag_steps'); src = np.clip(w_idx[win] - lag, 0, None)
        for arr in (t_o, h_o, l_o, s_o): arr[win] = arr[src].copy()
    elif scenario == 'location_spoof':
        J = rng.uniform(V('location_spoof_offset_km')['low'], V('location_spoof_offset_km')['high']); ang = rng.uniform(0, 2 * math.pi)
        lat_o[win] += J * math.cos(ang) / 111.2; lng_o[win] += J * math.sin(ang) / (111.2 * math.cos(math.radians(lat0)))
    # benign dropouts (drawn last so earlier random streams are unchanged from 1.0.0); never inside an attack window
    start_p = 1 - math.exp(-V('dropout_rate_per_h') * DT_H); k = 0
    while k < n:
        if not win[k] and rng.random() < start_p:
            length = 1 + rng.geometric(1 / max(1.0, V('dropout_mean_samples'))) - 1
            for arr in (t_o, h_o, l_o, s_o, lat_o, lng_o): arr[k:k + length][~win[k:k + length]] = np.nan
            k += length
        k += 1
    t_o = np.round(t_o / V('logger_resolution_c')) * V('logger_resolution_c')
    label = np.where(win, scenario, 'normal')
    df = pd.DataFrame({
        'trip_id': f"TRIP-{int(ship['shipment_id']):05d}", 'step': w_idx, 'ts': ts, 'minutes_since_departure': w_idx * DT_MIN,
        'lat_true': lat_t, 'lng_true': lng_t, 'lat_obs': lat_o, 'lng_obs': lng_o,
        'temp_true_c': temp, 'temp_obs_c': t_o, 'humidity_obs_pct': h_o, 'light_obs_lux': l_o, 'shock_obs_g': s_o,
        'ambient_c': tamb, 'moving': moving, 'door_open_true': door > 0, 'cooling_on_true': cooling,
        'label': label, 'attack_active': win})
    df['true_breach'] = (df.temp_true_c < lo) | (df.temp_true_c > hi)
    df['device_id'] = vehicle_logger_id(veh['vehicle_id'])   # 1.2.0: one registered logger per vehicle (B13b); no random draw, so every other value is unchanged
    meta = {'trip_id': df.trip_id.iloc[0], 'shipment_id': int(ship['shipment_id']), 'batch_id': ship['batch_id'], 'product_id': str(prod['product_id']),
            'vehicle_id': str(veh['vehicle_id']), 'insulation': veh['insulation_rating'], 'origin': str(ship['origin_location']), 'destination': str(ship['destination_loc']),
            'departed_at': str(start), 'great_circle_km': round(gc, 2), 'road_km': round(road_km, 2), 'avg_speed_kmh': round(speed, 2), 'samples': n,
            'scenario': scenario, 'onset_step': onset if scenario != 'normal' else None, 'end_step': end if scenario != 'normal' else None,
            'first_true_breach_step': int(df.true_breach.idxmax()) if df.true_breach.any() else None}
    return df, meta

def generate(seed, out, limit=None):
    prod = _table('Product').set_index('product_id'); veh = _table('Vehicle').set_index('vehicle_id')
    fac = _table('Facility').set_index('location_id'); ships = _table('Shipment').sort_values('shipment_id', key=lambda s: s.astype(int))
    batch = _table('Batch').set_index('batch_id')
    if limit: ships = ships.head(limit)
    ids = ships.shipment_id.astype(int).tolist()
    def est_hours(r):
        o, d = fac.loc[r['origin_location']], fac.loc[r['destination_loc']]
        return haversine_km(o['gps_lat'], o['gps_lng'], d['gps_lat'], d['gps_lng']) * V('road_circuity') / V('road_speed_kmh_median')
    eligible = [int(r['shipment_id']) for _, r in ships.iterrows() if est_hours(r) >= MIN_ATTACK_TRIP_H]
    plan = assign_scenarios(ids, seed, eligible)
    frames, metas = [], []
    for _, s in ships.iterrows():
        pid = batch.loc[s['batch_id'], 'product_id']; sid = int(s['shipment_id'])
        df, m = generate_trip(s, {**prod.loc[pid].to_dict(), 'product_id': pid},
                              {**veh.loc[s['vehicle_id']].to_dict(), 'vehicle_id': s['vehicle_id']}, fac.loc[s['origin_location']], fac.loc[s['destination_loc']], plan[sid], seed)
        frames.append(df); metas.append(m)
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    readings = pd.concat(frames, ignore_index=True); trips = pd.DataFrame(metas)
    readings.to_csv(out / 'readings.csv', index=False, float_format='%.5f'); trips.to_csv(out / 'trips.csv', index=False)
    manifest = {'generator_version': GENERATOR_VERSION, 'seed': seed, 'trips': len(trips), 'readings': len(readings),
                'scenario_counts': trips.scenario.value_counts().to_dict(), 'source_tables': 'data/normalized/exports (Product, Vehicle, Facility, Shipment, Batch)',
                'parameters': P, 'note': 'SYNTHETIC. GPS, movement and attacks are simulated. Labels come from injected scenarios, not thresholds.',
                'files_sha256': {f: hashlib.sha256((out / f).read_bytes()).hexdigest() for f in ('readings.csv', 'trips.csv')}}
    json.dump(manifest, open(out / 'manifest.json', 'w'), indent=1, default=str)
    return readings, trips, manifest

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--seed', type=int, default=20261215); ap.add_argument('--out', default=str(ROOT / 'data/generated/synthetic_trips_v1'))
    ap.add_argument('--limit', type=int); a = ap.parse_args()
    r, t, m = generate(a.seed, a.out, a.limit); print(m['trips'], 'trips', m['readings'], 'readings', m['scenario_counts'])
