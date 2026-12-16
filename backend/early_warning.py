"""Early-warning rules for trips. Pure Python: no database, no ground truth. Reads only what a vehicle device would report.
Every limit comes from backend/early_warning_limits.json, derived by experiment E6 (docs/enhancement/04_experiment_log.md).
A TripMonitor is fed one reading per sample and returns new alerts; the same class is used by the batch script and, later, the live simulation."""
import json, math
from dataclasses import dataclass, field, asdict
from pathlib import Path

LIMITS_FILE = Path(__file__).with_name('early_warning_limits.json')
RULES = ('route_deviation', 'long_stop', 'door_light_persistent', 'impact', 'signal_silence', 'frozen_sensor', 'speed_jump', 'replayed_readings')
# Severity per rule is policy (what a human should treat as urgent), not a tuned number.
SEVERITY = {'breach_forecast': 'high', 'route_deviation': 'high', 'long_stop': 'medium', 'door_light_persistent': 'high', 'impact': 'medium', 'signal_silence': 'high',
            'frozen_sensor': 'high', 'speed_jump': 'high', 'replayed_readings': 'high', 'temperature_out_of_range': 'critical', 'unknown_device': 'high'}
# Exact checks have no measured precision to put in the combined score; by policy they count as certain (E15, decision log).
POLICY_PRECISION = {'unknown_device': 1.0}
ACTION = {'breach_forecast': 'Act before the breach: call the driver, check the refrigeration unit and prepare the nearest suitable facility.',
          'route_deviation': 'Call the driver and check the vehicle position against the planned route.',
          'long_stop': 'Call the driver; confirm the reason for the stop.',
          'door_light_persistent': 'Treat as possible tampering: inspect seals on arrival and review the batch.',
          'impact': 'Inspect for physical damage on arrival.',
          'signal_silence': 'Possible jamming or device removal: contact the driver and the nearest facility.',
          'frozen_sensor': 'Temperature data may be fake or the logger has failed: verify with a second thermometer.',
          'speed_jump': 'Reported positions are physically impossible: possible GPS spoofing.',
          'replayed_readings': 'Readings repeat earlier values: possible replayed data.',
          'temperature_out_of_range': 'Quarantine review of the batch before release.',
          'unknown_device': 'Readings come from a device that is not this vehicle\'s registered logger: treat them as untrusted, call the driver, and inspect the logger and seals on arrival.'}

def load_limits(path=LIMITS_FILE):
    return json.loads(Path(path).read_text())

def cross_track_km(lat, lng, origin, dest):
    """Distance of a point from the straight origin-destination line (local equirectangular projection)."""
    k = 111.2; c = math.cos(math.radians(origin[0]))
    x, y = (lng - origin[1]) * c * k, (lat - origin[0]) * k
    dx, dy = (dest[1] - origin[1]) * c * k, (dest[0] - origin[0]) * k
    length = math.hypot(dx, dy)
    return math.hypot(x, y) if length == 0 else abs(x * dy - y * dx) / length

def fix_distance_km(a, b):
    k = 111.2; c = math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot((a[0] - b[0]) * k, (a[1] - b[1]) * k * c)

@dataclass
class Alert:
    step: int
    rule: str
    severity: str
    value: float
    limit: float
    reason: str
    action: str
    recorded_at: str = ''

