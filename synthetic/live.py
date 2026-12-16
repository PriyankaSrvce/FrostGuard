"""Step-by-step version of the trip generator, for the live simulation (Phase 6, plan items A3 and A6).
Same physical model and the same parameters as synthetic/generator.py (values and sources in synthetic/params.py), but advanced one
sample at a time so that faults and attacks can be triggered while the trip runs. Agreement with the batch generator is checked by
experiment E14 (docs/enhancement/04_experiment_log.md). Everything this module produces is SIMULATED."""
import math
import numpy as np, pandas as pd
from .params import value as V
from .generator import haversine_km
from .devices import rogue_device_id

DT_MIN = V('sample_interval_min'); DT_H = DT_MIN / 60

# Triggers offered on the simulation screen. 'duration' names the parameter the length is drawn from (same ranges as the generator's scenarios).
TRIGGERS = {
    'cooling_failure': {'label': 'Cooling failure', 'group': 'fault', 'duration': 'cooling_failure_duration_min', 'scenario': 'cooling_failure'},
    'door_open':       {'label': 'Door held open', 'group': 'fault', 'duration': 'door_tamper_duration_min', 'scenario': 'door_tamper'},
    'accident':        {'label': 'Accident shock', 'group': 'fault', 'duration': 'accident_stop_min', 'scenario': 'accident'},
    'long_delay':      {'label': 'Long delay', 'group': 'fault', 'duration': 'long_delay_min', 'scenario': None},
    'power_cut':       {'label': 'Power cut', 'group': 'fault', 'duration': 'power_cut_min', 'scenario': None},
    'route_deviation': {'label': 'Route deviation (possible hijack)', 'group': 'attack', 'duration': 'attack_duration_min', 'scenario': 'route_deviation'},
    'jamming':         {'label': 'Signal jamming', 'group': 'attack', 'duration': 'attack_duration_min', 'scenario': 'signal_silence'},
    'gps_spoof':       {'label': 'GPS spoofing', 'group': 'attack', 'duration': 'attack_duration_min', 'scenario': 'location_spoof'},
    'sensor_freeze':   {'label': 'Frozen sensor hiding a cooling failure', 'group': 'attack', 'duration': 'cooling_failure_duration_min', 'scenario': 'frozen_sensor'},
    'replay':          {'label': 'Replayed readings hiding a cooling failure', 'group': 'attack', 'duration': 'cooling_failure_duration_min', 'scenario': 'replay'},
    # B13b (E15): a substitute device sends normal-looking readings while cooling is off. Live engine only, so the stored dataset is unchanged.
    'rogue_device':    {'label': 'Unknown device sending fake readings', 'group': 'attack', 'duration': 'cooling_failure_duration_min', 'scenario': None},
    'cloned_device':   {'label': "Device using another vehicle's id", 'group': 'attack', 'duration': 'cooling_failure_duration_min', 'scenario': None},
    'copied_device':   {'label': "Device copying this vehicle's own id (the registry cannot see this)", 'group': 'attack', 'duration': 'cooling_failure_duration_min', 'scenario': None},
}
DEVICE_SWAP = {'rogue_device', 'cloned_device', 'copied_device'}
COOLING_OFF = {'cooling_failure', 'power_cut', 'sensor_freeze', 'replay'} | DEVICE_SWAP   # the data attacks hide a real failure, as in the generator
FORCED_STOP = {'door_open', 'accident', 'long_delay'}
NO_LINK = {'power_cut'}           # readings recorded by the logger, sent later (offline buffer)
NO_DATA = {'jamming'}             # nothing reaches the server and nothing is stored


