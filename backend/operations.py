"""Phase 4 operations API: alerts, acknowledgement and escalation, email queue, user management, exports, CSV upload,
lineage and shelf-life via stored procedures, risk-spread graph, MongoDB location and summary queries.
Built with build_router() so it can reuse the app's session guard without a circular import. Trip, threat and incident tables exist only in
the original database, so those queries always use original_engine."""
import csv, hashlib, io, logging, os, secrets, smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from typing import Any, Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict
from pymongo.errors import PyMongoError
from sqlalchemy import text
from werkzeug.security import check_password_hash, generate_password_hash

from backend.devices import check_reading
from backend.config import dataset_mongo, original_engine, mongo

log = logging.getLogger('frostguard.operations')
ROLES = ('admin', 'quality_manager', 'warehouse_officer', 'viewer')
ACK_ROLES = ('admin', 'quality_manager', 'warehouse_officer')
SEVERITY_RANK = {'critical': 3, 'high': 2, 'medium': 1, 'low': 0}
# Operating policy, not an experimental result: minutes an incident may stay unacknowledged before each escalation step.
# 30 minutes is a placeholder for the owning organisation to set (recorded in the decision log); max 2 steps.
ESCALATION_MINUTES = int(os.environ.get('ESCALATION_MINUTES', '30'))
MAX_ESCALATION = 2
SNAPSHOT_DATE = '2024-06-30'  # the project's dataset reference date (same value the API reports)
UPLOAD_MAX_ROWS = 500
EXPORTS = {
    'batches': 'SELECT batch_id,product_id,product_name,facility_name,current_location,expiry_date,cpis_value,risk_tier,effective_remaining_days FROM vw_batch_dashboard ORDER BY batch_id',
    'alerts': 'SELECT incident_id,trip_id,batch_id,opened_at,status,acknowledged_by,acknowledged_at,escalation_level FROM Incident_Report ORDER BY incident_id',
    'audit': 'SELECT id,actor,action,batch_id,detail,created_at FROM audit_log ORDER BY id',
}


class RolePayload(BaseModel):
    model_config = ConfigDict(extra='allow')
    role: str


class PasswordPayload(BaseModel):
    model_config = ConfigDict(extra='allow')
    current_password: str
    new_password: str


class UploadPayload(BaseModel):
    model_config = ConfigDict(extra='allow')
    csv: str
    dry_run: bool = True


def csv_safe(value):
    """Neutralise spreadsheet formulas in exported cells."""
    if isinstance(value, str) and value[:1] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + value
    return value


def to_csv(records, columns):
    out = io.StringIO(); w = csv.writer(out); w.writerow(columns)
    for r in records: w.writerow([csv_safe(r[c]) if r[c] is not None else '' for c in columns])
    return out.getvalue()


