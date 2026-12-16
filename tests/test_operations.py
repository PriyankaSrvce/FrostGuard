"""Phase 4 operations API: alerts, acknowledgement, escalation, email outbox, users, exports, upload, procedures, graph, MongoDB queries."""
import uuid
import pytest
from sqlalchemy import text
from werkzeug.security import generate_password_hash
from backend.app import app
from backend.config import original_engine, dataset_mongo
from backend import operations


def make_user(role):
    name = 'ops_' + uuid.uuid4().hex[:12]; h = generate_password_hash('start-pass')
    dataset_mongo('original').app_users.insert_one({'username': name, 'email': name + '@example.test', 'password_hash': h, 'role': role})
    with original_engine.begin() as conn:
        conn.execute(text('INSERT INTO app_users(username,password_hash,role) VALUES (:u,:h,:r)'), {'u': name, 'h': h, 'r': role})
    return name


def drop_user(name):
    dataset_mongo('original').app_users.delete_one({'username': name})
    with original_engine.begin() as conn:
        conn.execute(text('DELETE FROM app_users WHERE username=:u'), {'u': name})


def signed_in(role):
    name = make_user(role); client = app.test_client(); client.__enter__()
    with client.session_transaction() as state:
        state.update(username=name, role=role, csrf='ops-test', dataset='original')
    client.environ_base['HTTP_X_CSRF_TOKEN'] = 'ops-test'
    return client, name


@pytest.fixture
def admin():
    client, name = signed_in('admin'); yield client, name; client.__exit__(None, None, None); drop_user(name)


@pytest.fixture
def viewer():
    client, name = signed_in('viewer'); yield client, name; client.__exit__(None, None, None); drop_user(name)


@pytest.fixture
def incident():
    with original_engine.begin() as conn:
        iid = conn.execute(text("SELECT i.incident_id FROM Incident_Report i JOIN Threat_Event e ON e.incident_id=i.incident_id WHERE i.acknowledged_at IS NULL AND e.severity='critical' GROUP BY i.incident_id LIMIT 1")).scalar()
    yield iid
    with original_engine.begin() as conn:
        conn.execute(text("UPDATE Incident_Report SET acknowledged_by=NULL, acknowledged_at=NULL, status='open', escalation_level=0, escalated_at=NULL, created_at=NOW() WHERE incident_id=:i"), {'i': iid})
        conn.execute(text('DELETE FROM Alert_Notification WHERE incident_id=:i'), {'i': iid})


def test_alert_list_needs_sign_in_and_shows_counts(admin):
    with app.test_client() as anon:
        assert anon.get('/api/alerts').status_code == 401
    data = admin[0].get('/api/alerts', query_string={'limit': 5}).json
    assert len(data['items']) == 5 and data['counts']['total'] >= data['counts']['unacknowledged'] > 0
    assert {'incident_id', 'severity', 'high_value', 'escalation_level'} <= set(data['items'][0])
    assert data['items'][0]['severity'] in ('critical', 'high', 'medium', 'low')


def test_acknowledge_roles_and_once_only(admin, viewer, incident):
    assert viewer[0].post(f'/api/alerts/{incident}/acknowledge', json={}).status_code == 403
    assert admin[0].post(f'/api/alerts/{incident}/acknowledge', json={}).status_code == 200
    assert admin[0].post(f'/api/alerts/{incident}/acknowledge', json={}).status_code == 409
    assert admin[0].post('/api/alerts/99999999/acknowledge', json={}).status_code == 404
    detail = admin[0].get(f'/api/alerts/{incident}').json
    assert detail['incident']['acknowledged_by'] == admin[1] and detail['events'] and 'Recommended actions' in detail['summary']


def test_escalation_follows_policy_minutes(admin, incident):
    m = operations.ESCALATION_MINUTES
    with original_engine.begin() as conn:
        conn.execute(text('UPDATE Incident_Report SET created_at=DATE_SUB(NOW(), INTERVAL :m MINUTE) WHERE incident_id=:i'), {'m': m + 1, 'i': incident})
    admin[0].get('/api/alerts', query_string={'limit': 1})
    with original_engine.connect() as conn:
        assert conn.execute(text('SELECT escalation_level FROM Incident_Report WHERE incident_id=:i'), {'i': incident}).scalar() == 1
    with original_engine.begin() as conn:
        conn.execute(text('UPDATE Incident_Report SET created_at=DATE_SUB(NOW(), INTERVAL :m MINUTE) WHERE incident_id=:i'), {'m': 2 * m + 1, 'i': incident})
    admin[0].get('/api/alerts', query_string={'limit': 1})
    with original_engine.connect() as conn:
        assert conn.execute(text('SELECT escalation_level FROM Incident_Report WHERE incident_id=:i'), {'i': incident}).scalar() == 2


