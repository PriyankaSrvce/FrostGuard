"""B13b unknown-device detection: registry check, rule, live engine attacks, simulation, installer output and API."""
import json, uuid
import pytest
from sqlalchemy import text
from backend.config import original_engine
from backend.devices import DeviceRegistry
from backend.early_warning import TripMonitor, threat_score, POLICY_PRECISION
from synthetic.devices import vehicle_logger_id
from synthetic.live import LiveTrip, TRIGGERS, DEVICE_SWAP
from tests.test_operations import admin, viewer  # noqa: F401  (fixtures)
from tests.test_simulation import session, item, run, FAC, VAN   # noqa: F401

REG = DeviceRegistry([
    {'device_id': 'DEV-VLOG-001', 'owner_kind': 'vehicle', 'location_id': None, 'vehicle_id': '1', 'status': 'active'},
    {'device_id': 'DEV-VLOG-002', 'owner_kind': 'vehicle', 'location_id': None, 'vehicle_id': '2', 'status': 'active'},
    {'device_id': 'DEV-VLOG-003', 'owner_kind': 'vehicle', 'location_id': None, 'vehicle_id': '3', 'status': 'lost'},
    {'device_id': 'DEV-TEL-02', 'owner_kind': 'facility', 'location_id': '2', 'vehicle_id': None, 'status': 'active'}])
PROD = {'temp_min_celsius': 2, 'temp_max_celsius': 8, 'light_max_lux': 100, 'vibration_max_g': 2}


def test_registry_check_reasons():
    assert REG.check('DEV-VLOG-001', vehicle_id='1') is None
    assert REG.check('NOPE', vehicle_id='1')[0] == 'unregistered'
    assert REG.check('DEV-VLOG-003', vehicle_id='3')[0] == 'inactive'
    assert REG.check('DEV-VLOG-002', vehicle_id='1')[0] == 'other_vehicle'
    assert REG.check('DEV-TEL-02', vehicle_id='1')[0] == 'other_facility'
    assert REG.check('DEV-TEL-02', location_id='2') is None and REG.check('DEV-TEL-02', location_id='5')[0] == 'other_facility'
    assert REG.check('DEV-VLOG-001', location_id='2', carriers=['1', '7']) is None and REG.check('DEV-VLOG-001', location_id='2', carriers=['7'])[0] == 'other_vehicle'
    assert REG.logger_of('1') == 'DEV-VLOG-001' and REG.logger_of('3') is None and REG.other_vehicle_logger('1') == 'DEV-VLOG-002'
    assert vehicle_logger_id('7') == 'DEV-VLOG-007' and vehicle_logger_id('V') == 'DEV-VLOG-V'


def test_unknown_device_rule_and_policies():
    reading = lambda dev, t=5.0: {'lat': 17.0, 'lng': 78.0, 'temp': t, 'humidity': 40, 'light': 5, 'shock': .1, 'moving': True, 'device': dev}
    for mode in ('ignore', 'use'):
        m = TripMonitor((17, 78), (15, 76), PROD, {'route_deviation': 99, 'long_stop': 99, 'door_light_persistent': 99, 'signal_silence': 3, 'frozen_sensor': 99, 'speed_jump': 9999, 'replayed_readings': 99, 'impact': 99},
                        device_check=lambda d: REG.check(d, vehicle_id='1'), untrusted=mode)
        assert m.update(0, 't0', reading('DEV-VLOG-001')) == [] and m.last_trusted
        new = m.update(1, 't1', reading('DEV-X', 20.0))
        assert new[0].rule == 'unknown_device' and not m.last_trusted and 'not in the device registry' in new[0].reason
        assert [a.rule for a in new] == (['unknown_device'] if mode == 'ignore' else ['unknown_device', 'temperature_out_of_range'])
        rules = [a.rule for k in range(2, 6) for a in m.update(k, f't{k}', reading('DEV-X', 20.0))]
        assert rules.count('unknown_device') == 0                                   # raised once per trip, like every rule
        if mode == 'ignore':                                                         # P2: untrusted readings are missing for every other rule
            assert 'signal_silence' in rules and 'temperature_out_of_range' not in rules and not m.breach_fired
        else:                                                                        # P1 (comparison only): they are evaluated
            assert m.breach_fired and 'signal_silence' not in rules
    assert POLICY_PRECISION['unknown_device'] == 1.0 and threat_score(['unknown_device'], {}) == 1.0


def test_live_engine_substitute_devices():
    def trip(kind=None):
        t = LiveTrip((17.4, 78.5), (14.5, 75.9), 'medium', 2, 8, '2024-06-30 08:00', 5, device_id='DEV-VLOG-002', other_device_id='DEV-VLOG-001')
        if kind: t.trigger(kind, at_step=10, duration_steps=20)
        return [t.step() for _ in range(40)]
    plain = trip()
    assert {f['device'] for f in plain} <= {'DEV-VLOG-002', None} and all(f['truth']['device'] == 'DEV-VLOG-002' for f in plain)
    for kind, dev in (('rogue_device', None), ('cloned_device', 'DEV-VLOG-001'), ('copied_device', 'DEV-VLOG-002')):
        fr = trip(kind)
        assert json.dumps(fr[:10], default=str) == json.dumps(plain[:10], default=str)          # nothing changes before the attack
        swapped = {f['device'] for f in fr[10:30] if f['temp'] is not None}
        assert len(swapped) == 1 and (dev is None and next(iter(swapped)).startswith('DEV-X-') or swapped == {dev})
        assert not any(f['truth']['cooling_on'] for f in fr[10:30]) and all(2 <= f['temp'] <= 8 for f in fr[10:30] if f['temp'] is not None)   # fake normal values while cooling is off
    with pytest.raises(ValueError):
        LiveTrip((17.4, 78.5), (14.5, 75.9), 'medium', 2, 8, '2024-06-30 08:00', 5, device_id='DEV-VLOG-002').trigger('cloned_device')
    assert DEVICE_SWAP <= set(TRIGGERS) and all(TRIGGERS[k]['group'] == 'attack' for k in DEVICE_SWAP)


