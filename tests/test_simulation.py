"""Phase 6 live simulation: engine (synthetic/live.py), session logic (backend/simulation.py), API, saved scenarios and recordings."""
import json, uuid
import pytest
from sqlalchemy import text
from synthetic.live import LiveTrip, TRIGGERS
from backend import simulation as S
from backend.app import app
from backend.config import ROOT, original_engine
from tests.test_operations import admin, viewer, signed_in, drop_user  # noqa: F401  (fixtures and helpers)

PROD = {'product_id': '9', 'name': 'Test vaccine', 'temp_min_celsius': 2.0, 'temp_max_celsius': 8.0, 'humidity_max_pct': 60.0, 'light_max_lux': 100.0, 'vibration_max_g': 2.0, 'nominal_shelf_days': 365.0}
W = {'thermal': .4, 'humidity': .1, 'light': .1, 'mechanical': .1, 'age': .3}
ZERO = {k: 0.0 for k in W}
def item(bid='B1', doses=1000, prod=PROD, hv=False):
    return {'batch_id': bid, 'doses': doses, 'quantity_current': 5000, 'high_value': hv, 'expiry_date': '2025-06-30', 'manufactured_date': '2024-01-01', 'product': dict(prod), 'baseline': dict(ZERO), 'weights': dict(W)}
FAC = [{'location_id': 'O', 'name': 'Origin', 'location_type': 'manufacturer', 'gps_lat': 17.4, 'gps_lng': 78.5},
       {'location_id': 'D', 'name': 'Dest', 'location_type': 'clinic', 'gps_lat': 14.5, 'gps_lng': 75.9},
       {'location_id': 'F', 'name': 'Backup store', 'location_type': 'warehouse', 'gps_lat': 16.0, 'gps_lng': 77.0}]
ZONES = [{'zone_id': 'z1', 'location_id': 'F', 'zone_label': 'WIC-01', 'capacity_vials': 100000, 'has_backup_power': 1}]
VAN = {'vehicle_id': 'V', 'registration': 'T-1', 'vehicle_type': 'van', 'refrigeration_type': 'passive', 'insulation_rating': 'medium', 'max_load_vials': 15000, 'assigned_driver': 'D'}
def session(triggers=(), items=None, seed=4, vehicle=VAN):
    return S.SimSession({'origin': FAC[0], 'destination': FAC[1], 'vehicle': vehicle, 'items': items or [item()]}, seed, '2024-06-30T08:00:00', triggers, FAC, ZONES, {})
def run(s):
    out = []
    while not s.done: out.append(s.advance(5))
    return out


# ---------- engine
def test_engine_is_deterministic_and_trigger_stream_is_stable():
    def frames(trig_live):
        t = LiveTrip((17.4, 78.5), (14.5, 75.9), 'medium', 2, 8, '2024-06-30 08:00', 11); out = []
        if not trig_live: t.trigger('cooling_failure', at_step=10, duration_steps=20)
        for k in range(60):
            if trig_live and k == 10: t.trigger('cooling_failure', duration_steps=20)
            out.append(t.step())
        return json.dumps(out, default=str)
    assert frames(True) == frames(True) == frames(False)     # live trigger at step 10 == scheduled trigger at step 10


def test_engine_triggers_change_the_physics():
    t = LiveTrip((17.4, 78.5), (14.5, 75.9), 'medium', 2, 8, '2024-06-30 08:00', 3)
    with pytest.raises(ValueError): t.trigger('meteor')
    for _ in range(5): t.step()
    t.trigger('jamming', duration_steps=4)
    with pytest.raises(ValueError): t.trigger('jamming')
    fr = [t.step() for _ in range(4)]
    assert all(f['temp'] is None and f['lat'] is None for f in fr) and fr[0]['active'] == ['jamming']
    t.trigger('door_open', duration_steps=3); fr = [t.step() for _ in range(3)]
    assert not any(f['moving'] for f in fr) and fr[1]['truth']['door_open'] and fr[1]['light'] > 50
    assert set(TRIGGERS) >= {'cooling_failure', 'door_open', 'accident', 'long_delay', 'power_cut'}     # plan item A6


