"""E9 - index comparison with EXPLAIN. Pre-registered in the experiment log. Needs MYSQL_ROOT_PASSWORD. Writes results/E9_indexes.json."""
import json, os, statistics, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import create_engine, text
from backend.config import engine as app_engine, dataset_mongo
from experiments.common import RESULTS

root = create_engine(app_engine.url.set(username='root', password=os.environ['MYSQL_ROOT_PASSWORD']))
CASES = {
 'Q1_route_points_by_day': ("SELECT trip_id,step,temp_obs_c FROM Trip_Route_Point WHERE recorded_at >= '2024-04-10' AND recorded_at < '2024-04-11'", 'Trip_Route_Point', 'ix_trp_time', 'recorded_at'),
 'Q2_threats_by_severity_and_time': ("SELECT threat_event_id,batch_id FROM Threat_Event WHERE severity='critical' AND detected_at >= '2024-04-01' AND detected_at < '2024-04-20'", 'Threat_Event', 'ix_threat_sev_time', 'severity, detected_at'),
 'Q3_unacknowledged_incidents': ("SELECT incident_id FROM Incident_Report WHERE acknowledged_at IS NULL ORDER BY escalation_level DESC, incident_id LIMIT 100", 'Incident_Report', 'ix_incident_ack', 'acknowledged_at, escalation_level'),
 'Q4_shipments_same_vehicle_overlap': ("SELECT DISTINCT s2.batch_id FROM Shipment s1 JOIN Shipment s2 ON s2.vehicle_id=s1.vehicle_id AND s2.batch_id<>s1.batch_id AND s2.departed_at<=s1.arrived_at AND s2.arrived_at>=s1.departed_at WHERE s1.batch_id=(SELECT batch_id FROM Shipment LIMIT 1)", 'Shipment', 'ix_ship_vehicle_time', 'vehicle_id, departed_at, arrived_at'),
}
def drop_index(conn, table, idx):
    if table == 'Shipment' and 'vehicle_id' not in {r[2] for r in conn.execute(text('SHOW INDEX FROM Shipment'))}:
        conn.execute(text('CREATE INDEX vehicle_id ON Shipment (vehicle_id)'))   # restore the index the foreign key needs before dropping ours
    conn.execute(text(f'DROP INDEX {idx} ON {table}'))
def timed(conn, sql, n=30):
    for _ in range(3): conn.execute(text(sql)).fetchall()
    ts = []
    for _ in range(n):
        t = time.perf_counter(); conn.execute(text(sql)).fetchall(); ts.append((time.perf_counter() - t) * 1000)
    q = statistics.quantiles(ts, n=4); return {'median_ms': statistics.median(ts), 'q1_ms': q[0], 'q3_ms': q[2]}
def plan(conn, sql):
    r = conn.execute(text('EXPLAIN ' + sql)).mappings().all(); return [{'table': x['table'], 'type': x['type'], 'key': x['key'], 'rows': x['rows']} for x in r]
out = {}
with root.connect() as c:
    c.execute(text('USE frostguard'))
    for name, (sql, table, idx, cols) in CASES.items():
        existing = {r[2] for r in c.execute(text(f'SHOW INDEX FROM {table}'))}
        if idx in existing: drop_index(c, table, idx)
        before = {'plan': plan(c, sql), **timed(c, sql)}
        c.execute(text(f'CREATE INDEX {idx} ON {table} ({cols})')); c.execute(text(f'ANALYZE TABLE {table}')).fetchall()
        after = {'plan': plan(c, sql), **timed(c, sql)}
        ratio = after['median_ms'] / before['median_ms']; scans_less = sum(p['rows'] or 0 for p in after['plan']) < 0.5 * sum(p['rows'] or 0 for p in before['plan'])
        rows_tbl = c.execute(text(f'SELECT COUNT(*) FROM {table}')).scalar(); adopt = ratio <= 0.5 and scans_less and rows_tbl >= 5000
        if not adopt: drop_index(c, table, idx)
        out[name] = {'table': table, 'table_rows': rows_tbl, 'index': f'{idx} ({cols})', 'before': before, 'after': after, 'time_ratio': ratio, 'rows_scanned_halved': scans_less, 'adopted': adopt}
        print(name, f"{before['median_ms']:.2f} -> {after['median_ms']:.2f} ms ratio {ratio:.2f} rows {sum(p['rows'] or 0 for p in before['plan'])}->{sum(p['rows'] or 0 for p in after['plan'])} adopted={adopt}", flush=True)
col = dataset_mongo('original').trip_route_points; lat, lng, km = 20.0, 78.0, 25
p = col.find_one({}, {'loc': 1, '_id': 0}); lng, lat = p['loc']['coordinates']
def mongo_time(fn, n=30):
    for _ in range(3): fn()
    ts = []
    for _ in range(n):
        t = time.perf_counter(); fn(); ts.append((time.perf_counter() - t) * 1000)
    return {'median_ms': statistics.median(ts), 'results': len(fn())}
idx = list(col.aggregate([{'$geoNear': {'near': {'type': 'Point', 'coordinates': [lng, lat]}, 'distanceField': 'm', 'maxDistance': km * 1000, 'spherical': True, 'key': 'loc'}}, {'$group': {'_id': '$trip_id'}}]))
indexed = mongo_time(lambda: list(col.aggregate([{'$geoNear': {'near': {'type': 'Point', 'coordinates': [lng, lat]}, 'distanceField': 'm', 'maxDistance': km * 1000, 'spherical': True, 'key': 'loc'}}, {'$group': {'_id': '$trip_id'}}])))
unindexed = mongo_time(lambda: list(col.aggregate([{'$match': {'$expr': {'$lte': [{'$let': {'vars': {'dx': {'$subtract': [{'$arrayElemAt': ['$loc.coordinates', 0]}, lng]}, 'dy': {'$subtract': [{'$arrayElemAt': ['$loc.coordinates', 1]}, lat]}}, 'in': {'$add': [{'$pow': [{'$multiply': ['$$dx', {'$cos': {'$degreesToRadians': lat}}]}, 2]}, {'$pow': ['$$dy', 2]}]}}}, (km / 111.2) ** 2]}}}, {'$group': {'_id': '$trip_id'}}])))
out['Q5_trips_near_point_mongo'] = {'documents': col.estimated_document_count(), 'indexed_2dsphere': indexed, 'unindexed_scan_planar_approximation': unindexed, 'time_ratio': indexed['median_ms'] / unindexed['median_ms'], 'adopted': indexed['median_ms'] <= 0.5 * unindexed['median_ms'], 'note': 'the unindexed form uses a flat-earth distance on every document, so result counts can differ slightly'}
print('Q5', out['Q5_trips_near_point_mongo'])
json.dump(out, open(RESULTS / 'E9_indexes.json', 'w'), indent=1, default=str)
