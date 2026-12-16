"""Threat-type features and the fixed rule mapping used as the baseline in E5 (and by the Random Forest at run time)."""
import numpy as np
from backend.early_warning import TripMonitor, RULES, load_limits

CLASSES = ['normal', 'cooling_failure', 'door_tamper', 'route_deviation', 'signal_silence', 'frozen_sensor', 'replay', 'location_spoof', 'accident']
LIM = load_limits()['profiles']['standard']

def run_monitor(t):
    m = TripMonitor(t.origin, t.dest, {'temp_min_celsius': t.lo, 'temp_max_celsius': t.hi, 'light_max_lux': t.light_limit, 'vibration_max_g': t.shock_limit}, LIM)
    first = {}
    for i in range(t.n):
        for a in m.update(i, '', {'lat': t.lat[i], 'lng': t.lng[i], 'temp': t.temp[i], 'humidity': t.hum[i], 'light': t.light[i], 'shock': t.shock[i], 'moving': t.moving[i]}):
            first.setdefault(a.rule, i)
    return m, first

def features(t, m, first):
    f = []
    for r in RULES + ('temperature_out_of_range',):
        f += [1.0 if r in first else 0.0, first.get(r, t.n) / t.n, m.stats.get(r, 0.0)]
    T = t.temp[~np.isnan(t.temp)]; w = t.hi - t.lo
    f += [t.n, np.isnan(t.temp).sum(), (T.max() - t.hi) / w if len(T) else 0, (t.lo - T.min()) / w if len(T) else 0, t.insulation_high, t.passive, w, len(first)]
    return f

def rule_class(first):
    s = set(first)
    for rule, cls in (('speed_jump', 'location_spoof'), ('route_deviation', 'route_deviation'), ('replayed_readings', 'replay'), ('frozen_sensor', 'frozen_sensor'), ('signal_silence', 'signal_silence'),
                      ('door_light_persistent', 'door_tamper'), ('impact', 'accident'), ('temperature_out_of_range', 'cooling_failure')):
        if rule in s: return cls
    return 'normal'

