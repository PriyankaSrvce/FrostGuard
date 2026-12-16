"""Live simulation (Phase 6, plan items A1-A7, G8). A session drives synthetic/live.py one sample at a time and runs, on what the server
would actually receive, the same checks as the rest of the system: early-warning rules (backend/early_warning.py, limits from E6),
the breach forecast and threat-type models (ml/runtime.py, chosen in E3 and E5), per-batch integrity score and shelf life
(backend/analytics.py), the offline buffer (G4), the nearest suitable facility (G1) and the device registry (B13b).
Nothing in a session is written to the database: batches, vehicles and facilities are read from it, all readings are SIMULATED."""
import json, math, threading, time, uuid
from collections import OrderedDict
from datetime import date, datetime
from pathlib import Path
import numpy as np, pandas as pd
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from backend.analytics import update_stress, cpis, FACTORS
from backend.config import ROOT, original_engine
from backend.early_warning import TripMonitor, load_limits, threat_score, incident_summary, Alert, ACTION, SEVERITY, POLICY_PRECISION
from backend.devices import DeviceRegistry
from backend.extras import OfflineBuffer, recommend, product_kind, reconcile, make_code
from synthetic.live import LiveTrip, TRIGGERS, DT_MIN
from synthetic.devices import vehicle_logger_id

SIM_START = '2024-06-30T08:00:00'   # simulated clock: the dataset's reference date, so batches are not yet expired (plan, "Things to keep in mind")
MAX_SESSIONS = 20                    # in-memory store, oldest dropped first: a demo server, not a multi-user service
MAX_STEPS = 24 * 6 * 6               # same safety cap as the generator (6 days of 10-minute samples)
ERSL_PENALTY_DAYS = 3                # same rule as live ingestion in backend/app.py (open question E8 in the decision log)
SCENARIO_DIR = ROOT / 'demo' / 'scenarios'
LEVELS = ('green', 'amber', 'red')

try:
    from ml.runtime import Models, MODELS, FORECAST_MESSAGE
    from ml.data import Trip
    from ml.features import forecast_features
    ML = Models() if (MODELS / 'model_card.json').exists() else None
except Exception:      # models are optional: rules always run
    ML = None


def check_load(vehicle, items):
    """items: [{batch_id, doses, quantity_current, product: {...limits, name}}]. Hard rules block; refrigeration mismatches only warn
    (the trip model does not simulate refrigeration types, decision log)."""
    errors, warnings = [], []
    if not items: errors.append('Load at least one batch.')
    total = sum(float(i['doses']) for i in items)
    for i in items:
        if not 0 < float(i['doses']) <= float(i['quantity_current']):
            errors.append(f"{i['batch_id']}: doses must be between 1 and the {int(i['quantity_current']):,} in stock.")
    if total > float(vehicle['max_load_vials']):
        errors.append(f"{int(total):,} doses exceed the vehicle capacity of {int(vehicle['max_load_vials']):,}.")
    lo = max((float(i['product']['temp_min_celsius']) for i in items), default=None); hi = min((float(i['product']['temp_max_celsius']) for i in items), default=None)
    if items and lo > hi:
        errors.append('These products need different temperatures and cannot share one compartment.')
    if items and lo is not None and lo <= hi:
        kind = product_kind(hi)
        if kind == 'cold' and vehicle['refrigeration_type'] == 'dry_ice': warnings.append('Dry ice is meant for frozen products; 2-8 °C vaccines risk freezing.')
        if kind == 'freezer' and vehicle['refrigeration_type'] == 'passive': warnings.append('A passive carrier holds frozen products only for a limited time.')
    if any(i.get('high_value') for i in items): warnings.append('High-value product on board: the strict early-warning profile is used.')
    return {'ok': not errors, 'errors': errors, 'warnings': warnings, 'total_doses': total, 'set_range': None if not items or lo > hi else [lo, hi]}


def _num(v):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else v