# ---------- loading rules
def test_check_load_rules():
    assert S.check_load(VAN, [item(doses=16000)])['ok'] is False                                 # over capacity (and over stock)
    frozen = {**PROD, 'temp_min_celsius': -20.0, 'temp_max_celsius': -15.0}
    r = S.check_load(VAN, [item(), item('B2', prod=frozen)]); assert not r['ok'] and 'different temperatures' in ' '.join(r['errors'])
    ok = S.check_load({**VAN, 'refrigeration_type': 'dry_ice'}, [item(hv=True)])
    assert ok['ok'] and ok['set_range'] == [2.0, 8.0] and any('Dry ice' in w for w in ok['warnings']) and any('strict' in w for w in ok['warnings'])
    assert not S.check_load(VAN, [])['ok']


# ---------- session logic (no database)
def test_cooling_failure_turns_red_and_recommends_a_facility():
    s = session([{'kind': 'cooling_failure', 'start': 10, 'duration_steps': 48}]); ticks = run(s)
    frames = [f for t in ticks for f in t['frames']]; rules = [a['rule'] for t in ticks for a in t['alerts']]
    assert 'temperature_out_of_range' in rules and s.state()['level'] == 'red'
    order = ['green', 'amber', 'red']; lv = [order.index(f['level']) for f in frames]
    assert lv == sorted(lv) and lv[0] == 0                                  # line goes green -> (amber) -> red and never back (A4)
    rec = s.state()['recommendation']; assert rec and rec['recommended'][0]['location_id'] == 'F'
    b = s.state()['batches'][0]; assert b['thermal_readings'] > 0 and b['affected'] and b['quarantine'] in ('recommended', 'review on arrival')
    assert 'Incident' in s.state()['incident_summary'] and s.scenario()['triggers'][0]['kind'] == 'cooling_failure'


def test_power_cut_is_silence_then_synced_readings():
    s = session([{'kind': 'power_cut', 'start': 8, 'duration_steps': 12}]); ticks = run(s)
    frames = [f for t in ticks for f in t['frames']]; late = [l for t in ticks for l in t['late']]
    assert all(f['buffered'] and f['temp'] is None for f in frames[8:20])
    assert sorted(l['step'] for l in late) == list(range(8, 20)) and all(l['received_step'] == 20 for l in late)
    assert 'signal_silence' in [a['rule'] for t in ticks for a in t['alerts']]
    assert s.buffer.pending() == []


def test_high_value_load_uses_strict_profile_and_same_seed_replays_exactly():
    a, b = session(items=[item(hv=True)], seed=9), session(items=[item(hv=True)], seed=9)
    assert a.profile == 'strict' and json.dumps(run(a), default=str) == json.dumps(run(b), default=str)


# ---------- API
def ids():
    with original_engine.connect() as c:
        rows_ = c.execute(text("SELECT b.batch_id FROM Batch b JOIN Product p ON p.product_id=b.product_id WHERE b.current_location='2' AND b.deleted_at IS NULL AND p.temp_max_celsius>0 ORDER BY b.batch_id LIMIT 2")).scalars().all()
    return [{'batch_id': r, 'doses': 2000} for r in rows_]


def test_options_batches_and_load_check(admin):
    c = admin[0]
    o = c.get('/api/sim/options').json
    assert len(o['facilities']) == 50 and len(o['vehicles']) == 50 and len(o['triggers']) == len(TRIGGERS) and o['scenarios']
    bs = c.get('/api/sim/batches', query_string={'origin': '2'}).json['items']; assert bs and all(b['code'].startswith('FG1|') for b in bs)
    assert c.post('/api/sim/check-load', json={'vehicle_id': '1', 'origin': '2', 'items': ids()}).json['ok']
    bad = c.post('/api/sim/check-load', json={'vehicle_id': '3', 'origin': '2', 'items': ids()}).json      # motorcycle, 2,000 doses
    assert not bad['ok'] and 'capacity' in bad['errors'][0]
    assert not c.post('/api/sim/check-load', json={'vehicle_id': '1', 'origin': '4', 'items': ids()}).json['ok']   # not stored there


