"""Phase 5 extras (plan items G1-G4). Pure functions first (tested without a database), then the API router.

G1 nearest suitable facility on a breach   G2 barcode check at loading and delivery
G3 hash-chained records                    G4 offline buffer with ordered sync
Design and measurements: docs/enhancement/04_experiment_log.md (E10-E12), decisions in 05_decision_log.md."""
import hashlib, hmac, json, math, os
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import text
from backend.config import original_engine

# ---------------------------------------------------------------- G1 nearest suitable facility
FREEZER_PREFIXES = ('DF', 'WIF')   # zone labels of freezer-type zones; the Storage_Zone table has no temperature column (decision log)


def haversine_km(lat1, lng1, lat2, lng2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(a))


def zone_kind(label):
    return 'freezer' if str(label).upper().startswith(FREEZER_PREFIXES) else 'cold'


def product_kind(temp_max_celsius):
    return 'freezer' if float(temp_max_celsius) < 0 else 'cold'


def rank_facilities(lat, lng, need_kind, quantity, facilities, zones, used):
    """Every facility ordered by straight-line distance, each with the best zone that could take the batch (or the reasons it cannot).
    used: {zone_id: vials currently stored}.  Hard rules only: backup power, temperature type, free space for the whole batch."""
    by_fac = {}
    for z in zones:
        by_fac.setdefault(str(z['location_id']), []).append(z)
    out = []
    for f in facilities:
        reasons, best = [], None
        for z in by_fac.get(str(f['location_id']), []):
            free = float(z['capacity_vials']) - float(used.get(str(z['zone_id']), 0))
            why = []
            if not float(z['has_backup_power']): why.append('no backup power')
            if zone_kind(z['zone_label']) != need_kind: why.append(f'zone type is {zone_kind(z["zone_label"])}, product needs {need_kind}')
            if free < float(quantity): why.append('not enough free space')
            if not why:
                if best is None or free > best['free_vials']:
                    best = {'zone_id': str(z['zone_id']), 'zone_label': z['zone_label'], 'free_vials': free}
            else:
                reasons.append(f'{z["zone_label"]}: ' + ', '.join(why))
        out.append({'location_id': str(f['location_id']), 'name': f['name'], 'type': f['location_type'],
                    'distance_km': round(haversine_km(lat, lng, float(f['gps_lat']), float(f['gps_lng'])), 2),
                    'suitable': best is not None, 'zone': best, 'why_not': None if best else ('no zones recorded' if not reasons else '; '.join(reasons[:3]))})
    out.sort(key=lambda r: r['distance_km'])
    return out


def recommend(lat, lng, need_kind, quantity, facilities, zones, used, top=3):
    ranked = rank_facilities(lat, lng, need_kind, quantity, facilities, zones, used)
    suitable = [r for r in ranked if r['suitable']]
    nearest_any = ranked[0] if ranked else None
    return {'nearest_any': nearest_any, 'recommended': suitable[:top], 'skipped_nearer': [r for r in ranked if r['distance_km'] < (suitable[0]['distance_km'] if suitable else 0) and not r['suitable']][:5]}


# ---------------------------------------------------------------- G2 barcode check
CODE_PREFIX = 'FG1'


def _barcode_key():
    return os.environ.get('BARCODE_KEY', '').encode()


def check_digits(batch_id):
    """8 hex characters. HMAC with BARCODE_KEY when it is set (stops forged labels), plain SHA-256 otherwise (stops misreads only)."""
    key = _barcode_key()
    d = hmac.new(key, batch_id.encode(), hashlib.sha256) if key else hashlib.sha256(batch_id.encode())
    return d.hexdigest()[:8]


def make_code(batch_id):
    return f'{CODE_PREFIX}|{batch_id}|{check_digits(batch_id)}'


def parse_code(code):
    """Return (batch_id, None) for a valid code, (None, reason) otherwise."""
    parts = str(code).strip().split('|')
    if len(parts) != 3 or parts[0] != CODE_PREFIX or not parts[1]: return None, 'not a FrostGuard code'
    if not hmac.compare_digest(parts[2], check_digits(parts[1])): return None, 'check digits do not match (misread or altered label)'
    return parts[1], None