class SimSession:
    """One simulated trip. setup = {origin, destination, vehicle, items}; every value is a plain dict read from the database (or a test)."""

    def __init__(self, setup, seed=1, start=SIM_START, triggers=(), facilities=(), zones=(), used=None, limits=None, owner='', registry=None):
        self.id, self.owner, self.created = uuid.uuid4().hex, owner, time.time()
        self.setup, self.seed, self.start = setup, int(seed), str(start)
        o, d, v, items = setup['origin'], setup['destination'], setup['vehicle'], setup['items']
        load = check_load(v, items)
        if not load['ok']: raise ValueError(' '.join(load['errors']))
        self.lo, self.hi = load['set_range']
        self.light_lim = min(float(i['product']['light_max_lux']) for i in items); self.shock_lim = min(float(i['product']['vibration_max_g']) for i in items)
        self.high_value = any(i.get('high_value') for i in items); self.profile = 'strict' if self.high_value else 'standard'
        L = limits or load_limits(); self.lim, self.prec = L['profiles'][self.profile], L['precision'][self.profile]
        self.origin_ll, self.dest_ll = (float(o['gps_lat']), float(o['gps_lng'])), (float(d['gps_lat']), float(d['gps_lng']))
        vid = str(v['vehicle_id'])
        self.registry = registry or DeviceRegistry.for_vehicles([vid, 'OTHER' if vid != 'OTHER' else 'OTHER2'])   # without a database: this vehicle's logger and one other
        self.device = self.registry.logger_of(vid) or vehicle_logger_id(vid)
        self.trip = LiveTrip(self.origin_ll, self.dest_ll, v['insulation_rating'], self.lo, self.hi, start, seed, device_id=self.device, other_device_id=self.registry.other_vehicle_logger(vid))
        self.monitor = TripMonitor(self.origin_ll, self.dest_ll, {'temp_min_celsius': self.lo, 'temp_max_celsius': self.hi, 'light_max_lux': self.light_lim, 'vibration_max_g': self.shock_lim}, self.lim,
                                   device_check=lambda d: self.registry.check(d, vehicle_id=vid))
        self.buffer = OfflineBuffer(str(v['vehicle_id']))
        self.facilities, self.zones, self.used = list(facilities), list(zones), dict(used or {})
        self.triggers_used = []
        for t in triggers:
            self.add_trigger(t['kind'], t.get('start'), t.get('duration_steps'))
        self.obs = []            # what the server holds, indexed by step (None until received)
        self.level = 0; self.alerts = []; self.fired = []; self.forecast_fired = False; self.recommendation = None; self.threat_type = None
        self.last_fix = None; self.received = 0; self.done = False; self.hours = []
        self.batches = {i['batch_id']: {'stress': dict(i['baseline']), 'weights': i['weights'], 'excursions': 0, 'thermal': 0, 'last': None} for i in items}
        for b, s in self.batches.items(): s['last'] = self._assess(b, None, start)

    # ---- triggers
    def add_trigger(self, kind, at_step=None, duration_steps=None):
        f = self.trip.trigger(kind, at_step, duration_steps)
        rec = {'kind': kind, 'start': f['start'], 'duration_steps': f['end'] - f['start']}
        self.triggers_used.append(rec); return rec

    # ---- per-batch integrity (same formulas as live ingestion in backend/app.py)
    def _item(self, batch_id):
        return next(i for i in self.setup['items'] if i['batch_id'] == batch_id)

    def _assess(self, batch_id, reading, ts):
        i = self._item(batch_id); p = i['product']; s = self.batches[batch_id]
        if reading is not None and reading.get('temp') is not None:
            r = {'temperature_c': reading['temp'], 'humidity_pct': reading['humidity'], 'light_lux': reading['light'], 'shock_g': reading['shock']}
            exc = [n for n, bad in {'thermal': not p['temp_min_celsius'] <= r['temperature_c'] <= p['temp_max_celsius'], 'humidity': r['humidity_pct'] > p['humidity_max_pct'],
                                     'light': r['light_lux'] > p['light_max_lux'], 'mechanical': r['shock_g'] > p['vibration_max_g']}.items() if bad]
            age = (pd.Timestamp(ts).date() - pd.Timestamp(i['manufactured_date']).date()).days
            s['stress'] = update_stress(s['stress'], r, p, DT_MIN, age)
            if exc: s['excursions'] += 1
            if 'thermal' in exc: s['thermal'] += 1
        score = cpis(s['stress'], s['weights'])
        ersl = max(0, (pd.Timestamp(i['expiry_date']).date() - pd.Timestamp(ts).date()).days - ERSL_PENALTY_DAYS * s['excursions'])
        q = 'recommended' if score['tier'] in ('assess', 'compromised') else ('review on arrival' if s['thermal'] else 'not needed')
        return {'batch_id': batch_id, 'product': p['name'], 'doses': i['doses'], 'high_value': bool(i.get('high_value')), 'range': [p['temp_min_celsius'], p['temp_max_celsius']],
                'integrity': round(score['score'], 4), 'tier': score['tier'], 'ersl_days': ersl, 'excursion_readings': s['excursions'], 'thermal_readings': s['thermal'],
                'affected': s['thermal'] > 0 or score['tier'] in ('assess', 'compromised'), 'quarantine': q}

    # ---- what the server does with one reading
    def _alert_dict(self, a, late=False):
        return {'step': a.step, 'rule': a.rule, 'severity': a.severity, 'reason': a.reason, 'action': a.action, 'at': a.recorded_at, 'late': late}

    def _raise(self, a, out, late=False):
        self.alerts.append(a)
        if (a.rule in self.prec or a.rule in POLICY_PRECISION) and a.rule != 'impact': self.fired.append(a.rule)
        if a.rule == 'temperature_out_of_range': self.level = 2
        else: self.level = max(self.level, 1)
        out.append(self._alert_dict(a, late))

    def _forecast(self, step, ts, out):
        if ML is None or self.forecast_fired or self.monitor.breach_fired: return None
        n = step + 1; col = lambda k: np.array([np.nan if (o is None or o.get(k) is None) else o[k] for o in self.obs[:n]], float)
        mov = np.array([bool(o and o.get('moving')) for o in self.obs[:n]])
        hours = np.array(self.hours[:n], float)
        v = self.setup['vehicle']
        trip = Trip('sim', '', None, None, None, self.lo, self.hi, self.light_lim, self.shock_lim, float(v['insulation_rating'] == 'high'), float(v['refrigeration_type'] == 'passive'),
                    self.origin_ll, self.dest_ll, pd.Timestamp(self.start), col('temp'), col('humidity'), col('light'), col('shock'), col('lat'), col('lng'), mov, np.zeros(n, bool), np.array([''] * n), hours)
        p = float(ML.forecast.predict_proba(forecast_features(trip)[-1:])[0, 1]); c = ML.card['forecast']['cutoff']   # features are trailing, so the last row equals the full-trip computation
        if p >= c:
            self.forecast_fired = True
            self._raise(Alert(step, 'breach_forecast', SEVERITY['breach_forecast'], p, c, FORECAST_MESSAGE.format(p=p, c=c), ACTION['breach_forecast'], ts), out)
        return p

    def _classify(self):
        if ML is None or not self.alerts: return
        n = len(self.obs); col = lambda k: np.array([np.nan if (o is None or o.get(k) is None) else o[k] for o in self.obs], float)
        v = self.setup['vehicle']
        trip = Trip('sim', '', None, None, None, self.lo, self.hi, self.light_lim, self.shock_lim, float(v['insulation_rating'] == 'high'), float(v['refrigeration_type'] == 'passive'),
                    self.origin_ll, self.dest_ll, pd.Timestamp(self.start), col('temp'), col('humidity'), col('light'), col('shock'), col('lat'), col('lng'),
                    np.array([bool(o and o.get('moving')) for o in self.obs]), np.zeros(n, bool), np.array([''] * n), np.array(self.hours[:n], float))
        kind, conf = ML.classify(trip); self.threat_type = {'type': kind, 'confidence': round(conf, 3), 'note': 'Model estimate (E5), advisory only.'}

    def _receive_live(self, step, ts, reading, out):
        r = {'lat': _num(reading.get('lat')), 'lng': _num(reading.get('lng')), 'temp': reading.get('temp'), 'humidity': reading.get('humidity'), 'light': reading.get('light'),
             'shock': reading.get('shock'), 'moving': reading.get('moving')}
        new = self.monitor.update(step, ts, {**{k: (float('nan') if v is None and k != 'moving' else v) for k, v in r.items()}, 'device': reading.get('device')})
        for a in new: self._raise(a, out)
        if not self.monitor.last_trusted:      # B13b: kept on screen as evidence, never used for scores, shelf life or the forecast
            self.obs[step] = {'moving': r['moving']}; return None
        if r['temp'] is not None:
            for b in self.batches: self.batches[b]['last'] = self._assess(b, r, ts)
        return self._forecast(step, ts, out) if r['temp'] is not None else None

    def _receive_late(self, item, out):
        """A reading recorded during a power cut and sent when power returned (G4). The rules cannot run on the past, so the server checks it against the limits directly."""
        ts = item['ts']
        bad = self.monitor.device_check(item['device']) if item.get('device') is not None else None
        if bad:                                 # B13b: a buffered reading from an untrusted device is refused like a live one
            if 'unknown_device' not in self.monitor.fired:
                self.monitor.fired.add('unknown_device')
                a = Alert(item['step'], 'unknown_device', SEVERITY['unknown_device'], 1.0, 1.0, bad[1] + ' Its readings are kept as evidence and not used.', ACTION['unknown_device'], ts)
                self.monitor.alerts.append(a); self._raise(a, out, late=True)
            return
        self.obs[item['step']] = {k: item[k] for k in ('temp', 'humidity', 'light', 'shock', 'lat', 'lng', 'moving')}
        if item['temp'] is not None:
            for b in self.batches: self.batches[b]['last'] = self._assess(b, item, ts)
            if not self.monitor.breach_fired and not self.lo <= item['temp'] <= self.hi:
                self.monitor.breach_fired = True
                self._raise(Alert(item['step'], 'temperature_out_of_range', 'critical', float(item['temp']), self.hi if item['temp'] > self.hi else self.lo,
                                  f"Temperature {item['temp']:.1f} °C recorded at {ts[11:16]} during the power cut is outside {self.lo:g} to {self.hi:g} °C (found when the buffered readings were sent).",
                                  ACTION['temperature_out_of_range'], ts), out, late=True)

    # ---- advance the simulation
    def advance(self, steps=1):
        frames, late, new_alerts = [], [], []
        for _ in range(max(1, int(steps))):
            if self.done: break
            f = self.trip.step(); k = f['step']; self.obs.append(None); t = pd.Timestamp(f['ts']); self.hours.append(t.hour + t.minute / 60)
            reading = {kk: f[kk] for kk in ('temp', 'humidity', 'light', 'shock', 'lat', 'lng', 'moving', 'device')}
            has_data = f['temp'] is not None or f['lat'] is not None
            forecast = None; trusted = None
            if f['buffered']:
                self.buffer.add({'step': k, 'ts': f['ts'], **reading}); self._receive_live(k, f['ts'], {'moving': f['moving']}, new_alerts)   # server hears nothing
            else:
                if has_data:
                    self.buffer.add({'step': k, 'ts': f['ts'], **reading})
                    pending = []
                    self.buffer.flush(lambda item, key: pending.append(item) or True)        # link up: older buffered readings go first, in order
                    for item in pending:
                        if item['step'] < k:
                            self._receive_late(item, new_alerts)
                            late.append({'step': item['step'], 'ts': item['ts'], 'lat': item['lat'], 'lng': item['lng'], 'temp': item['temp'], 'received_step': k, 'level': LEVELS[self.level]})
                    self.obs[k] = reading; self.received += 1
                    forecast = self._receive_live(k, f['ts'], reading, new_alerts)
                    trusted = self.monitor.last_trusted
                else:
                    self._receive_live(k, f['ts'], {'moving': f['moving']}, new_alerts)
            if reading['lat'] is not None and not f['buffered']: self.last_fix = (reading['lat'], reading['lng'])
            if self.level == 2 and self.recommendation is None: self.recommendation = self._recommend()
            frames.append({'step': k, 'ts': f['ts'], 'lat': None if f['buffered'] else reading['lat'], 'lng': None if f['buffered'] else reading['lng'],
                           'temp': None if f['buffered'] else reading['temp'], 'humidity': None if f['buffered'] else reading['humidity'], 'light': None if f['buffered'] else reading['light'],
                           'shock': None if f['buffered'] else reading['shock'], 'moving': f['moving'], 'level': LEVELS[self.level], 'forecast': None if forecast is None else round(forecast, 3),
                           'active': f['active'], 'buffered': f['buffered'], 'progress': f['progress'], 'device': None if f['buffered'] else f['device'], 'trusted': trusted,
                           'truth': {'lat': f['truth']['lat'], 'lng': f['truth']['lng'], 'temp': f['truth']['temp'], 'door_open': f['truth']['door_open'], 'cooling_on': f['truth']['cooling_on']}})
            if f['arrived'] or k + 1 >= MAX_STEPS:
                self.done = True
                if self.buffer.pending():   # deliver what is left on arrival
                    pending = []; self.buffer.flush(lambda item, key: pending.append(item) or True)
                    for item in pending:
                        if item['step'] < k + 1 and self.obs[item['step']] is None:
                            self._receive_late(item, new_alerts); late.append({'step': item['step'], 'ts': item['ts'], 'lat': item['lat'], 'lng': item['lng'], 'temp': item['temp'], 'received_step': k, 'level': LEVELS[self.level]})
        if new_alerts: self._classify()
        return {'frames': frames, 'late': late, 'alerts': new_alerts, 'state': self.state()}

    def _recommend(self):
        if not self.facilities: return None
        pos = self.last_fix or self.origin_ll
        need = product_kind(self.hi); total = sum(float(i['doses']) for i in self.setup['items'])
        return {**recommend(pos[0], pos[1], need, total, self.facilities, self.zones, self.used), 'from': {'lat': pos[0], 'lng': pos[1]}, 'needs': need, 'doses': total}

    def state(self):
        score = threat_score(self.fired, self.prec)   # an unknown device counts as certain by policy (POLICY_PRECISION), so it reaches 'alert'
        tlevel = 'alert' if score >= self.lim['alert_score'] else ('watch' if self.fired else 'none')
        k = self.trip.k; ts = (pd.Timestamp(self.start) + pd.Timedelta(minutes=k * DT_MIN)).isoformat()
        left_km = max(0.0, self.trip.road_km - self.trip.dist)
        items = self.setup['items']
        summary = None
        if self.alerts:
            summary = incident_summary({'trip_id': 'SIMULATION', 'batch_id': ', '.join(i['batch_id'] for i in items)}, ', '.join(sorted({i['product']['name'] for i in items})),
                                       self.high_value, self.alerts, score, tlevel,
                                       ([f"Model estimate of the threat type: {self.threat_type['type']} (confidence {self.threat_type['confidence']:.0%}); advisory only."] if self.threat_type else []))
        return {'step': k, 'clock': ts, 'level': LEVELS[self.level], 'done': self.done, 'progress': round(self.trip.dist / self.trip.road_km, 4) if self.trip.road_km else 1.0,
                'road_km': round(self.trip.road_km, 1), 'km_left': round(left_km, 1), 'eta_hours': round(left_km / self.trip.speed, 1) if self.trip.speed else None,
                'threat_score': round(score, 3), 'threat_level': tlevel, 'profile': self.profile, 'buffered_readings': len(self.buffer.pending()),
                'active': sorted(self.trip.active(k)), 'batches': [self.batches[b]['last'] for b in self.batches], 'recommendation': self.recommendation,
                'threat_type': self.threat_type, 'incident_summary': summary, 'alerts': len(self.alerts), 'model_loaded': ML is not None}

    def scenario(self):
        s = self.setup
        return {'format': 'frostguard-sim-scenario/1', 'note': 'SIMULATED. Replaying this file with the same database gives the same trip.',
                'origin': str(s['origin']['location_id']), 'destination': str(s['destination']['location_id']), 'vehicle_id': str(s['vehicle']['vehicle_id']),
                'items': [{'batch_id': i['batch_id'], 'doses': i['doses']} for i in s['items']], 'seed': self.seed, 'start': self.start, 'triggers': list(self.triggers_used)}

    def meta(self):
        s = self.setup
        return {'id': self.id, 'origin': {k: s['origin'][k] for k in ('location_id', 'name', 'location_type', 'gps_lat', 'gps_lng')},
                'destination': {k: s['destination'][k] for k in ('location_id', 'name', 'location_type', 'gps_lat', 'gps_lng')},
                'vehicle': {k: s['vehicle'][k] for k in ('vehicle_id', 'registration', 'vehicle_type', 'refrigeration_type', 'insulation_rating', 'max_load_vials', 'assigned_driver')},
                'items': [{'batch_id': i['batch_id'], 'doses': i['doses'], 'product': i['product']['name'], 'high_value': bool(i.get('high_value')),
                           'range': [i['product']['temp_min_celsius'], i['product']['temp_max_celsius']], 'code': make_code(i['batch_id'])} for i in s['items']],
                'set_range': [self.lo, self.hi], 'profile': self.profile, 'seed': self.seed, 'device': self.device, 'start': self.start, 'interval_min': DT_MIN,
                'road_km': round(self.trip.road_km, 1), 'speed_kmh': round(self.trip.speed, 1), 'triggers': self.triggers_used}