class LiveTrip:
    """One vehicle trip. lo/hi: the container set range (intersection of the loaded products' ranges); the set point is its midpoint, as in the generator."""

    def __init__(self, origin, dest, insulation, lo, hi, start, seed, device_id=None, other_device_id=None):
        """device_id: the vehicle's registered logger, reported with every reading (None = no device ids, as before B13b).
        other_device_id: a logger registered to another vehicle, used by the cloned_device attack."""
        self.seed, self.device_id, self.other_device_id = int(seed), device_id, other_device_id
        self.frng = np.random.default_rng(np.random.SeedSequence([int(seed), 3]))     # fake readings of substitute devices: own stream, so physics is unchanged
        self.rng = np.random.default_rng(np.random.SeedSequence([int(seed), 1]))      # physics
        self.trng = np.random.default_rng(np.random.SeedSequence([int(seed), 2]))     # trigger lengths and offsets: separate stream, so physics is unchanged by triggering
        self.o, self.d = (float(origin[0]), float(origin[1])), (float(dest[0]), float(dest[1]))
        self.lo, self.hi, self.tset = float(lo), float(hi), (float(lo) + float(hi)) / 2
        self.tau_box = V('box_tau_h').get(insulation, V('box_tau_h')['medium'])
        self.start = pd.Timestamp(start)
        gc = haversine_km(*self.o, *self.d); self.road_km = gc * V('road_circuity')
        self.speed = V('road_speed_kmh_median') * math.exp(self.rng.normal(0, V('road_speed_sigma')))
        self.bearing = math.atan2((self.d[1] - self.o[1]) * math.cos(math.radians(self.o[0])), self.d[0] - self.o[0])
        self.k = 0; self.dist = 0.0; self.since_stop = 0.0; self.stop_left = 0; self.arrived = False
        self.phi = math.exp(-DT_MIN / V('control_tau_min')); self.sd = V('normal_temp_sd')
        self.dev = self.rng.normal(0, self.sd); self.t = self.tset + self.dev
        self.off = 0.0; self.faults = []; self.history = []; self.dropout_left = 0

    # ---- triggers
    def trigger(self, kind, at_step=None, duration_steps=None):
        """Schedule a fault or attack from at_step (default: the next sample). The length is drawn from the parameter range unless given. Returns the fault."""
        if kind not in TRIGGERS: raise ValueError(f'unknown trigger {kind}')
        if any(f['kind'] == kind and f['start'] <= (self.k if at_step is None else at_step) < f['end'] for f in self.faults): raise ValueError(f'{kind} is already active')
        at = self.k if at_step is None else int(at_step)
        r = V(TRIGGERS[kind]['duration']); drawn = max(1, int(self.trng.uniform(r['low'], r['high']) / DT_MIN))   # always drawn, so a replay with stored lengths keeps the same random stream
        duration_steps = drawn if duration_steps is None else int(duration_steps)
        if duration_steps < 1: raise ValueError('duration must be at least one sample')
        f = {'kind': kind, 'start': at, 'end': at + int(duration_steps)}
        if kind == 'route_deviation':
            r = V('deviation_offset_km'); f['offset_km'] = float(self.trng.uniform(r['low'], r['high']) * self.trng.choice([-1, 1]))
        if kind == 'gps_spoof':
            r = V('location_spoof_offset_km'); f['jump_km'] = float(self.trng.uniform(r['low'], r['high'])); f['angle'] = float(self.trng.uniform(0, 2 * math.pi))
        if kind in DEVICE_SWAP:
            if kind == 'cloned_device' and not self.other_device_id: raise ValueError('cloned_device needs the id of a logger registered to another vehicle')
            f['device'] = {'rogue_device': rogue_device_id(self.seed, at), 'cloned_device': self.other_device_id, 'copied_device': self.device_id or 'DEV-UNKNOWN'}[kind]
        self.faults.append(f); return f

    def active(self, k=None):
        k = self.k if k is None else k
        return {f['kind'] for f in self.faults if f['start'] <= k < f['end']}

    # ---- one sample
    def step(self):
        rng, k = self.rng, self.k; act = self.active(k)
        # movement (same rules as the generator)
        if self.arrived:
            mv = False
        elif self.stop_left > 0:
            self.stop_left -= 1; mv = False
        elif act & FORCED_STOP:
            mv = False
        elif self.since_stop >= V('planned_stop_every_h'):
            self.stop_left = max(1, int(V('planned_stop_min') / DT_MIN)) - 1; self.since_stop = 0.0; mv = False
        elif rng.random() < 1 - math.exp(-V('unplanned_stop_rate_per_h') * DT_H):
            self.stop_left = max(1, int(rng.lognormal(math.log(V('unplanned_stop_median_min')), 0.6) / DT_MIN)) - 1; mv = False
        else:
            mv = True
        if mv:
            self.dist = min(self.road_km, self.dist + self.speed * DT_H); self.since_stop += DT_H
        progress = self.dist / self.road_km if self.road_km else 1.0
        if 'door_open' in act and any(f['kind'] == 'door_open' and f['start'] < k for f in self.faults if f['start'] <= k < f['end']):
            frac = 1.0                                   # opened after the vehicle has stopped: from the second sample of the window, as in the generator
        elif rng.random() < 1 - math.exp(-V('door_open_rate_per_h_transit') * DT_H):
            frac = min(1.0, V('door_open_min') / DT_MIN)
        else:
            frac = 0.0
        cooling = not (act & COOLING_OFF)
        ts = self.start + pd.Timedelta(minutes=k * DT_MIN); hour = ts.hour + ts.minute / 60
        tamb = V('ambient_mean_c') + V('ambient_daily_amplitude_c') * math.sin(2 * math.pi * (hour - 9) / 24) + rng.normal(0, .3)
        # temperature (true)
        if cooling:
            self.dev = self.t - self.tset; self.dev = self.phi * self.dev + self.sd * math.sqrt(1 - self.phi ** 2) * rng.normal(); self.t = self.tset + self.dev
            if frac > 0:
                self.t += (tamb - self.t) * (1 - math.exp(-DT_H * frac / V('door_inflow_tau_h')))
        else:
            self.t = tamb - (tamb - self.t) * math.exp(-DT_H / self.tau_box) + rng.normal(0, .05)
        # other sensors (true)
        hn, ln, sn, dl = V('humidity_normal'), V('light_normal'), V('shock_normal'), V('door_open_light_lux')
        seen = frac >= 1.0 or rng.random() < frac
        hum = rng.uniform(hn['low'], hn['high']) + seen * rng.uniform(5, 20)
        light = rng.uniform(ln['low'], ln['high']) + seen * rng.uniform(dl['low'], dl['high'])
        shock = rng.uniform(sn['low'], sn['high'])
        if rng.random() < 1 - math.exp(-V('road_shock_rate_per_h') * DT_H) and mv:
            shock += min(4.0, V('road_shock_scale_g') * (1 + rng.pareto(2.5)))
        if 'door_open' in act: shock += rng.uniform(.3, 1.2)
        if any(f['kind'] == 'accident' and f['start'] == k for f in self.faults):
            s = V('accident_shock_g'); shock += rng.uniform(s['low'], s['high'])
        # position (true)
        w = V('lateral_wander_km'); ph = math.exp(-DT_H / w['tau_h'])
        self.off = ph * self.off + w['sd'] * math.sqrt(1 - ph ** 2) * rng.normal(); off = self.off
        for f in self.faults:
            if f['kind'] == 'route_deviation' and f['start'] <= k < f['end'] + 3:
                off += f['offset_km'] * min(1.0, max(0.0, (k - f['start']) / 3)) * min(1.0, max(0.0, (f['end'] - k) / 3))
        lat = self.o[0] + (self.d[0] - self.o[0]) * progress; lng = self.o[1] + (self.d[1] - self.o[1]) * progress
        c0 = math.cos(math.radians(self.o[0]))
        lat_t = lat + off * -math.sin(self.bearing) / 111.2; lng_t = lng + off * math.cos(self.bearing) / (111.2 * c0)
        # observation layer
        gm = V('gps_noise_m') / 1000
        lat_o = lat_t + rng.normal(0, gm / 111.2); lng_o = lng_t + rng.normal(0, gm / (111.2 * c0))
        t_o, h_o, l_o, s_o = self.t, hum, light, shock
        for f in self.faults:
            if f['kind'] == 'gps_spoof' and f['start'] <= k < f['end']:
                lat_o += f['jump_km'] * math.cos(f['angle']) / 111.2; lng_o += f['jump_km'] * math.sin(f['angle']) / (111.2 * c0)
            if f['kind'] == 'sensor_freeze' and f['start'] <= k < f['end']:
                f.setdefault('frozen', self.history[-1]['temp'] if self.history and self.history[-1]['temp'] is not None else round(self.t, 1)); t_o = f['frozen']
            if f['kind'] == 'replay' and f['start'] <= k < f['end']:
                src = self.history[max(0, k - V('replay_lag_steps'))]
                t_o, h_o, l_o, s_o = (src['raw'][0], src['raw'][1], src['raw'][2], src['raw'][3])
        device = self.device_id
        swap = [f for f in self.faults if f['kind'] in DEVICE_SWAP and f['start'] <= k < f['end']]
        if swap:   # substitute device: normal-operation temperature process (same AR(1) as the controlled box) continuing from the last reported value
            f = max(swap, key=lambda x: x['start']); fr = self.frng
            if 'fdev' not in f: f['fdev'] = (self.history[-1]['raw'][0] if self.history else self.t) - self.tset
            f['fdev'] = self.phi * f['fdev'] + self.sd * math.sqrt(1 - self.phi ** 2) * fr.normal()
            t_o, h_o, l_o, s_o = self.tset + f['fdev'], fr.uniform(hn['low'], hn['high']), fr.uniform(ln['low'], ln['high']), fr.uniform(sn['low'], sn['high'])
            device = f['device']
        raw = (t_o, h_o, l_o, s_o)
        lost = bool(act & NO_DATA)
        # benign dropouts: never start inside a fault or attack window and are masked there, but a running one keeps counting down (as in the generator)
        if self.dropout_left > 0:
            self.dropout_left -= 1; dropped = True
        elif not act and rng.random() < 1 - math.exp(-V('dropout_rate_per_h') * DT_H):
            self.dropout_left = rng.geometric(1 / max(1.0, V('dropout_mean_samples'))) - 1; dropped = True
        else:
            dropped = False
        lost = lost or (dropped and not act)
        no_gps = bool(act & NO_LINK)
        res = V('logger_resolution_c')
        obs = {'temp': None if lost else round(round(t_o / res) * res, 2), 'humidity': None if lost else round(h_o, 3), 'light': None if lost else round(l_o, 3),
               'shock': None if lost else round(s_o, 4), 'lat': None if (lost or no_gps) else lat_o, 'lng': None if (lost or no_gps) else lng_o}
        if self.dist >= self.road_km and not self.arrived and k > 0: self.arrived = True
        frame = {'step': k, 'ts': ts.isoformat(), 'moving': bool(mv), 'progress': round(progress, 5), **obs, 'device': None if lost else device,
                 'truth': {'lat': lat_t, 'lng': lng_t, 'temp': round(self.t, 3), 'ambient': round(tamb, 2), 'door_open': frac > 0, 'cooling_on': cooling, 'device': self.device_id},
                 'active': sorted(act), 'buffered': no_gps and not lost, 'arrived': self.arrived, 'raw': raw}
        self.history.append(frame); self.k += 1
        return frame
