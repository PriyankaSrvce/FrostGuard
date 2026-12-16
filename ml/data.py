"""Load generated trips as per-trip arrays that contain ONLY what a vehicle device would report, plus ground truth kept apart for labels."""
import json
from dataclasses import dataclass
from pathlib import Path
import numpy as np, pandas as pd
from synthetic import generator as G

ROOT = Path(__file__).resolve().parents[1]; EXPORTS = ROOT / 'data/normalized/exports'
SEEDS = [20261215 + i for i in range(10)]

def _table(name):
    return pd.DataFrame(json.load(open(EXPORTS / f'{name}.json')))

@dataclass
class Trip:
    trip_id: str; scenario: str; onset: int | None; end: int | None; first_breach: int | None
    lo: float; hi: float; light_limit: float; shock_limit: float; insulation_high: float; passive: float
    origin: tuple; dest: tuple; start: pd.Timestamp
    temp: np.ndarray; hum: np.ndarray; light: np.ndarray; shock: np.ndarray; lat: np.ndarray; lng: np.ndarray; moving: np.ndarray
    true_breach: np.ndarray; label: np.ndarray; hours: np.ndarray
    @property
    def n(self): return len(self.temp)

def load_trips(seed):
    d = ROOT / 'work' / f'e6_seed_{seed}'
    if not (d / 'manifest.json').exists():
        G.generate(seed, d)
    r = pd.read_csv(d / 'readings.csv', parse_dates=['ts']); t = pd.read_csv(d / 'trips.csv', dtype={'origin': str, 'destination': str, 'product_id': str, 'vehicle_id': str})
    prod, fac, veh = _table('Product').set_index('product_id'), _table('Facility').set_index('location_id'), _table('Vehicle').set_index('vehicle_id')
    out = {}
    for tid, g in r.groupby('trip_id', sort=False):
        tr = t.loc[t.trip_id == tid].iloc[0]; p = prod.loc[tr.product_id]; v = veh.loc[tr.vehicle_id]; o, de = fac.loc[tr.origin], fac.loc[tr.destination]
        out[tid] = Trip(tid, tr.scenario, None if pd.isna(tr.onset_step) else int(tr.onset_step), None if pd.isna(tr.end_step) else int(tr.end_step),
                        None if pd.isna(tr.first_true_breach_step) else int(tr.first_true_breach_step),
                        float(p.temp_min_celsius), float(p.temp_max_celsius), float(p.light_max_lux), float(p.vibration_max_g),
                        float(v.insulation_rating == 'high'), float(v.refrigeration_type == 'passive'), (float(o.gps_lat), float(o.gps_lng)), (float(de.gps_lat), float(de.gps_lng)), g.ts.iloc[0],
                        g.temp_obs_c.to_numpy(float), g.humidity_obs_pct.to_numpy(float), g.light_obs_lux.to_numpy(float), g.shock_obs_g.to_numpy(float),
                        g.lat_obs.to_numpy(float), g.lng_obs.to_numpy(float), g.moving.to_numpy(bool), g.true_breach.to_numpy(bool), g.label.to_numpy(), (g.ts.dt.hour + g.ts.dt.minute / 60).to_numpy(float))
    return out

def split_ids(ids, seed):
    """Same whole-trip split as experiment E6: 50 % train, 25 % validation, 25 % test."""
    ids = np.array(sorted(ids)).copy(); rng = np.random.default_rng(seed + 99); rng.shuffle(ids); n = len(ids)
    return set(ids[:n // 2]), set(ids[n // 2:3 * n // 4]), set(ids[3 * n // 4:])