# ---------------------------------------------------------------- database loading
def load_reference(q):
    facilities = q('SELECT location_id,name,location_type,gps_lat,gps_lng FROM Facility ORDER BY CAST(location_id AS UNSIGNED)')
    zones = q('SELECT zone_id,location_id,zone_label,capacity_vials,has_backup_power FROM Storage_Zone')
    used = {r['zone_id']: float(r['v']) for r in q('SELECT current_zone_id AS zone_id, SUM(quantity_current) AS v FROM Batch WHERE deleted_at IS NULL GROUP BY current_zone_id')}
    return facilities, zones, used


ITEM_SQL = ('SELECT b.batch_id,b.quantity_current,b.expiry_date,b.manufactured_date,b.current_location,p.product_id,p.name,p.temp_min_celsius,p.temp_max_celsius,p.humidity_max_pct,'
            'p.light_max_lux,p.vibration_max_g,p.nominal_shelf_days,(h.product_id IS NOT NULL) AS high_value,'
            'c.thermal_stress,c.humidity_stress,c.light_stress,c.mechanical_stress,c.age_stress,w.thermal_weight,w.humidity_weight,w.light_weight,w.mechanical_weight,w.age_weight '
            'FROM Batch b JOIN Product p ON p.product_id=b.product_id LEFT JOIN High_Value_Product h ON h.product_id=p.product_id '
            'JOIN CPIS_Result c ON c.batch_id=b.batch_id JOIN CPIS_Weight_Configuration w ON w.weight_config_id=c.weight_config_id ')


