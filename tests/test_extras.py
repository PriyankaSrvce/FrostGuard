"""Phase 5 extras: nearest suitable facility (G1), barcode check (G2), hash chain (G3), offline buffer and ordered sync (G4)."""
import copy, uuid
import pytest
from sqlalchemy import text
from backend import extras
from backend.app import app, engine, mongo
from backend.config import original_engine
from tests.test_operations import admin, viewer  # noqa: F401  (fixtures)


# ---------- G1
FAC = [{'location_id': 'A', 'name': 'Near', 'location_type': 'clinic', 'gps_lat': 18.5, 'gps_lng': 73.8},
       {'location_id': 'B', 'name': 'Far', 'location_type': 'warehouse', 'gps_lat': 19.5, 'gps_lng': 73.8}]
ZONES = [{'zone_id': '1', 'location_id': 'A', 'zone_label': 'ILR-01', 'capacity_vials': 1000, 'has_backup_power': 0},
         {'zone_id': '2', 'location_id': 'B', 'zone_label': 'WIC-01', 'capacity_vials': 1000, 'has_backup_power': 1},
         {'zone_id': '3', 'location_id': 'B', 'zone_label': 'DF-01', 'capacity_vials': 1000, 'has_backup_power': 1}]


def test_nearest_any_skipped_when_it_has_no_backup_power():
    r = extras.recommend(18.5, 73.8, 'cold', 500, FAC, ZONES, {})
    assert r['nearest_any']['location_id'] == 'A' and not r['nearest_any']['suitable'] and 'no backup power' in r['nearest_any']['why_not']
    assert r['recommended'][0]['location_id'] == 'B' and r['recommended'][0]['zone']['zone_label'] == 'WIC-01'
    assert [s['location_id'] for s in r['skipped_nearer']] == ['A']


def test_freezer_products_need_freezer_zones_and_space():
    assert extras.recommend(18.5, 73.8, 'freezer', 500, FAC, ZONES, {})['recommended'][0]['zone']['zone_label'] == 'DF-01'
    assert extras.recommend(18.5, 73.8, 'freezer', 500, FAC, ZONES, {'3': 800})['recommended'] == []   # only 200 free
    assert extras.product_kind(-70) == 'freezer' and extras.product_kind(8) == 'cold' and extras.zone_kind('WIF-02') == 'freezer'


def test_nearest_facility_endpoint(admin):
    with original_engine.connect() as c:
        b = c.execute(text("SELECT s.batch_id FROM Shipment s JOIN Trip t ON t.shipment_id=s.shipment_id LIMIT 1")).scalar()
    data = admin[0].get(f'/api/batches/{b}/nearest-facility').json
    assert data['recommended'] and all(r['suitable'] and r['zone']['free_vials'] >= data['quantity'] for r in data['recommended'])
    assert data['recommended'] == sorted(data['recommended'], key=lambda r: r['distance_km'])
    assert admin[0].get(f'/api/batches/{b}/nearest-facility', query_string={'lat': 19.0, 'lng': 73.0}).json['from']['source'] == 'given position'
    assert admin[0].get('/api/batches/NOPE/nearest-facility').status_code == 404


# ---------- G2
def test_code_round_trip_and_tamper_detection():
    code = extras.make_code('BATCH-X-1'); assert extras.parse_code(code) == ('BATCH-X-1', None)
    assert extras.parse_code(code.replace('BATCH-X-1', 'BATCH-X-2'))[1].startswith('check digits')
    assert extras.parse_code('hello')[0] is None and extras.parse_code('FG1||00000000')[0] is None


def test_reconcile_reports_missing_unexpected_and_swap():
    ok = extras.reconcile(['A', 'B'], [extras.make_code('B'), extras.make_code('A')]); assert ok['ok'] and ok['message'].startswith('All')
    bad = extras.reconcile(['A', 'B'], [extras.make_code('A'), extras.make_code('C'), 'junk', extras.make_code('A')])
    assert not bad['ok'] and bad['missing'] == ['B'] and bad['unexpected'] == ['C'] and bad['swap_suspected'] and len(bad['invalid']) == 1 and bad['duplicates'] == ['A']


def test_scan_endpoint_records_result_and_checks_roles(admin, viewer):
    with original_engine.connect() as c:
        sh = c.execute(text('SELECT shipment_id,batch_id FROM Shipment LIMIT 2')).all()
    body = {'stage': 'loading', 'shipment_ids': [sh[0][0]], 'codes': [extras.make_code(sh[0][1])]}
    assert viewer[0].post('/api/scan', json=body).status_code == 403
    good = admin[0].post('/api/scan', json=body).json; assert good['ok'] and good['scan_id']
    swapped = admin[0].post('/api/scan', json={**body, 'codes': [extras.make_code(sh[1][1])]}).json
    assert not swapped['ok'] and swapped['swap_suspected']
    assert admin[0].post('/api/scan', json={**body, 'stage': 'x'}).status_code == 400
    assert admin[0].post('/api/scan', json={**body, 'shipment_ids': ['NOPE']}).status_code == 404
    assert admin[0].get('/api/scan-events').json[0]['scan_id'] >= swapped['scan_id']
    assert admin[0].get(f'/api/batches/{sh[0][1]}/barcode').json['code'] == extras.make_code(sh[0][1])


# ---------- G3
RECS = [{'step': i, 'temp': 4.0 + i / 10} for i in range(20)]