def reconcile(expected, scanned_codes):
    """Compare scanned codes with the batches expected on the manifest."""
    expected = list(dict.fromkeys(expected)); seen, invalid, duplicates = [], [], []
    for c in scanned_codes:
        batch, why = parse_code(c)
        if why: invalid.append({'code': str(c)[:80], 'reason': why}); continue
        (duplicates if batch in seen else seen).append(batch)
    missing = [b for b in expected if b not in seen]; unexpected = [b for b in seen if b not in expected]
    swapped = bool(missing and unexpected)
    ok = not (missing or unexpected or invalid)
    parts = []
    if missing: parts.append(f'{len(missing)} expected batch(es) not scanned')
    if unexpected: parts.append(f'{len(unexpected)} scanned batch(es) not on the manifest')
    if invalid: parts.append(f'{len(invalid)} unreadable code(s)')
    if swapped: parts.append('possible swap: something unexpected was scanned while something expected is missing')
    return {'ok': ok, 'expected': expected, 'scanned': seen, 'missing': missing, 'unexpected': unexpected, 'invalid': invalid, 'duplicates': duplicates, 'swap_suspected': swapped,
            'message': 'All expected batches present.' if ok else '; '.join(parts) + '.'}


# ---------------------------------------------------------------- G3 hash chain
GENESIS = '0' * 64


def canonical(record):
    return json.dumps(record, sort_keys=True, separators=(',', ':'), default=str)


def entry_hash(prev, seq, record):
    return hashlib.sha256(f'{prev}|{seq}|{canonical(record)}'.encode()).hexdigest()


def build_chain(records, start_seq=0, prev=GENESIS):
    out = []
    for i, r in enumerate(records):
        prev = entry_hash(prev, start_seq + i, r); out.append(prev)
    return out


def verify_chain(records, stored, head=None):
    """Recompute the chain over the records and compare with the stored hashes.
    Returns ok, the first sequence number that does not match, and a reason. head: a hash kept elsewhere; without it a removed tail cannot be seen."""
    prev = GENESIS
    for i, r in enumerate(records):
        if i >= len(stored): return {'ok': False, 'broken_at': i, 'reason': 'record has no stored hash (inserted or appended without sealing)'}
        prev = entry_hash(prev, i, r)
        if prev != stored[i]: return {'ok': False, 'broken_at': i, 'reason': 'record does not match its stored hash (changed, removed, inserted or reordered here)'}
    if len(stored) > len(records): return {'ok': False, 'broken_at': len(records), 'reason': 'stored hashes exist for records that are no longer there (deleted at the end)'}
    if head is not None and (stored[-1] if stored else GENESIS) != head: return {'ok': False, 'broken_at': len(records), 'reason': 'chain head differs from the saved head (tail removed or replaced)'}
    return {'ok': True, 'broken_at': None, 'reason': None}


# ---------------------------------------------------------------- G4 offline buffer
class OfflineBuffer:
    """Vehicle-side queue. Every reading gets the next sequence number; flush() sends them in order and stops at the first failure so order is kept.
    Idempotency keys (vehicle id + sequence number) make a repeated send harmless."""

    def __init__(self, vehicle_id):
        self.vehicle_id, self.items, self.next_seq, self.sent_upto = vehicle_id, [], 0, -1
        self.peak_bytes = 0

    def add(self, reading):
        item = {'seq': self.next_seq, **reading}; self.next_seq += 1; self.items.append(item)
        self.peak_bytes = max(self.peak_bytes, len(canonical(self.items)))
        return item['seq']

    def pending(self):
        return [i for i in self.items if i['seq'] > self.sent_upto]

    def key(self, item):
        return f'veh-{self.vehicle_id}-{item["seq"]}'[:100]

    def flush(self, send, limit=None):
        """send(item, key) -> True when the server confirmed it (stored or already stored). Returns the number delivered in this call."""
        n = 0
        for item in self.pending():
            if limit is not None and n >= limit: break
            if not send(item, self.key(item)): break
            self.sent_upto = item['seq']; n += 1
        self.items = self.pending()   # drop what the server confirmed
        return n


