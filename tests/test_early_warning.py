"""Early-warning rules, limits file, cyber signals, database output and the dispatch guard."""
import json
from datetime import datetime
import pytest
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from backend.config import original_engine
from backend import early_warning as ew, cyber_signals as cs

PRODUCT = {'temp_min_celsius': 2, 'temp_max_celsius': 8, 'light_max_lux': 50, 'vibration_max_g': 2.0}
ORIGIN, DEST = (12.0, 77.0), (13.0, 77.0)   # about 111 km due north
LIMITS = {'route_deviation': 2.0, 'long_stop': 3, 'door_light_persistent': 2, 'signal_silence': 3, 'frozen_sensor': 4, 'speed_jump': 120.0, 'replayed_readings': 1, 'impact': 1.0}

def reading(**kw):
    base = {'lat': 12.5, 'lng': 77.0, 'temp': 5.0, 'humidity': 40.0, 'light': 5.0, 'shock': 0.1, 'moving': True}
    base.update(kw); return base

def feed(rows, limits=LIMITS):
    m = ew.TripMonitor(ORIGIN, DEST, PRODUCT, limits); alerts = []
    for i, r in enumerate(rows):
        alerts += m.update(i, f'2024-05-01 {i // 6:02d}:{(i % 6) * 10:02d}:00', r)
    return m, alerts

def rules(alerts):
    return [a.rule for a in alerts]

def test_normal_readings_raise_nothing():
    _, alerts = feed([reading(temp=5.0 + (i % 3) * .1, humidity=40 + i, light=5 + i * .1, shock=.1 + i * .001) for i in range(30)])
    assert alerts == []

def test_route_deviation_uses_distance_from_planned_line():
    _, alerts = feed([reading(lng=77.0 + 0.05)])   # 0.05 degrees of longitude is about 5.4 km east of the line
    assert rules(alerts) == ['route_deviation'] and 'km from the planned route' in alerts[0].reason

def test_long_stop_fires_once_at_the_limit():
    _, alerts = feed([reading(moving=False, temp=5 + i * .1, humidity=40 + i, light=1 + i, shock=.1 + i / 100) for i in range(8)])
    assert rules(alerts) == ['long_stop'] and alerts[0].step == 2

def test_silence_frozen_and_replay():
    _, a = feed([reading(lat=None, lng=None, temp=None, humidity=None, light=None, shock=None) for _ in range(4)])
    assert rules(a) == ['signal_silence']
    _, a = feed([reading(temp=5.0, humidity=40 + i, light=1 + i, shock=.1 + i / 100) for i in range(6)])
    assert rules(a) == ['frozen_sensor']
    _, a = feed([reading(temp=5.0), reading(temp=6, humidity=41, light=7, shock=.2), reading(temp=5.2), reading(temp=6.1, humidity=41, light=7, shock=.2)])
    assert 'replayed_readings' in rules(a)

def test_light_must_persist_and_impact_uses_the_product_limit():
    _, a = feed([reading(light=300, humidity=40 + i, shock=.1 + i / 100) for i in range(1)] + [reading(light=5, humidity=50)])
    assert a == []
    _, a = feed([reading(light=300, humidity=40), reading(light=290, humidity=41)])
    assert rules(a) == ['door_light_persistent']
    _, a = feed([reading(shock=2.5)])
    assert rules(a) == ['impact'] and '2.50 g' in a[0].reason and '2 g' in a[0].reason

def test_speed_jump_and_temperature_breach_and_reasons():
    _, a = feed([reading(lat=12.5), reading(lat=12.9)])   # 44 km in 10 minutes
    assert 'speed_jump' in rules(a)
    _, a = feed([reading(temp=9.1)])
    assert rules(a) == ['temperature_out_of_range'] and a[0].severity == 'critical'
    for x in a: assert x.reason and x.action

def test_limits_none_only_records_statistics():
    m, alerts = feed([reading(moving=False)] * 5, None)
    assert alerts == [] and m.stats['long_stop'] == 5

def test_threat_score_noisy_or():
    p = {'a': 0.5, 'b': 0.5}
    assert ew.threat_score([], p) == 0 and ew.threat_score(['a'], p) == 0.5 and ew.threat_score(['a', 'b'], p) == 0.75