def build_items(q, wanted, origin=None):
    """wanted: [{batch_id, doses}] -> items with product limits, baseline stresses and weights. Raises ValueError for unknown or misplaced batches."""
    if not wanted: return []
    ids = [w['batch_id'] for w in wanted]
    if len(set(ids)) != len(ids): raise ValueError('Each batch can be loaded once.')
    got = {r['batch_id']: r for r in q(ITEM_SQL + 'WHERE b.deleted_at IS NULL AND b.batch_id IN (' + ','.join(f':b{i}' for i in range(len(ids))) + ')', {f'b{i}': b for i, b in enumerate(ids)})}
    out = []
    for w in wanted:
        r = got.get(w['batch_id'])
        if r is None: raise ValueError(f"Unknown batch {w['batch_id']}.")
        if origin is not None and str(r['current_location']) != str(origin): raise ValueError(f"{w['batch_id']} is not stored at the origin facility.")
        out.append({'batch_id': r['batch_id'], 'doses': float(w['doses']), 'quantity_current': float(r['quantity_current']), 'high_value': bool(r['high_value']),
                    'expiry_date': str(r['expiry_date']), 'manufactured_date': str(r['manufactured_date']),
                    'product': {k: (float(r[k]) if k not in ('name', 'product_id') else r[k]) for k in ('product_id', 'name', 'temp_min_celsius', 'temp_max_celsius', 'humidity_max_pct', 'light_max_lux', 'vibration_max_g', 'nominal_shelf_days')},
                    'baseline': {f: float(r[f + '_stress']) for f in FACTORS}, 'weights': {f: float(r[f + '_weight']) for f in FACTORS}})
    return out