# ---------------------------------------------------------------- API
class ScanPayload(BaseModel):
    stage: str
    shipment_ids: list[str]
    codes: list[str]


class SyncReading(BaseModel):
    seq: int
    batch_id: str
    device_id: str
    recorded_at: str
    temperature_c: float
    humidity_pct: float
    light_lux: float
    shock_g: float
    duration_minutes: float = 10


class SyncPayload(BaseModel):
    vehicle_id: str
    readings: list[SyncReading]


def build_extras_router(require_user, rows, ApiError, ingest, SensorReadingPayload):
    router = APIRouter(prefix='/api')
    q = lambda sql, p=None: rows(sql, p, connection_engine=original_engine)

    def audit(actor, action, batch_id=None, detail=None):
        with original_engine.begin() as conn:
            conn.execute(text('INSERT INTO audit_log(actor,action,batch_id,detail) VALUES (:a,:b,:c,:d)'), {'a': actor, 'b': action, 'c': batch_id, 'd': (detail or '')[:1000]})

    def need_role(session, *roles):
        if session['role'] not in roles: raise ApiError(403, 'Your role cannot perform this action')

    # ---- G1
    @router.get('/batches/{batch_id}/nearest-facility', tags=['Extras'], summary='Nearest facility that can actually take this batch after a breach (backup power, temperature type, free space)')
    def nearest_facility(batch_id: str, lat: float | None = Query(None, ge=-90, le=90), lng: float | None = Query(None, ge=-180, le=180), session=Depends(require_user)):
        b = q('SELECT b.batch_id,b.quantity_current,b.current_location,p.name,p.temp_max_celsius FROM Batch b JOIN Product p ON p.product_id=b.product_id WHERE b.batch_id=:b', {'b': batch_id})
        if not b: raise ApiError(404, 'Batch not found')
        b, source = b[0], 'given position'
        if lat is None or lng is None:
            pos = q("SELECT r.lat_obs,r.lng_obs,r.recorded_at,r.step FROM Trip_Route_Point r JOIN Trip t ON t.trip_id=r.trip_id JOIN Shipment s ON s.shipment_id=t.shipment_id "
                    "WHERE s.batch_id=:b AND r.lat_obs IS NOT NULL ORDER BY COALESCE((SELECT MIN(detected_step) FROM Threat_Event e WHERE e.trip_id=t.trip_id),0)<>r.step, r.step LIMIT 1", {'b': batch_id})
            if pos: lat, lng, source = pos[0]['lat_obs'], pos[0]['lng_obs'], f'trip position at step {pos[0]["step"]} ({pos[0]["recorded_at"]})'
            else:
                fac = q('SELECT gps_lat,gps_lng FROM Facility WHERE location_id=:l', {'l': b['current_location']})[0]; lat, lng, source = fac['gps_lat'], fac['gps_lng'], 'current facility of the batch'
        facilities = q('SELECT location_id,name,location_type,gps_lat,gps_lng FROM Facility')
        zones = q('SELECT zone_id,location_id,zone_label,capacity_vials,has_backup_power FROM Storage_Zone')
        used = {r['zone_id']: float(r['v']) for r in q('SELECT current_zone_id AS zone_id, SUM(quantity_current) AS v FROM Batch WHERE deleted_at IS NULL GROUP BY current_zone_id')}
        result = recommend(float(lat), float(lng), product_kind(b['temp_max_celsius']), float(b['quantity_current']), facilities, zones, used)
        return {'batch_id': batch_id, 'product': b['name'], 'quantity': b['quantity_current'], 'needs': product_kind(b['temp_max_celsius']), 'from': {'lat': lat, 'lng': lng, 'source': source},
                'distance_basis': 'straight line, not road distance', **result}

    # ---- G2
    @router.get('/batches/{batch_id}/barcode', tags=['Extras'], summary='Label text to print as QR or barcode for a batch')
    def barcode(batch_id: str, session=Depends(require_user)):
        if not q('SELECT 1 FROM Batch WHERE batch_id=:b', {'b': batch_id}): raise ApiError(404, 'Batch not found')
        return {'batch_id': batch_id, 'code': make_code(batch_id), 'protected_by': 'HMAC' if _barcode_key() else 'checksum only (set BARCODE_KEY to stop forged labels)'}

    @router.post('/scan', tags=['Extras'], summary='Check scanned codes against the shipments being loaded or delivered')
    def scan(payload: ScanPayload, session=Depends(require_user)):
        need_role(session, 'admin', 'warehouse_officer')
        if payload.stage not in ('loading', 'delivery'): raise ApiError(400, 'stage must be loading or delivery')
        if not 1 <= len(payload.shipment_ids) <= 200 or len(payload.codes) > 500: raise ApiError(400, 'Between 1 and 200 shipments and at most 500 codes')
        found = q('SELECT shipment_id,batch_id FROM Shipment WHERE shipment_id IN :ids'.replace(':ids', '(' + ','.join(f':s{i}' for i in range(len(payload.shipment_ids))) + ')'),
                  {f's{i}': s for i, s in enumerate(payload.shipment_ids)})
        if len(found) != len(set(payload.shipment_ids)): raise ApiError(404, 'Unknown shipment id in the list')
        result = reconcile([f['batch_id'] for f in found], payload.codes)
        with original_engine.begin() as conn:
            sid = conn.execute(text('INSERT INTO Scan_Event(stage,shipment_ids,ok,result,actor) VALUES (:st,:sh,:ok,:r,:a)'),
                               {'st': payload.stage, 'sh': ','.join(payload.shipment_ids)[:2000], 'ok': int(result['ok']), 'r': json.dumps(result), 'a': session['username']}).lastrowid
            conn.execute(text('INSERT INTO audit_log(actor,action,batch_id,detail) VALUES (:a,:b,NULL,:d)'), {'a': session['username'], 'b': f'scan_{payload.stage}', 'd': f'scan {sid}: ' + result['message']})
        return {'scan_id': sid, 'stage': payload.stage, **result}

    @router.get('/scan-events', tags=['Extras'], summary='Recent scan checks')
    def scan_events(limit: int = Query(50, ge=1, le=200), session=Depends(require_user)):
        return q('SELECT scan_id,stage,ok,actor,created_at,shipment_ids FROM Scan_Event ORDER BY scan_id DESC LIMIT :n', {'n': limit})

    # ---- G3
    def trip_records(trip_id):
        return q('SELECT trip_id,step,recorded_at,lat_obs,lng_obs,temp_obs_c,humidity_obs_pct,light_obs_lux,shock_obs_g,moving FROM Trip_Route_Point WHERE trip_id=:t ORDER BY step', {'t': trip_id})

    def audit_records(upto=None):
        return q('SELECT id,actor,action,batch_id,detail,created_at FROM audit_log' + (' WHERE id<=:u' if upto else '') + ' ORDER BY id', {'u': upto} if upto else None)

    def stored_chain(chain_id):
        return q('SELECT seq,entry_hash,record_key FROM Record_Chain WHERE chain_id=:c ORDER BY seq', {'c': chain_id})

    @router.get('/chain/trips/{trip_id}/verify', tags=['Extras'], summary='Verify the hash chain of a trip\'s sensor records')
    def verify_trip(trip_id: str, session=Depends(require_user)):
        stored = stored_chain(f'trip:{trip_id}')
        if not stored: raise ApiError(404, 'This trip has not been sealed (run scripts/seal_records.py)')
        recs = trip_records(trip_id)
        return {'chain': f'trip:{trip_id}', 'records': len(recs), 'head': stored[-1]['entry_hash'], **verify_chain(recs, [s['entry_hash'] for s in stored])}

    @router.post('/chain/audit/seal', tags=['Extras'], summary='Add every audit row not yet sealed to the audit hash chain')
    def seal_audit(payload: dict, session=Depends(require_user)):
        need_role(session, 'admin')
        stored = stored_chain('audit'); last = stored[-1] if stored else None
        recs = audit_records(); ids = [r['id'] for r in recs]
        done = len(stored)
        if done > len(recs): raise ApiError(409, 'Audit log is shorter than its chain: rows were removed')
        new = recs[done:]
        if new:
            hashes = build_chain(new, start_seq=done, prev=last['entry_hash'] if last else GENESIS)
            with original_engine.begin() as conn:
                for r, h, n in zip(new, hashes, range(done, len(recs))):
                    conn.execute(text('INSERT INTO Record_Chain(chain_id,seq,record_key,entry_hash) VALUES (:c,:s,:k,:h)'), {'c': 'audit', 's': n, 'k': str(r['id']), 'h': h})
        return {'sealed_now': len(new), 'total_sealed': len(recs), 'head': hashes[-1] if new else (last['entry_hash'] if last else GENESIS)}

    @router.get('/chain/audit/verify', tags=['Extras'], summary='Verify the audit chain over the rows already sealed')
    def verify_audit(session=Depends(require_user)):
        need_role(session, 'admin', 'quality_manager')
        stored = stored_chain('audit')
        if not stored: return {'chain': 'audit', 'sealed': 0, 'ok': True, 'note': 'Nothing sealed yet'}
        recs = audit_records()[:len(stored)]
        r = verify_chain(recs, [s['entry_hash'] for s in stored])
        return {'chain': 'audit', 'sealed': len(stored), 'head': stored[-1]['entry_hash'], 'unsealed_rows': max(0, len(audit_records()) - len(stored)), **r}

    # ---- G4
    @router.post('/sync/readings', tags=['Extras'], summary='Receive readings buffered in a vehicle while offline, in order; repeats are harmless')
    def sync_readings(payload: SyncPayload, session=Depends(require_user)):
        need_role(session, 'admin', 'warehouse_officer')
        if not 1 <= len(payload.readings) <= 500: raise ApiError(400, 'Between 1 and 500 readings per sync')
        seqs = [r.seq for r in payload.readings]
        if any(b <= a for a, b in zip(seqs, seqs[1:])): raise ApiError(400, 'Readings must arrive in increasing sequence order')
        stored = duplicate = 0; excursions = []; untrusted = []
        for r in payload.readings:
            p = SensorReadingPayload(batch_id=r.batch_id, device_id=r.device_id, recorded_at=r.recorded_at, temperature_c=r.temperature_c, humidity_pct=r.humidity_pct,
                                     light_lux=r.light_lux, shock_g=r.shock_g, duration_minutes=r.duration_minutes)
            try:
                res = ingest(p, f'veh-{payload.vehicle_id}-{r.seq}'[:100], session, vehicle_id=payload.vehicle_id)
            except ApiError as e:     # B13b: a reading from a device not registered to this vehicle is kept as evidence and skipped; the rest still sync in order
                if e.status_code != 403: raise
                untrusted.append({'seq': r.seq, 'device_id': r.device_id, 'reason': e.error}); continue
            if res.status_code == 201: stored += 1
            else: duplicate += 1
            body = json.loads(res.body)
            if body.get('excursions'): excursions.append({'seq': r.seq, 'excursions': body['excursions']})
        audit(session['username'], 'offline_sync', None, f'vehicle {payload.vehicle_id}: {stored} stored, {duplicate} already present, {len(untrusted)} untrusted, seq {seqs[0]}..{seqs[-1]}')
        return {'vehicle_id': payload.vehicle_id, 'stored': stored, 'already_present': duplicate, 'untrusted': untrusted, 'last_seq': seqs[-1], 'excursions': excursions}

    return router