def test_simulation_refuses_untrusted_readings():
    s = session([{'kind': 'rogue_device', 'start': 12, 'duration_steps': 30}], items=[item(hv=True)])
    ticks = run(s); frames = [f for t in ticks for f in t['frames']]; alerts = [a for t in ticks for a in t['alerts']]
    ud = next(a for a in alerts if a['rule'] == 'unknown_device')
    assert ud['step'] == 12 and s.state()['threat_level'] == 'alert' and s.state()['threat_score'] == 1.0
    bad = [f for f in frames if f['trusted'] is False]
    assert bad and all(f['device'].startswith('DEV-X-') for f in bad) and all(12 <= f['step'] < 42 for f in bad)
    assert all(s.obs[f['step']].get('temp') is None for f in bad)                  # not used for scores or the forecast
    assert 'signal_silence' in [a['rule'] for a in alerts]
    copy = session([{'kind': 'copied_device', 'start': 12, 'duration_steps': 30}]); run(copy)
    assert 'unknown_device' not in [a.rule for a in copy.alerts]                      # the known limit (E15 variant S)


def test_installer_result_in_database():
    with original_engine.connect() as c:
        kinds = dict(c.execute(text('SELECT owner_kind, COUNT(*) FROM Device_Registry GROUP BY owner_kind')).fetchall())
        assert kinds == {'facility': 195, 'vehicle': 50}
        assert c.execute(text('SELECT COUNT(*) FROM Equipment e LEFT JOIN Device_Registry d ON d.device_id=e.device_id WHERE d.device_id IS NULL')).scalar() == 0
        assert c.execute(text("""SELECT COUNT(*) FROM Trip_Route_Point r JOIN Trip t ON t.trip_id=r.trip_id JOIN Shipment s ON s.shipment_id=t.shipment_id
                                 WHERE r.device_id IS NULL OR r.device_id<>CONCAT('DEV-VLOG-', LPAD(s.vehicle_id, 3, '0'))""")).scalar() == 0
        with pytest.raises(Exception):   # the CHECK constraint keeps owner columns consistent
            with original_engine.begin() as w:
                w.execute(text("INSERT INTO Device_Registry(device_id,owner_kind,location_id,vehicle_id,basis) VALUES ('DEV-TEL-01x','vehicle','1',NULL,'test')"))


def test_device_api_register_status_and_ingestion(admin, viewer):
    c = admin[0]; dev = 'TEST-DEV-' + uuid.uuid4().hex[:8]
    lst = c.get('/api/devices', query_string={'owner_kind': 'vehicle'}).json; assert lst['count'] == 50
    assert viewer[0].post('/api/devices', json={'device_id': dev, 'owner_kind': 'facility', 'location_id': '2'}).status_code == 403
    assert c.post('/api/devices', json={'device_id': dev, 'owner_kind': 'facility', 'vehicle_id': '1'}).status_code == 400
    try:
        r = c.post('/api/devices', json={'device_id': dev, 'device_type': 'test_gateway', 'owner_kind': 'facility', 'location_id': '2'}).json
        assert r['status'] == 'active' and r['location_id'] == '2'
        assert c.post('/api/devices', json={'device_id': dev, 'owner_kind': 'facility', 'location_id': '2'}).status_code == 409
        body = {'batch_id': 'BATCH-BCG-202401-0057', 'device_id': dev, 'recorded_at': '2024-06-30T12:00:00Z', 'temperature_c': 5, 'humidity_pct': 40, 'light_lux': 5, 'shock_g': .1}
        dry = c.post('/api/upload/readings', json={'csv': 'batch_id,device_id,recorded_at,temperature_c,humidity_pct,light_lux,shock_g\n' + ','.join(str(body[k]) for k in ('batch_id', 'device_id', 'recorded_at', 'temperature_c', 'humidity_pct', 'light_lux', 'shock_g')), 'dry_run': True}).json
        assert dry['accepted'] == 1
        assert c.post(f'/api/devices/{dev}/status', json={'status': 'lost'}).json['status'] == 'lost'
        res = c.post('/api/sensor-readings', json=body, headers={'Idempotency-Key': 'dev-test-' + dev})
        assert res.status_code == 403 and 'marked lost' in res.json['error']
        u = c.get('/api/devices/untrusted').json
        assert u['items'][0]['device_id'] == dev and u['items'][0]['reason'] == 'inactive' and u['by_reason']['inactive'] >= 1
        assert c.post('/api/devices/NOPE-NOPE/status', json={'status': 'lost'}).status_code == 404
    finally:
        with original_engine.begin() as w:
            for sql in ('DELETE FROM Untrusted_Reading WHERE device_id=:d', 'DELETE FROM Device_Registry WHERE device_id=:d', 'DELETE FROM Equipment WHERE device_id=:d', 'DELETE FROM ingestion_outbox WHERE id=:k'):
                w.execute(text(sql), {'d': dev, 'k': 'dev-test-' + dev})