class TripMonitor:
    """limits: one profile of the limits file (rule -> value). Pass limits=None to only record the largest statistic of each rule (used by E6)."""
    def __init__(self, origin, dest, product, limits=None, interval_min=10, device_check=None, untrusted='ignore'):
        """device_check(device_id) -> None or (reason, text) (B13b). untrusted='ignore' (policy P2, adopted in E15): readings from an untrusted device
        raise unknown_device once and are then treated as missing by every other rule; 'use' (P1, for comparison only) evaluates them anyway."""
        self.device_check, self.untrusted, self.last_trusted = device_check, untrusted, True
        self.origin, self.dest, self.dt = origin, dest, interval_min
        self.temp_lo, self.temp_hi = float(product['temp_min_celsius']), float(product['temp_max_celsius'])
        self.light_limit, self.shock_limit = float(product['light_max_lux']), float(product['vibration_max_g'])
        self.limits = limits; self.stats = {r: 0.0 for r in RULES}; self.fired = set(); self.alerts = []
        self.stop_run = self.light_run = self.nan_run = self.same_run = 0
        self.last_temp = None; self.last_fix = None; self.last_fix_step = None; self.seen = set(); self.repeats = 0; self.breach_fired = False

    def _check(self, rule, step, ts, value, text):
        self.stats[rule] = max(self.stats[rule], value)
        lim = None if self.limits is None else self.limits[rule]
        if lim is not None and value >= lim and rule not in self.fired:
            self.fired.add(rule)
            a = Alert(step, rule, SEVERITY[rule], float(value), float(lim), text.format(value=value, limit=lim, minutes=value * self.dt, limit_minutes=lim * self.dt), ACTION[rule], str(ts))
            self.alerts.append(a); return [a]
        return []

    def update(self, step, ts, r):
        """r: dict with lat, lng, temp, humidity, light, shock, moving (None or NaN = no reading). Returns the alerts raised by this sample."""
        out = []; ok = lambda v: v is not None and not (isinstance(v, float) and math.isnan(v))
        self.last_trusted = True
        dev = r.get('device')
        if self.device_check is not None and dev is not None and (ok(r.get('temp')) or ok(r.get('lat'))):
            bad = self.device_check(dev)
            if bad:
                self.last_trusted = False
                if 'unknown_device' not in self.fired:
                    self.fired.add('unknown_device')
                    a = Alert(step, 'unknown_device', SEVERITY['unknown_device'], 1.0, 1.0, bad[1] + ' Its readings are kept as evidence and not used.', ACTION['unknown_device'], str(ts))
                    self.alerts.append(a); out.append(a)
                if self.untrusted == 'ignore':
                    r = {'moving': r.get('moving')}
        # signal silence: consecutive samples with no reading
        self.nan_run = 0 if ok(r.get('temp')) or ok(r.get('lat')) else self.nan_run + 1
        out += self._check('signal_silence', step, ts, self.nan_run, 'No reading for {value:.0f} samples ({minutes:.0f} min); the limit is {limit:.0f} samples ({limit_minutes:.0f} min).')
        # stop length (motion sensor)
        self.stop_run = self.stop_run + 1 if not r.get('moving') else 0
        out += self._check('long_stop', step, ts, self.stop_run, 'Vehicle stationary for {value:.0f} samples ({minutes:.0f} min); the limit is {limit:.0f} samples ({limit_minutes:.0f} min).')
        if ok(r.get('lat')) and ok(r.get('lng')):
            fix = (r['lat'], r['lng'])
            d = cross_track_km(fix[0], fix[1], self.origin, self.dest)
            out += self._check('route_deviation', step, ts, d, 'Vehicle is {value:.1f} km from the planned route; the limit is {limit:.1f} km.')
            if self.last_fix is not None:
                hours = (step - self.last_fix_step) * self.dt / 60
                out += self._check('speed_jump', step, ts, fix_distance_km(fix, self.last_fix) / hours, 'Reported movement of {value:.0f} km/h between fixes; the limit is {limit:.0f} km/h.')
            self.last_fix, self.last_fix_step = fix, step
        if ok(r.get('light')):
            self.light_run = self.light_run + 1 if r['light'] > self.light_limit else 0
            out += self._check('door_light_persistent', step, ts, self.light_run, 'Light above the product limit ({lim} lux) for {{value:.0f}} samples ({{minutes:.0f}} min); the limit is {{limit:.0f}} samples.'.format(lim=self.light_limit))
        if ok(r.get('shock')):
            out += self._check('impact', step, ts, r['shock'] / self.shock_limit, f"Shock of {r['shock']:.2f} g is above the product limit of {self.shock_limit:g} g.")
        if ok(r.get('temp')):
            self.same_run = self.same_run + 1 if r['temp'] == self.last_temp else 1
            self.last_temp = r['temp']
            out += self._check('frozen_sensor', step, ts, self.same_run, 'Temperature unchanged at ' + f"{r['temp']:.1f} °C" + ' for {value:.0f} samples; the limit is {limit:.0f} samples.')
            if (r['temp'] > self.temp_hi or r['temp'] < self.temp_lo) and not self.breach_fired and self.limits is not None:
                self.breach_fired = True
                a = Alert(step, 'temperature_out_of_range', 'critical', float(r['temp']), self.temp_hi if r['temp'] > self.temp_hi else self.temp_lo,
                          f"Temperature {r['temp']:.1f} °C is outside the product range {self.temp_lo:g} to {self.temp_hi:g} °C.", ACTION['temperature_out_of_range'], str(ts))
                self.alerts.append(a); out.append(a)
        if ok(r.get('humidity')) and ok(r.get('light')) and ok(r.get('shock')):
            key = (round(r['humidity'], 4), round(r['light'], 4), round(r['shock'], 4))
            if key in self.seen: self.repeats += 1
            self.seen.add(key)
            out += self._check('replayed_readings', step, ts, self.repeats, '{value:.0f} readings repeat earlier values exactly; the limit is {limit:.0f}.')
        return out

def threat_score(fired_rules, precision):
    """Noisy-OR of the validation precision of each rule that fired: 1 - prod(1 - p). Rises with each independent rule.
    Exact checks (POLICY_PRECISION) count as certain."""
    keep = 1.0
    for rule in fired_rules:
        keep *= 1 - POLICY_PRECISION.get(rule, precision.get(rule, 0.0))
    return 1 - keep

def incident_summary(trip, product_name, high_value, alerts, score, level, extra_lines=()):
    lines = [f"Incident for trip {trip['trip_id']}, batch {trip['batch_id']} ({product_name}){' - HIGH-VALUE PRODUCT' if high_value else ''}.",
             f"Threat level: {level}; combined threat score {score:.2f}. Data is simulated.", 'Timeline:']
    for a in sorted(alerts, key=lambda x: x.step):
        lines.append(f"  - {a.recorded_at} (sample {a.step}) [{a.severity}] {a.rule}: {a.reason}")
    lines.extend(extra_lines)
    lines.append('Recommended actions:')
    for act in dict.fromkeys(a.action for a in sorted(alerts, key=lambda x: x.step)):
        lines.append('  - ' + act)
    return '\n'.join(lines)