def test_email_queue_without_smtp_is_skipped_and_not_duplicated(admin, viewer, monkeypatch, incident):
    monkeypatch.delenv('SMTP_HOST', raising=False)
    assert viewer[0].post('/api/alerts/notify', json={}).status_code == 403
    first = admin[0].post('/api/alerts/notify', json={}).json
    assert first['queued'] > 0 and first['smtp_configured'] is False
    assert admin[0].post('/api/alerts/notify', json={}).json['queued'] == 0
    items = admin[0].get('/api/alerts-notifications').json['items']
    assert items and {i['status'] for i in items} <= {'skipped'}


def test_live_scores_and_batch_threats(admin):
    s = admin[0].get('/api/live-scores').json
    assert s['incidents']['incidents'] > 0 and s['forecast_alerts'] > 0 and s['events_by_type']
    alert = admin[0].get('/api/alerts', query_string={'limit': 1}).json['items'][0]
    t = admin[0].get(f"/api/batches/{alert['batch_id']}/threats").json
    assert t['events'] and t['incidents'] and 'high_value' in t


def test_user_management_rules(admin, viewer):
    assert viewer[0].get('/api/users').status_code == 403
    users = admin[0].get('/api/users').json
    assert {u['username'] for u in users['items']} >= {admin[1], viewer[1]}
    assert admin[0].post(f'/api/users/{viewer[1]}/role', json={'role': 'nonsense'}).status_code == 400
    assert admin[0].post(f'/api/users/{admin[1]}/role', json={'role': 'viewer'}).status_code == 409
    assert admin[0].post(f'/api/users/{viewer[1]}/role', json={'role': 'warehouse_officer'}).json['role'] == 'warehouse_officer'
    assert admin[0].post('/api/users/no_such_user/role', json={'role': 'viewer'}).status_code == 404


def test_password_reset_and_change_work_for_login(admin):
    target = make_user('viewer')
    try:
        temp = admin[0].post(f'/api/users/{target}/reset-password', json={}).json['temporary_password']
        with app.test_client() as c:
            assert c.post('/api/login', json={'username': target, 'password': 'start-pass'}).status_code == 401
            login = c.post('/api/login', json={'username': target, 'password': temp}); assert login.status_code == 200
            c.environ_base['HTTP_X_CSRF_TOKEN'] = login.json['csrf']
            assert c.post('/api/password', json={'current_password': 'wrong', 'new_password': 'another-pass'}).status_code == 403
            assert c.post('/api/password', json={'current_password': temp, 'new_password': 'xy'}).status_code == 400
            assert c.post('/api/password', json={'current_password': temp, 'new_password': 'another-pass'}).status_code == 200
        with app.test_client() as c:
            assert c.post('/api/login', json={'username': target, 'password': 'another-pass'}).status_code == 200
    finally:
        drop_user(target)


def test_csv_export_and_formula_safety(admin):
    r = admin[0].get('/api/export/batches.csv'); assert r.status_code == 200 and r.headers['content-type'].startswith('text/csv')
    lines = r.text.strip().splitlines(); assert lines[0].startswith('batch_id,') and len(lines) > 100
    assert admin[0].get('/api/export/nothing.csv').status_code == 404
    assert operations.csv_safe('=HYPERLINK("x")') == "'=HYPERLINK(\"x\")" and operations.csv_safe('plain') == 'plain'
    assert 'days_left' in admin[0].get('/api/export/expiring.csv', query_string={'days': 365}).text.splitlines()[0]


def test_expiring_list_orders_by_date(admin):
    d = admin[0].get('/api/expiring', query_string={'days': 120}).json
    dates = [i['expiry_date'] for i in d['items']]
    assert d['items'] and dates == sorted(dates) and all(0 <= i['days_left'] <= 120 for i in d['items'])