def test_chain_detects_every_tamper_kind():
    h = extras.build_chain(RECS); assert extras.verify_chain(RECS, h)['ok']
    edited = copy.deepcopy(RECS); edited[7]['temp'] = 4.1; r = extras.verify_chain(edited, h); assert not r['ok'] and r['broken_at'] == 7
    assert extras.verify_chain(RECS[:5] + RECS[6:], h)['broken_at'] == 5
    assert extras.verify_chain(RECS[:5] + [RECS[5]] + RECS[5:], h)['broken_at'] == 6
    assert extras.verify_chain(RECS[:3] + [RECS[4], RECS[3]] + RECS[5:], h)['broken_at'] == 3
    assert not extras.verify_chain(RECS[:-2], h)['ok']                              # hashes remain for missing records
    assert extras.verify_chain(RECS[:-2], h[:-2])['ok']                             # tail removed with its hashes: invisible ...
    assert not extras.verify_chain(RECS[:-2], h[:-2], head=h[-1])['ok']             # ... unless the head was saved elsewhere


def test_trip_chain_matches_database_and_audit_chain_seals(admin):
    with original_engine.connect() as c:
        trip = c.execute(text("SELECT chain_id FROM Record_Chain WHERE chain_id LIKE 'trip:%' LIMIT 1")).scalar()
    assert trip, 'run scripts/seal_records.py first'
    v = admin[0].get(f'/api/chain/trips/{trip.split(":")[1]}/verify').json
    assert v['ok'] and v['records'] > 0
    assert admin[0].get('/api/chain/trips/NOPE/verify').status_code == 404
    s = admin[0].post('/api/chain/audit/seal', json={}).json; assert s['total_sealed'] >= 1
    a = admin[0].get('/api/chain/audit/verify').json; assert a['ok'] and a['sealed'] >= 1


def test_chain_verifier_catches_a_changed_database_row(admin):
    with original_engine.connect() as c:
        trip = c.execute(text("SELECT chain_id FROM Record_Chain WHERE chain_id LIKE 'trip:%' LIMIT 1")).scalar().split(':')[1]
        old = c.execute(text('SELECT temp_obs_c FROM Trip_Route_Point WHERE trip_id=:t AND step=3'), {'t': trip}).scalar()
    with original_engine.begin() as c:
        c.execute(text('UPDATE Trip_Route_Point SET temp_obs_c=temp_obs_c+0.5 WHERE trip_id=:t AND step=3'), {'t': trip})
    try:
        r = admin[0].get(f'/api/chain/trips/{trip}/verify').json
        assert not r['ok'] and r['broken_at'] == 3
    finally:
        with original_engine.begin() as c:
            c.execute(text('UPDATE Trip_Route_Point SET temp_obs_c=:o WHERE trip_id=:t AND step=3'), {'o': old, 't': trip})
    assert admin[0].get(f'/api/chain/trips/{trip}/verify').json['ok']


# ---------- G4
def test_buffer_keeps_order_and_resends_safely():
    buf = extras.OfflineBuffer('V1'); got = []
    for i in range(10): buf.add({'t': i})
    calls = {'n': 0}
    def flaky(item, key):
        calls['n'] += 1
        if calls['n'] == 5: return False                    # link drops on the fifth send
        got.append((item['seq'], key)); return True
    assert buf.flush(flaky) == 4 and [s for s, _ in got] == [0, 1, 2, 3] and len(buf.pending()) == 6
    assert buf.flush(flaky) == 6 and [s for s, _ in got] == list(range(10))
    assert len({k for _, k in got}) == 10 and got[0][1] == 'veh-V1-0' and buf.pending() == []


def test_sync_endpoint_orders_stores_once_and_rejects_bad_order(admin):
    veh, base = '45', 10_000_000 + uuid.uuid4().int % 1_000_000          # vehicle 45 carries this batch; large sequence numbers keep the keys apart from real ones
    r = lambda i, t=5.0, dev='DEV-VLOG-045': {'seq': base + i, 'batch_id': 'BATCH-BCG-202401-0057', 'device_id': dev, 'recorded_at': f'2024-06-30T12:{i:02d}:00Z', 'temperature_c': t, 'humidity_pct': 50, 'light_lux': 10, 'shock_g': .1}
    keys = [f'veh-{veh}-{base + i}' for i in (1, 2, 3, 4)]
    try:
        assert admin[0].post('/api/sync/readings', json={'vehicle_id': veh, 'readings': [r(2), r(1)]}).status_code == 400
        a = admin[0].post('/api/sync/readings', json={'vehicle_id': veh, 'readings': [r(1), r(2, 9.5)]}).json
        assert a['stored'] == 2 and a['already_present'] == 0 and a['excursions'][0]['seq'] == base + 2
        b = admin[0].post('/api/sync/readings', json={'vehicle_id': veh, 'readings': [r(1), r(2, 9.5), r(3)]}).json
        assert b['stored'] == 1 and b['already_present'] == 2 and b['last_seq'] == base + 3
        # B13b: a reading from another vehicle's logger is kept as evidence and skipped; the rest of the sync still goes through
        c = admin[0].post('/api/sync/readings', json={'vehicle_id': veh, 'readings': [r(4, dev='DEV-VLOG-001')]}).json
        assert c['stored'] == 0 and c['untrusted'][0]['seq'] == base + 4 and 'registered to vehicle 1' in c['untrusted'][0]['reason']
    finally:
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM Untrusted_Reading WHERE device_id='DEV-VLOG-001' AND vehicle_id='45' AND reason='other_vehicle'"))
        for k in keys:
            mongo.sensor_readings.delete_one({'_id': 'live-' + k})
            with engine.begin() as conn:
                for t in ('live_risk_assessments', 'live_assessments'): conn.execute(text(f'DELETE FROM {t} WHERE reading_id=:id'), {'id': k})
                conn.execute(text('DELETE FROM ingestion_outbox WHERE id=:id'), {'id': k})