def build_router(require_user, rows, ApiError, ingest, SensorReadingPayload):
    router = APIRouter(prefix='/api')
    q = lambda sql, p=None: rows(sql, p, connection_engine=original_engine)

    def audit(actor, action, batch_id=None, detail=None):
        with original_engine.begin() as conn:
            conn.execute(text('INSERT INTO audit_log(actor,action,batch_id,detail) VALUES (:a,:b,:c,:d)'), {'a': actor, 'b': action, 'c': batch_id, 'd': (detail or '')[:1000]})

    def need_role(session, *roles):
        if session['role'] not in roles: raise ApiError(403, 'Your role cannot perform this action')

    # ---------- escalation (G6) ----------
    def escalate():
        """Raise the escalation level of unacknowledged open incidents: level k+1 after (k+1) x ESCALATION_MINUTES minutes of real time."""
        with original_engine.begin() as conn:
            n = 0
            for level in range(MAX_ESCALATION):
                n += conn.execute(text("UPDATE Incident_Report SET escalation_level=:new, escalated_at=NOW() WHERE status='open' AND acknowledged_at IS NULL "
                                       "AND escalation_level=:old AND TIMESTAMPDIFF(MINUTE, created_at, NOW()) >= :m"), {'new': level + 1, 'old': level, 'm': (level + 1) * ESCALATION_MINUTES}).rowcount
        return n

    ALERT_SQL = ("SELECT i.incident_id,i.trip_id,i.batch_id,i.opened_at,i.status,i.acknowledged_by,i.acknowledged_at,i.escalation_level,i.created_at,"
                 "MAX(FIELD(e.severity,'low','medium','high','critical'))-1 AS sev_rank, COUNT(e.threat_event_id) AS events, "
                 "SUM(e.event_type='breach_forecast') AS forecasts, (h.product_id IS NOT NULL) AS high_value, p.name AS product_name "
                 "FROM Incident_Report i LEFT JOIN Threat_Event e ON e.incident_id=i.incident_id JOIN Batch b ON b.batch_id=i.batch_id "
                 "JOIN Product p ON p.product_id=b.product_id LEFT JOIN High_Value_Product h ON h.product_id=b.product_id ")
    RANK_NAME = {v: k for k, v in SEVERITY_RANK.items()}

    def shape(r):
        r['severity'] = RANK_NAME.get(int(r.pop('sev_rank')) if r.get('sev_rank') is not None else 0, 'low'); return r

    @router.get('/alerts', tags=['Alerts'], summary='In-app alert list (incidents) with acknowledgement and escalation state')
    def alerts(state: str = Query('unacknowledged', pattern='^(unacknowledged|acknowledged|all)$'), limit: int = Query(100, ge=1, le=500), session=Depends(require_user)):
        escalate()
        cond = {'unacknowledged': 'WHERE i.acknowledged_at IS NULL', 'acknowledged': 'WHERE i.acknowledged_at IS NOT NULL', 'all': ''}[state]
        items = [shape(r) for r in q(ALERT_SQL + cond + " GROUP BY i.incident_id ORDER BY high_value DESC, sev_rank DESC, i.escalation_level DESC, i.incident_id LIMIT :n", {'n': limit})]
        counts = q("SELECT COUNT(*) AS total, SUM(acknowledged_at IS NULL) AS unacknowledged, SUM(escalation_level>0 AND acknowledged_at IS NULL) AS escalated FROM Incident_Report")[0]
        return {'items': items, 'counts': {k: int(v or 0) for k, v in counts.items()}, 'escalation_minutes': ESCALATION_MINUTES}

    @router.get('/alerts/{incident_id}', tags=['Alerts'], summary='One incident with its timeline of threat events')
    def alert(incident_id: int, session=Depends(require_user)):
        head = q(ALERT_SQL + 'WHERE i.incident_id=:i GROUP BY i.incident_id', {'i': incident_id})
        if not head: raise ApiError(404, 'Incident not found')
        body = q('SELECT summary FROM Incident_Report WHERE incident_id=:i', {'i': incident_id})[0]['summary']
        events = q('SELECT event_type,severity,detected_at,score,reason,detector FROM Threat_Event WHERE incident_id=:i ORDER BY detected_step', {'i': incident_id})
        return {'incident': shape(head[0]), 'summary': body, 'events': events}

    @router.post('/alerts/{incident_id}/acknowledge', tags=['Alerts'], summary='Acknowledge an incident')
    def acknowledge(incident_id: int, session=Depends(require_user)):
        need_role(session, *ACK_ROLES)
        with original_engine.begin() as conn:
            exists = conn.execute(text('SELECT acknowledged_at FROM Incident_Report WHERE incident_id=:i FOR UPDATE'), {'i': incident_id}).first()
            if not exists: raise ApiError(404, 'Incident not found')
            if exists[0] is not None: raise ApiError(409, 'Incident was already acknowledged')
            conn.execute(text("UPDATE Incident_Report SET acknowledged_by=:u, acknowledged_at=NOW(), status='acknowledged' WHERE incident_id=:i"), {'u': session['username'], 'i': incident_id})
        audit(session['username'], 'incident_acknowledged', detail=f'incident {incident_id}')
        return {'incident_id': incident_id, 'status': 'acknowledged'}

    # ---------- email queue (C19) ----------
    def send_email(to, subject, body):
        host = os.environ.get('SMTP_HOST')
        if not host: return 'skipped', 'SMTP_HOST is not set, message left in the outbox'
        try:
            msg = EmailMessage(); msg['From'] = os.environ.get('SMTP_FROM', 'frostguard@localhost'); msg['To'] = to; msg['Subject'] = subject; msg.set_content(body)
            with smtplib.SMTP(host, int(os.environ.get('SMTP_PORT', '587')), timeout=10) as s:
                s.starttls()
                if os.environ.get('SMTP_USER'): s.login(os.environ['SMTP_USER'], os.environ.get('SMTP_PASSWORD', ''))
                s.send_message(msg)
            return 'sent', None
        except Exception as exc:  # delivery problems must never break the API
            return 'failed', type(exc).__name__

    @router.post('/alerts/notify', tags=['Alerts'], summary='Queue and send email for unacknowledged critical incidents')
    def notify(session=Depends(require_user)):
        need_role(session, 'admin', 'quality_manager')
        try:
            recipients = [u['email'] for u in dataset_mongo('original').app_users.find({'role': {'$in': ['admin', 'quality_manager']}, 'email': {'$exists': True}}, {'_id': 0, 'email': 1})]
        except PyMongoError:
            recipients = []
        if not recipients: return {'queued': 0, 'note': 'No quality manager or admin account has an email address.'}
        todo = [shape(r) for r in q(ALERT_SQL + "WHERE i.acknowledged_at IS NULL GROUP BY i.incident_id HAVING sev_rank=3 ORDER BY i.incident_id LIMIT 50")]
        made = 0
        for inc in todo:
            body = q('SELECT summary FROM Incident_Report WHERE incident_id=:i', {'i': inc['incident_id']})[0]['summary']
            for to in recipients:
                with original_engine.begin() as conn:
                    if conn.execute(text("INSERT IGNORE INTO Alert_Notification(incident_id,channel,recipient,status) VALUES (:i,'email',:r,'queued')"), {'i': inc['incident_id'], 'r': to}).rowcount == 0: continue
                    status, detail = send_email(to, f"FrostGuard critical incident {inc['incident_id']} ({inc['batch_id']})", body)
                    conn.execute(text("UPDATE Alert_Notification SET status=:s, detail=:d WHERE incident_id=:i AND channel='email' AND recipient=:r"), {'s': status, 'd': detail, 'i': inc['incident_id'], 'r': to}); made += 1
        audit(session['username'], 'alert_email_queued', detail=f'{made} messages')
        return {'queued': made, 'smtp_configured': bool(os.environ.get('SMTP_HOST'))}

    @router.get('/alerts-notifications', tags=['Alerts'], summary='Email outbox status')
    def outbox(session=Depends(require_user)):
        return {'items': q('SELECT notification_id,incident_id,recipient,status,detail,created_at FROM Alert_Notification ORDER BY notification_id DESC LIMIT 100')}

    # ---------- live scores (C18) ----------
    @router.get('/live-scores', tags=['Dashboard'], summary='Threat and alert summary for the overview')
    def live_scores(session=Depends(require_user)):
        sev = q("SELECT severity,COUNT(*) AS count FROM Threat_Event WHERE status='open' GROUP BY severity")
        c = q("SELECT COUNT(*) AS incidents, SUM(acknowledged_at IS NULL) AS unacknowledged, SUM(escalation_level>0 AND acknowledged_at IS NULL) AS escalated FROM Incident_Report")[0]
        hv = q("SELECT COUNT(DISTINCT i.batch_id) AS n FROM Incident_Report i JOIN Batch b ON b.batch_id=i.batch_id JOIN High_Value_Product h ON h.product_id=b.product_id WHERE i.acknowledged_at IS NULL")[0]['n']
        fc = q("SELECT COUNT(*) AS n FROM Threat_Event WHERE event_type='breach_forecast'")[0]['n']
        types = q("SELECT event_type,COUNT(*) AS count FROM Threat_Event GROUP BY event_type ORDER BY count DESC")
        return {'open_events_by_severity': sev, 'incidents': {k: int(v or 0) for k, v in c.items()}, 'high_value_batches_unacknowledged': int(hv or 0), 'forecast_alerts': int(fc), 'events_by_type': types,
                'note': 'Simulated trips: scores describe the demonstration data.'}

    @router.get('/batches/{batch_id}/threats', tags=['Dashboard'], summary='Threat events, incidents and live assessments of one batch')
    def batch_threats(batch_id: str, session=Depends(require_user)):
        ev = q('SELECT threat_event_id,event_type,severity,detected_at,score,reason,detector,incident_id FROM Threat_Event WHERE batch_id=:b ORDER BY detected_step', {'b': batch_id})
        inc = q('SELECT incident_id,trip_id,opened_at,status,acknowledged_by,escalation_level FROM Incident_Report WHERE batch_id=:b', {'b': batch_id})
        live = rows('SELECT reading_id,recorded_at,cpis_value,risk_tier,ersl_days,mkt_celsius FROM live_assessments WHERE batch_id=:b ORDER BY recorded_at DESC LIMIT 5', {'b': batch_id})
        hv = q('SELECT h.reason FROM High_Value_Product h JOIN Batch b ON b.product_id=h.product_id WHERE b.batch_id=:b', {'b': batch_id})
        return {'events': ev, 'incidents': inc, 'live_assessments': live, 'high_value': bool(hv), 'high_value_reason': hv[0]['reason'] if hv else None}

    # ---------- users (C20) ----------
    @router.get('/users', tags=['Users'], summary='List operator accounts (admin only)')
    def users(session=Depends(require_user)):
        need_role(session, 'admin')
        docs = {d['username']: d for d in dataset_mongo('original').app_users.find({}, {'_id': 0, 'username': 1, 'email': 1, 'role': 1, 'last_login_at': 1, 'created_at': 1})}
        for r in q('SELECT username,role FROM app_users'): docs.setdefault(r['username'], {'username': r['username'], 'role': r['role']})
        return {'items': sorted(docs.values(), key=lambda d: d['username']), 'roles': list(ROLES)}

    def set_mongo_and_sql(username, **fields):
        dataset_mongo('original').app_users.update_one({'username': username}, {'$set': fields})
        with original_engine.begin() as conn:
            if 'role' in fields: conn.execute(text('UPDATE app_users SET role=:r WHERE username=:u'), {'r': fields['role'], 'u': username})
            if 'password_hash' in fields: conn.execute(text('UPDATE app_users SET password_hash=:h WHERE username=:u'), {'h': fields['password_hash'], 'u': username})

    def known(username):
        return bool(q('SELECT 1 FROM app_users WHERE username=:u', {'u': username}))

    @router.post('/users/{username}/role', tags=['Users'], summary='Change an account role (admin only)')
    def set_role(username: str, payload: RolePayload, session=Depends(require_user)):
        need_role(session, 'admin')
        if payload.role not in ROLES: raise ApiError(400, 'Unknown role')
        if not known(username): raise ApiError(404, 'User not found')
        if username == session['username'] and payload.role != 'admin': raise ApiError(409, 'You cannot remove your own admin role')
        set_mongo_and_sql(username, role=payload.role); audit(session['username'], 'user_role_changed', detail=f'{username} -> {payload.role}')
        return {'username': username, 'role': payload.role}

    @router.post('/users/{username}/reset-password', tags=['Users'], summary='Set a temporary password (admin only, shown once)')
    def reset_password(username: str, session=Depends(require_user)):
        need_role(session, 'admin')
        if not known(username): raise ApiError(404, 'User not found')
        temp = secrets.token_urlsafe(9)
        set_mongo_and_sql(username, password_hash=generate_password_hash(temp)); audit(session['username'], 'user_password_reset', detail=username)
        return {'username': username, 'temporary_password': temp, 'note': 'Shown once. Ask the user to change it after signing in.'}

    @router.post('/password', tags=['Users'], summary='Change your own password')
    def change_password(payload: PasswordPayload, session=Depends(require_user)):
        user = dataset_mongo('original').app_users.find_one({'username': session['username']}, {'_id': 0, 'password_hash': 1})
        stored = (user or {}).get('password_hash') or (q('SELECT password_hash FROM app_users WHERE username=:u', {'u': session['username']}) or [{}])[0].get('password_hash')
        if not stored or not check_password_hash(stored, payload.current_password): raise ApiError(403, 'Current password is incorrect')
        if len(payload.new_password) < 5: raise ApiError(400, 'Password must be at least 5 characters')
        set_mongo_and_sql(session['username'], password_hash=generate_password_hash(payload.new_password)); audit(session['username'], 'password_changed')
        return {'changed': True}

    # ---------- expiring, export, upload (C23) ----------
    def reference_date(as_of):
        if as_of: return as_of
        return SNAPSHOT_DATE

    @router.get('/expiring', tags=['Dashboard'], summary='Batches expiring within N days of a reference date')
    def expiring(days: int = Query(30, ge=1, le=365), as_of: Optional[str] = Query(None, pattern=r'^\d{4}-\d{2}-\d{2}$'), session=Depends(require_user)):
        ref = reference_date(as_of)
        items = rows('SELECT batch_id,product_name,facility_name,expiry_date,DATEDIFF(expiry_date,:d) AS days_left,cpis_value,risk_tier FROM vw_batch_dashboard '
                     'WHERE expiry_date>=:d AND expiry_date<=DATE_ADD(:d, INTERVAL :n DAY) ORDER BY expiry_date,batch_id LIMIT 500', {'d': ref, 'n': days})
        return {'reference_date': ref, 'days': days, 'items': items, 'note': 'The data is historical, so the reference date defaults to the dataset snapshot date, 2024-06-30.'}

    @router.get('/export/{kind}.csv', tags=['Export'], summary='Download batches, alerts, audit or expiring batches as CSV')
    def export(kind: str, days: int = Query(30, ge=1, le=365), session=Depends(require_user)):
        if kind == 'expiring':
            data = expiring(days=days, as_of=None, session=session)['items']
        elif kind in EXPORTS:
            data = rows(EXPORTS[kind], None, connection_engine=original_engine) if kind != 'batches' else rows(EXPORTS[kind])
        else:
            raise ApiError(404, 'Unknown export')
        cols = list(data[0].keys()) if data else ['empty']
        audit(session['username'], 'export_csv', detail=f'{kind}: {len(data)} rows')
        return Response(to_csv(data, cols), media_type='text/csv', headers={'Content-Disposition': f'attachment; filename="frostguard_{kind}.csv"'})

    @router.post('/upload/readings', tags=['Export'], summary='Validate or import sensor readings from CSV text')
    def upload_readings(payload: UploadPayload, session=Depends(require_user)):
        need_role(session, 'admin', 'warehouse_officer')
        reader = csv.DictReader(io.StringIO(payload.csv)); need = {'batch_id', 'device_id', 'recorded_at', 'temperature_c', 'humidity_pct', 'light_lux', 'shock_g'}
        if not reader.fieldnames or not need <= set(reader.fieldnames): raise ApiError(400, 'CSV needs the columns: ' + ', '.join(sorted(need)))
        data = list(reader)
        if not data: raise ApiError(400, 'The CSV has no rows')
        if len(data) > UPLOAD_MAX_ROWS: raise ApiError(400, f'At most {UPLOAD_MAX_ROWS} rows per upload')
        digest = hashlib.sha256(payload.csv.encode()).hexdigest()[:16]; accepted, errors = 0, []
        for n, r in enumerate(data, 2):
            try:
                p = SensorReadingPayload(batch_id=r['batch_id'].strip(), device_id=r['device_id'].strip(), recorded_at=r['recorded_at'].strip(), duration_minutes=float(r.get('duration_minutes') or 10),
                                         temperature_c=float(r['temperature_c']), humidity_pct=float(r['humidity_pct']), light_lux=float(r['light_lux']), shock_g=float(r['shock_g']))
                if payload.dry_run:
                    found = rows('SELECT current_location FROM Batch WHERE batch_id=:b', {'b': p.batch_id})
                    if not found: raise ValueError('Batch not found')
                    bad = check_reading(p.device_id, p.batch_id, found[0]['current_location'])     # B13b: same device check as the import
                    if bad: raise ValueError(bad[1])
                    datetime.fromisoformat(p.recorded_at.replace('Z', '+00:00'))
                    if not (0 <= p.humidity_pct <= 100) or p.temperature_c <= -273.15 or min(p.light_lux, p.shock_g) < 0: raise ValueError('Value outside supported range')
                else:
                    ingest(p, f'csv-{digest}-{n}', session)
                accepted += 1
            except Exception as exc:
                errors.append({'line': n, 'error': getattr(exc, 'error', None) or str(exc)[:160]})
        if not payload.dry_run: audit(session['username'], 'csv_readings_uploaded', detail=f'{accepted} of {len(data)} rows, file {digest}')
        return {'dry_run': payload.dry_run, 'rows': len(data), 'accepted': accepted, 'rejected': len(errors), 'errors': errors[:50], 'file_id': digest}

    # ---------- stored procedures (D26) ----------
    def call(sql, params):
        with original_engine.connect() as conn:
            result = conn.execute(text(sql), params); data = [dict(r) for r in result.mappings()]
            return data

    @router.get('/batches/{batch_id}/lineage', tags=['Analytics & Lineage'], summary='Descendant batches through the sp_lineage stored procedure')
    def lineage(batch_id: str, session=Depends(require_user)):
        if not q('SELECT 1 FROM Batch WHERE batch_id=:b', {'b': batch_id}): raise ApiError(404, 'Batch not found')
        return {'procedure': 'sp_lineage', 'items': call('CALL sp_lineage(:b)', {'b': batch_id})}

    @router.get('/batches/{batch_id}/ersl', tags=['Analytics & Lineage'], summary='Shelf life through the sp_evaluate_ersl stored procedure')
    def ersl_db(batch_id: str, penalty_per_unit: float = Query(3.0, ge=0, le=100), as_of: Optional[str] = Query(None, pattern=r'^\d{4}-\d{2}-\d{2}$'), session=Depends(require_user)):
        if not q('SELECT 1 FROM Batch WHERE batch_id=:b', {'b': batch_id}): raise ApiError(404, 'Batch not found')
        ref = reference_date(as_of)
        res = call('CALL sp_evaluate_ersl(:b,:d,:p)', {'b': batch_id, 'd': ref, 'p': penalty_per_unit})
        return {'procedure': 'sp_evaluate_ersl', 'reference_date': ref, 'penalty_per_unit': penalty_per_unit, 'result': res[0] if res else None,
                'note': 'The default penalty of 3 days per severity unit is the original project value; experiment E8 found it much larger than a temperature-based estimate (open decision).'}

    # ---------- risk-spread graph (C22) ----------
    @router.get('/batches/{batch_id}/graph', tags=['Analytics & Lineage'], summary='Nodes and edges for the risk-spread graph of a batch')
    def graph(batch_id: str, session=Depends(require_user)):
        if not q('SELECT 1 FROM Batch WHERE batch_id=:b', {'b': batch_id}): raise ApiError(404, 'Batch not found')
        edges, ids = [], {batch_id}
        for r in call('CALL sp_lineage(:b)', {'b': batch_id}):
            ids.add(r['batch_id'])
        parent = q('SELECT parent_batch_id FROM Batch WHERE batch_id=:b', {'b': batch_id})[0]['parent_batch_id']
        if parent: ids.add(parent)
        for r in q('SELECT batch_id,parent_batch_id FROM Batch WHERE parent_batch_id IS NOT NULL AND (batch_id IN :ids OR parent_batch_id IN :ids)'.replace('IN :ids', 'IN (' + ','.join(f"'{i}'" for i in ids) + ')')):
            edges.append({'source': r['parent_batch_id'], 'target': r['batch_id'], 'type': 'split'}); ids.add(r['batch_id']); ids.add(r['parent_batch_id'])
        shared = q('SELECT DISTINCT s2.batch_id FROM Shipment s1 JOIN Shipment s2 ON s2.vehicle_id=s1.vehicle_id AND s2.batch_id<>s1.batch_id AND s2.departed_at<=s1.arrived_at AND s2.arrived_at>=s1.departed_at '
                   'WHERE s1.batch_id=:b ORDER BY s2.batch_id LIMIT 12', {'b': batch_id})
        for r in shared:
            edges.append({'source': batch_id, 'target': r['batch_id'], 'type': 'shared_vehicle'}); ids.add(r['batch_id'])
        lst = ','.join(f"'{i}'" for i in ids)
        nodes = q(f"SELECT b.batch_id, p.name AS product_name, b.parent_batch_id FROM Batch b JOIN Product p ON p.product_id=b.product_id WHERE b.batch_id IN ({lst})")
        tiers = {r['batch_id']: r for r in rows(f"SELECT batch_id,risk_tier,cpis_value FROM vw_batch_dashboard WHERE batch_id IN ({lst})")}
        opened = {r['batch_id']: r['n'] for r in q(f"SELECT batch_id,COUNT(*) AS n FROM Incident_Report WHERE batch_id IN ({lst}) GROUP BY batch_id")}
        for n in nodes:
            t = tiers.get(n['batch_id'], {}); n.update(risk_tier=t.get('risk_tier'), cpis_value=t.get('cpis_value'), incidents=int(opened.get(n['batch_id'], 0)), root=n['batch_id'] == batch_id)
        return {'nodes': nodes, 'edges': edges, 'note': 'Split edges come from recorded lineage. Shared-vehicle edges are batches carried by the same vehicle in overlapping intervals; they show possible exposure, not proven spread.'}

    # ---------- MongoDB queries (D27) ----------
    @router.get('/batches/{batch_id}/sensor-summary', tags=['Telemetry & Events'], summary='Aggregated sensor summary of one batch from MongoDB')
    def sensor_summary(batch_id: str, session=Depends(require_user)):
        pipe = [{'$match': {'batch_id': batch_id}}, {'$group': {'_id': '$batch_id', 'n': {'$sum': 1}, 'first': {'$min': '$recorded_at'}, 'last': {'$max': '$recorded_at'},
                'temp_min': {'$min': '$temperature_c'}, 'temp_avg': {'$avg': '$temperature_c'}, 'temp_max': {'$max': '$temperature_c'}, 'hum_avg': {'$avg': '$humidity_pct'},
                'light_max': {'$max': '$light_lux'}, 'shock_max': {'$max': '$shock_g'}, 'excursions': {'$sum': {'$cond': [{'$eq': ['$in_excursion', True]}, 1, 0]}}}}]
        res = list(mongo.sensor_readings.aggregate(pipe))
        if not res: raise ApiError(404, 'No readings for this batch')
        r = res[0]; r.pop('_id'); r['first'], r['last'] = str(r['first']), str(r['last'])
        return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}

    @router.get('/geo/trips-near', tags=['Telemetry & Events'], summary='Trips whose observed route passed near a point (MongoDB 2dsphere index)')
    def trips_near(lat: float = Query(..., ge=-90, le=90), lng: float = Query(..., ge=-180, le=180), km: float = Query(25, gt=0, le=500), session=Depends(require_user)):
        col = dataset_mongo('original').trip_route_points
        pipe = [{'$geoNear': {'near': {'type': 'Point', 'coordinates': [lng, lat]}, 'distanceField': 'm', 'maxDistance': km * 1000, 'spherical': True, 'key': 'loc'}},
                {'$group': {'_id': '$trip_id', 'batch_id': {'$first': '$batch_id'}, 'closest_m': {'$min': '$m'}, 'points': {'$sum': 1}}}, {'$sort': {'closest_m': 1}}, {'$limit': 50}]
        try: res = list(col.aggregate(pipe))
        except PyMongoError as exc: raise ApiError(503, 'Location index not ready. Run scripts/load_trip_points_mongo.py') from exc
        return {'items': [{'trip_id': r['_id'], 'batch_id': r['batch_id'], 'closest_km': round(r['closest_m'] / 1000, 2), 'points': r['points']} for r in res], 'center': [lat, lng], 'radius_km': km}

    return router
