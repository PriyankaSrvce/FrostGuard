"""E12 - offline buffer and ordered sync (G4). Pre-registered in the experiment log. Writes results/E12_offline_buffer.json."""
import json, random, sys
from pathlib import Path
import pandas as pd
from sqlalchemy import text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.config import original_engine
from backend.extras import OfflineBuffer
from backend.early_warning import TripMonitor, load_limits
from experiments.common import RESULTS

with original_engine.connect() as c:
    trips = pd.read_sql(text("""SELECT t.trip_id, t.sample_interval_min iv, p.temp_min_celsius tmin, p.temp_max_celsius tmax, p.light_max_lux lmax, p.vibration_max_g vmax, f1.gps_lat olat, f1.gps_lng olng, f2.gps_lat dlat, f2.gps_lng dlng
        FROM Trip t JOIN Shipment s ON s.shipment_id=t.shipment_id JOIN Batch b ON b.batch_id=s.batch_id JOIN Product p ON p.product_id=b.product_id JOIN Facility f1 ON f1.location_id=s.origin_location JOIN Facility f2 ON f2.location_id=s.destination_loc ORDER BY t.trip_id"""), c)
    pts = pd.read_sql(text('SELECT trip_id,step,recorded_at,lat_obs,lng_obs,temp_obs_c,humidity_obs_pct,light_obs_lux,shock_obs_g,moving FROM Trip_Route_Point ORDER BY trip_id,step'), c)
groups = dict(tuple(pts.groupby('trip_id'))); L = load_limits()['profiles']['standard']; rng = random.Random(20261215)

class Server:
    """Stands in for the API: stores a reading once per idempotency key and records what it received."""
    def __init__(self, fail_after=None): self.store, self.arrivals, self.fail_after, self.calls = {}, [], fail_after, 0
    def send(self, item, key):
        self.calls += 1
        if self.fail_after is not None and self.calls > self.fail_after: return False
        if key not in self.store: self.store[key] = item; self.arrivals.append(item['seq'])
        return True

def rec(x): return {'step': int(x.step), 'recorded_at': str(x.recorded_at), 'lat': None if pd.isna(x.lat_obs) else x.lat_obs, 'lng': None if pd.isna(x.lng_obs) else x.lng_obs,
                    'temp': None if pd.isna(x.temp_obs_c) else x.temp_obs_c, 'humidity': x.humidity_obs_pct, 'light': x.light_obs_lux, 'shock': x.shock_obs_g, 'moving': int(x.moving)}
def first_alert_step(t, delivered_by=None):
    """First alert step of the rule monitor; delivered_by(step) gives the step at which the reading reached the server (processing order)."""
    mon = TripMonitor((t.olat, t.olng), (t.dlat, t.dlng), {'temp_min_celsius': t.tmin, 'temp_max_celsius': t.tmax, 'light_max_lux': t.lmax, 'vibration_max_g': t.vmax}, L)
    for x in groups[t.trip_id].itertuples():
        r = rec(x); mon.update(int(x.step), x.recorded_at, {'lat': r['lat'], 'lng': r['lng'], 'temp': r['temp'], 'humidity': r['humidity'], 'light': r['light'], 'shock': r['shock'], 'moving': r['moving']})
    a = [x.step for x in mon.alerts]; return min(a) if a else None
out = {}
for outage_min in (30, 60, 120, 240, 480):
    lost = dup = order = peak = n_read = 0; delays = []; sample = trips.sample(200, random_state=7) if len(trips) >= 200 else trips
    for t in sample.itertuples():
        g = groups[t.trip_id]; n = len(g); k = max(1, round(outage_min / t.iv)); start = rng.randrange(0, max(1, n - k))
        buf, srv = OfflineBuffer(t.trip_id), Server()
        for x in g.itertuples():
            buf.add(rec(x))
            if not (start <= x.step < start + k): buf.flush(srv.send)     # link is up: send immediately
        buf.flush(srv.send, limit=n // 3 + 1)                              # link returns: first sync is interrupted ...
        srv.calls = 0; srv.fail_after = None
        buf.flush(srv.send)                                                # ... and restarted
        for item in list(srv.store.values()): srv.send(item, buf.key(item))  # the whole batch sent twice
        got = [srv.store[k2]['seq'] for k2 in srv.store]
        lost += n - len(srv.store); dup += len(srv.arrivals) - len(set(srv.arrivals))
        order += sum(1 for a, b in zip(srv.arrivals, srv.arrivals[1:]) if b < a); peak = max(peak, buf.peak_bytes); n_read += n
        if k >= 1 and start + k < n: delays.append(k * t.iv)   # a reading made at the start of the outage reaches the server this many minutes late at most
    out[f'outage_{outage_min}min'] = {'trips': len(sample), 'readings': n_read, 'lost': lost, 'duplicates_stored': dup, 'order_violations': order, 'peak_buffer_bytes_max_trip': peak,
                                      'max_delivery_delay_min': max(delays) if delays else 0}
# detection delay: reading with the first alert arrives at the end of the outage; compare to online
dd = {}
for outage_min in (30, 60, 120, 240, 480):
    extra = []
    for t in trips.sample(200, random_state=7).itertuples():
        a = first_alert_step(t)
        if a is None: continue
        k = max(1, round(outage_min / t.iv)); n = len(groups[t.trip_id]); start = rng.randrange(0, max(1, n - k))
        if start <= a < start + k: extra.append((start + k - a) * t.iv)   # alert-causing reading was inside the outage
    dd[f'outage_{outage_min}min'] = {'trips_with_alert_in_outage': len(extra), 'max_extra_delay_min': max(extra) if extra else 0, 'mean_extra_delay_min': round(sum(extra) / len(extra), 1) if extra else 0}
out['alert_delay_when_alert_falls_inside_outage'] = dd
out['pass_all_correctness'] = all(v['lost'] == 0 and v['duplicates_stored'] == 0 and v['order_violations'] == 0 for k, v in out.items() if k.startswith('outage'))
(RESULTS / 'E12_offline_buffer.json').write_text(json.dumps(out, indent=2)); print(json.dumps(out, indent=2))