# ---------------------------------------------------------------- API
class LoadItem(BaseModel):
    batch_id: str
    doses: float


class LoadPayload(BaseModel):
    vehicle_id: str
    origin: str | None = None
    items: list[LoadItem]


class TriggerSpec(BaseModel):
    kind: str
    start: int | None = None
    duration_steps: int | None = None


class SessionPayload(BaseModel):
    origin: str
    destination: str
    vehicle_id: str
    items: list[LoadItem]
    seed: int = 1
    start: str = SIM_START
    triggers: list[TriggerSpec] = []
    scan_codes: list[str] | None = None


class AdvancePayload(BaseModel):
    steps: int = 1


class TriggerPayload(BaseModel):
    kind: str


def list_scenarios():
    out = []
    for p in sorted(SCENARIO_DIR.glob('*.json')):
        try:
            d = json.loads(p.read_text()); out.append({'name': p.stem, 'title': d.get('title', p.stem), 'description': d.get('description', '')})
        except ValueError:
            continue
    return out


def build_sim_router(require_user, rows, ApiError):
    router = APIRouter(prefix='/api/sim')
    q = lambda sql, p=None: rows(sql, p, connection_engine=original_engine)
    sessions, lock = OrderedDict(), threading.Lock()

    def get(sid, session):
        s = sessions.get(sid)
        if s is None or s.owner != session['username']: raise ApiError(404, 'Simulation not found (it may have been replaced by newer ones)')
        return s

    @router.get('/options', tags=['Simulation'], summary='Facilities, vehicles, triggers and saved scenarios for the simulation screen')
    def sim_options(session=Depends(require_user)):
        fac, _, _ = load_reference(q)
        veh = q('SELECT vehicle_id,registration,vehicle_type,refrigeration_type,insulation_rating,max_load_vials,assigned_driver FROM Vehicle ORDER BY CAST(vehicle_id AS UNSIGNED)')
        counts = {r['current_location']: int(r['n']) for r in q('SELECT current_location, COUNT(*) n FROM Batch WHERE deleted_at IS NULL AND quantity_current>0 GROUP BY current_location')}
        for f in fac: f['batches'] = counts.get(f['location_id'], 0)
        return {'facilities': fac, 'vehicles': veh, 'triggers': [{'kind': k, **{x: v[x] for x in ('label', 'group')}} for k, v in TRIGGERS.items()],
                'start': SIM_START, 'interval_min': DT_MIN, 'scenarios': list_scenarios(), 'models': ML is not None,
                'note': 'Simulation: positions, readings and faults are generated (synthetic/live.py); nothing is written to the database.'}

    @router.get('/batches', tags=['Simulation'], summary='Batches stored at a facility that can be loaded')
    def sim_batches(origin: str = Query(..., max_length=100), session=Depends(require_user)):
        r = q('SELECT b.batch_id,b.quantity_current,b.expiry_date,p.name AS product,p.temp_min_celsius,p.temp_max_celsius,(h.product_id IS NOT NULL) AS high_value '
              'FROM Batch b JOIN Product p ON p.product_id=b.product_id LEFT JOIN High_Value_Product h ON h.product_id=p.product_id '
              'WHERE b.current_location=:o AND b.deleted_at IS NULL AND b.quantity_current>0 ORDER BY high_value DESC, b.batch_id', {'o': origin})
        for x in r: x['code'] = make_code(x['batch_id']); x['high_value'] = bool(x['high_value'])
        return {'items': r}

    @router.post('/check-load', tags=['Simulation'], summary='Check a planned load against vehicle capacity and product temperatures')
    def sim_check_load(payload: LoadPayload, session=Depends(require_user)):
        veh = q('SELECT * FROM Vehicle WHERE vehicle_id=:v', {'v': payload.vehicle_id})
        if not veh: raise ApiError(404, 'Vehicle not found')
        try:
            items = build_items(q, [i.model_dump() for i in payload.items], payload.origin)
        except ValueError as e:
            return {'ok': False, 'errors': [str(e)], 'warnings': [], 'total_doses': 0, 'set_range': None}
        return check_load(veh[0], items)

    @router.post('/sessions', tags=['Simulation'], summary='Load a vehicle and start a simulated trip (optionally with scheduled triggers, for replay)')
    def sim_create(payload: SessionPayload, session=Depends(require_user)):
        if payload.origin == payload.destination: raise ApiError(400, 'Origin and destination must differ')
        fac, zones, used = load_reference(q); by = {str(f['location_id']): f for f in fac}
        if payload.origin not in by or payload.destination not in by: raise ApiError(404, 'Facility not found')
        veh = q('SELECT * FROM Vehicle WHERE vehicle_id=:v', {'v': payload.vehicle_id})
        if not veh: raise ApiError(404, 'Vehicle not found')
        if not 1 <= len(payload.items) <= 20: raise ApiError(400, 'Load between 1 and 20 batches')
        if any(t.kind not in TRIGGERS for t in payload.triggers) or len(payload.triggers) > 20: raise ApiError(400, 'Unknown trigger')
        try:
            datetime.fromisoformat(payload.start)
            items = build_items(q, [i.model_dump() for i in payload.items], payload.origin)
            s = SimSession({'origin': by[payload.origin], 'destination': by[payload.destination], 'vehicle': veh[0], 'items': items}, payload.seed, payload.start,
                           [t.model_dump() for t in payload.triggers], fac, zones, used, owner=session['username'], registry=DeviceRegistry.load(q))
        except ValueError as e:
            raise ApiError(400, str(e))
        scan = reconcile([i['batch_id'] for i in items], payload.scan_codes) if payload.scan_codes is not None else None
        with lock:
            sessions[s.id] = s
            while len(sessions) > MAX_SESSIONS: sessions.popitem(last=False)
        return {'meta': s.meta(), 'state': s.state(), 'scan': scan, 'facilities': fac}

    @router.post('/sessions/{sid}/advance', tags=['Simulation'], summary='Advance the simulated clock by up to 30 samples (10 minutes each)')
    def sim_advance(sid: str, payload: AdvancePayload, session=Depends(require_user)):
        s = get(sid, session)
        if not 1 <= payload.steps <= 30: raise ApiError(400, 'steps must be 1-30')
        with lock:
            return s.advance(payload.steps)

    @router.post('/sessions/{sid}/trigger', tags=['Simulation'], summary='Start a fault or attack at the next sample')
    def sim_trigger(sid: str, payload: TriggerPayload, session=Depends(require_user)):
        s = get(sid, session)
        if payload.kind not in TRIGGERS: raise ApiError(400, 'Unknown trigger')
        if s.done: raise ApiError(409, 'The trip has ended')
        try:
            with lock:
                rec = s.add_trigger(payload.kind)
        except ValueError as e:
            raise ApiError(409, str(e))
        return {'trigger': rec, 'label': TRIGGERS[payload.kind]['label'], 'minutes': rec['duration_steps'] * DT_MIN}

    @router.get('/sessions/{sid}/scenario', tags=['Simulation'], summary='Replayable scenario file of this run (setup, seed, triggers)')
    def sim_scenario(sid: str, session=Depends(require_user)):
        return get(sid, session).scenario()

    @router.get('/scenarios/{name}', tags=['Simulation'], summary='A saved demo scenario')
    def sim_saved(name: str, session=Depends(require_user)):
        if not name.replace('_', '').replace('-', '').isalnum(): raise ApiError(400, 'Bad name')
        p = SCENARIO_DIR / f'{name}.json'
        if not p.exists(): raise ApiError(404, 'Scenario not found')
        return json.loads(p.read_text())

    return router