def test_session_lifecycle_and_ownership(admin):
    c = admin[0]; body = {'origin': '2', 'destination': '41', 'vehicle_id': '2', 'items': ids(), 'seed': 4}
    assert c.post('/api/sim/sessions', json={**body, 'destination': '2'}).status_code == 400
    assert c.post('/api/sim/sessions', json={**body, 'triggers': [{'kind': 'meteor'}]}).status_code == 400
    r = c.post('/api/sim/sessions', json={**body, 'scan_codes': []}).json
    sid = r['meta']['id']; assert r['scan']['missing'] and r['state']['level'] == 'green' and r['meta']['set_range'] == [2.0, 8.0]
    a = c.post(f'/api/sim/sessions/{sid}/advance', json={'steps': 10}).json; assert len(a['frames']) == 10 and a['state']['step'] == 10
    assert c.post(f'/api/sim/sessions/{sid}/advance', json={'steps': 31}).status_code == 400
    t = c.post(f'/api/sim/sessions/{sid}/trigger', json={'kind': 'cooling_failure'}).json; assert t['trigger']['start'] == 10
    assert c.post(f'/api/sim/sessions/{sid}/trigger', json={'kind': 'cooling_failure'}).status_code == 409
    sc = c.get(f'/api/sim/sessions/{sid}/scenario').json; assert sc['triggers'][0]['kind'] == 'cooling_failure' and sc['seed'] == 4
    other, name = signed_in('viewer')
    try:
        assert other.post(f'/api/sim/sessions/{sid}/advance', json={'steps': 1}).status_code == 404     # sessions belong to their user
        assert other.get('/api/sim/options').status_code == 200                                         # but every role may simulate
    finally:
        other.__exit__(None, None, None); drop_user(name)
    # replaying the saved scenario through the API gives the same frames as the original run
    rest = []
    while True:
        p = c.post(f'/api/sim/sessions/{sid}/advance', json={'steps': 30}).json; rest += p['frames']
        if p['state']['done']: break
    r2 = c.post('/api/sim/sessions', json={**body, 'triggers': sc['triggers']}).json; sid2 = r2['meta']['id']; again = []
    while True:
        p = c.post(f'/api/sim/sessions/{sid2}/advance', json={'steps': 30}).json; again += p['frames']
        if p['state']['done']: break
    assert json.dumps(a['frames'] + rest) == json.dumps(again)


def test_simulation_writes_nothing(admin):
    def counts():
        with original_engine.connect() as c:
            return [c.execute(text(f'SELECT COUNT(*) FROM {t}')).scalar() for t in ('Threat_Event', 'Incident_Report', 'ingestion_outbox', 'quarantine_orders', 'Trip')]
    before = counts(); c = admin[0]
    sid = c.post('/api/sim/sessions', json={'origin': '2', 'destination': '41', 'vehicle_id': '2', 'items': ids(), 'seed': 4, 'triggers': [{'kind': 'cooling_failure', 'start': 5, 'duration_steps': 48}]}).json['meta']['id']
    for _ in range(6): c.post(f'/api/sim/sessions/{sid}/advance', json={'steps': 30})
    assert counts() == before


# ---------- saved scenarios and recordings (G8)
def test_saved_scenarios_replay_to_their_recordings(admin):
    index = json.loads((ROOT / 'frontend/demo/recordings/index.json').read_text()); assert len(index) >= 7
    for entry in index:
        sc = admin[0].get(f"/api/sim/scenarios/{entry['name']}").json
        rec = json.loads((ROOT / 'frontend/demo/recordings' / f"{entry['name']}.json").read_text())
        r = admin[0].post('/api/sim/sessions', json={k: sc[k] for k in ('origin', 'destination', 'vehicle_id', 'items', 'seed', 'start', 'triggers')}).json
        sid, frames = r['meta']['id'], []
        while True:
            p = admin[0].post(f'/api/sim/sessions/{sid}/advance', json={'steps': 30}).json; frames += p['frames']
            if p['state']['done']: break
        assert len(frames) == len(rec['ticks']) and p['state']['level'] == entry['final_level'], entry['name']
        assert [f['level'] for f in frames] == [t['frames'][0]['level'] for t in rec['ticks']], entry['name']
    assert admin[0].get('/api/sim/scenarios/..%2Fsecret').status_code in (400, 404)
    assert 'FROSTGUARD_RECORDINGS' in (ROOT / 'frontend/demo/recordings/bundle.js').read_text()[:300]