def test_csv_upload_dry_run_validates_without_writing(admin, viewer):
    batch = admin[0].get('/api/batches', query_string={'page_size': 1}).json
    bid = (batch.get('items') or batch.get('batches'))[0]['batch_id']
    with original_engine.connect() as conn:   # B13b: a device registered where the batch is, or the logger of a vehicle that carried it
        dev = conn.execute(text('SELECT d.device_id FROM Device_Registry d JOIN Batch b ON b.current_location=d.location_id WHERE b.batch_id=:b UNION ALL '
                                "SELECT CONCAT('DEV-VLOG-', LPAD(vehicle_id, 3, '0')) FROM Shipment WHERE batch_id=:b LIMIT 1"), {'b': bid}).scalar()
    good = f"{bid},{dev},2026-01-01T00:00:00+00:00,4.5,40,10,0.1\n"
    bad = (f"{bid},{dev},2026-01-01T00:00:00+00:00,4.5,140,10,0.1\nNOPE,{dev},2026-01-01T00:00:00+00:00,4.5,40,10,0.1\n"
           f"{bid},DEV-X,2026-01-01T00:00:00+00:00,4.5,40,10,0.1\n")
    head = 'batch_id,device_id,recorded_at,temperature_c,humidity_pct,light_lux,shock_g\n'
    ok = admin[0].post('/api/upload/readings', json={'csv': head + good + bad, 'dry_run': True}).json
    assert ok['rows'] == 4 and ok['accepted'] == 1 and ok['rejected'] == 3 and {e['line'] for e in ok['errors']} == {3, 4, 5}
    assert 'not in the device registry' in next(e['error'] for e in ok['errors'] if e['line'] == 5)
    assert admin[0].post('/api/upload/readings', json={'csv': 'a,b\n1,2', 'dry_run': True}).status_code == 400
    assert viewer[0].post('/api/upload/readings', json={'csv': head + good}).status_code == 403


def test_stored_procedures_are_used(admin):
    with original_engine.connect() as conn:
        bid = conn.execute(text('SELECT parent_batch_id FROM Batch WHERE parent_batch_id IS NOT NULL LIMIT 1')).scalar()
    lin = admin[0].get(f'/api/batches/{bid}/lineage').json
    assert lin['procedure'] == 'sp_lineage' and lin['items'][0] == {'batch_id': bid, 'depth': 0} and len(lin['items']) >= 2
    e = admin[0].get(f'/api/batches/{bid}/ersl', query_string={'penalty_per_unit': 0}).json
    assert e['procedure'] == 'sp_evaluate_ersl' and e['result']['penalty_days'] == 0 and e['result']['ersl_days'] == e['result']['original_remaining_days'] or e['result']['ersl_days'] == 0
    assert admin[0].get('/api/batches/NOPE/lineage').status_code == 404


def test_risk_graph_has_split_and_shared_vehicle_edges(admin):
    with original_engine.connect() as conn:
        bid = conn.execute(text('SELECT parent_batch_id FROM Batch WHERE parent_batch_id IS NOT NULL LIMIT 1')).scalar()
    g = admin[0].get(f'/api/batches/{bid}/graph').json
    ids = {n['batch_id'] for n in g['nodes']}
    assert bid in ids and any(n['root'] for n in g['nodes'])
    assert all(e['source'] in ids and e['target'] in ids for e in g['edges']) and any(e['type'] == 'split' for e in g['edges'])
    assert 'not proven spread' in g['note']


def test_mongo_summary_and_location_query(admin):
    with original_engine.connect() as conn:
        bid = conn.execute(text('SELECT batch_id FROM Master_Telemetry_Observation LIMIT 1')).scalar()
    s = admin[0].get(f'/api/batches/{bid}/sensor-summary').json
    assert s['n'] > 0 and s['temp_min'] <= s['temp_avg'] <= s['temp_max']
    with original_engine.connect() as conn:
        lat, lng = conn.execute(text('SELECT lat_obs,lng_obs FROM Trip_Route_Point WHERE lat_obs IS NOT NULL LIMIT 1')).first()
    near = admin[0].get('/api/geo/trips-near', query_string={'lat': lat, 'lng': lng, 'km': 5}).json
    assert near['items'] and near['items'][0]['closest_km'] <= 5 and near['items'] == sorted(near['items'], key=lambda i: i['closest_km'])
    assert admin[0].get('/api/geo/trips-near', query_string={'lat': 95, 'lng': 0}).status_code in (400, 422)