def test_shipped_limits_cover_every_rule_and_strict_is_not_weaker():
    L = ew.load_limits()
    for prof in ('standard', 'strict'):
        assert set(ew.RULES) <= set(L['profiles'][prof]) and 0 < L['profiles'][prof]['alert_score'] < 1
        assert all(0 < v < 1 for v in L['precision'][prof].values())
    for r in ('route_deviation', 'long_stop', 'signal_silence', 'frozen_sensor', 'speed_jump'):
        assert L['profiles']['strict'][r] <= L['profiles']['standard'][r]
    assert L['meta']['experiment'] == 'E6' and L['meta']['calibrated_on_seed']

def test_cyber_signals():
    t = lambda h, m=0: datetime(2024, 5, 1, h, m)
    rows = [{'actor': 'eve', 'action': 'login_failed', 'detail': '', 'created_at': t(3, i)} for i in range(10)]
    rows += [{'actor': 'eve', 'action': 'login_failed', 'detail': '', 'created_at': t(9, i * 5)} for i in range(3)]
    rows += [{'actor': 'ann', 'action': 'quarantine_transition', 'detail': 'pending -> released', 'created_at': t(2)},
             {'actor': 'ann', 'action': 'quarantine_transition', 'detail': 'pending -> released', 'created_at': t(10)},
             {'actor': 'bob', 'action': 'role_change', 'detail': 'viewer -> admin', 'created_at': t(11)}]
    found = {f['rule'] for f in cs.scan(rows)}
    assert found == {'failed_login_burst', 'off_hours_release', 'privileged_role_change'}
    assert len(cs.off_hours_releases(rows)) == 1 and len(cs.failed_login_bursts(rows)) == 1

def scalar(sql, **p):
    with original_engine.connect() as conn:
        return conn.execute(text(sql), p).scalar()

def test_every_stored_alert_has_a_reason_and_incidents_exist_for_breaches():
    assert scalar("SELECT COUNT(*) FROM Threat_Event WHERE detector LIKE 'rule:%'") > 0
    assert scalar("SELECT COUNT(*) FROM Threat_Event WHERE reason IS NULL OR reason=''") == 0
    assert scalar("SELECT COUNT(*) FROM Threat_Event e WHERE e.event_type='temperature_out_of_range' AND e.incident_id IS NULL") == 0

def test_high_value_products_use_the_strict_profile():
    assert scalar("SELECT COUNT(*) FROM High_Value_Product") >= 1
    assert scalar("SELECT COUNT(*) FROM Threat_Event e JOIN Trip t USING(trip_id) JOIN Shipment s ON s.shipment_id=t.shipment_id JOIN Batch b ON b.batch_id=s.batch_id "
                  "JOIN High_Value_Product h ON h.product_id=b.product_id WHERE e.detector LIKE 'rule:%' AND e.detector NOT LIKE '%strict'") == 0

def _try_dispatch(batch):
    with original_engine.connect() as conn:
        tx = conn.begin()
        try:
            conn.execute(text("""INSERT INTO Shipment(shipment_id,batch_id,origin_location,destination_loc,vehicle_id,origin_zone_id,dest_zone_id,departed_at,arrived_at,shipment_status,mongo_gps_ref)
                SELECT 'TEST-GUARD',:b,origin_location,destination_loc,vehicle_id,origin_zone_id,dest_zone_id,departed_at,arrived_at,shipment_status,mongo_gps_ref FROM Shipment LIMIT 1"""), {'b': batch})
        finally:
            tx.rollback()

def test_dispatch_guard_blocks_quarantined_batches_only():
    blocked = scalar("SELECT batch_id FROM quarantine_orders WHERE status IN ('pending','acknowledged') LIMIT 1")
    free = scalar("SELECT batch_id FROM Batch WHERE batch_id NOT IN (SELECT batch_id FROM quarantine_orders) LIMIT 1")
    with pytest.raises(SQLAlchemyError, match='dispatch blocked'):
        _try_dispatch(blocked)
    _try_dispatch(free)   # accepted (then rolled back)
    assert scalar("SELECT COUNT(*) FROM Shipment WHERE shipment_id='TEST-GUARD'") == 0
