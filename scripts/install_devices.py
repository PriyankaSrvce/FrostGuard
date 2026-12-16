"""Device registry (plan item B13b): create Device_Registry, Untrusted_Reading and v_device_registry, register the source data's devices and
one logger per vehicle, and add device_id to the stored trip points (same rule as generator 1.2.0). Idempotent. Needs MYSQL_ROOT_PASSWORD."""
import os, sys
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT, engine as app_engine, dataset_mongo

root = create_engine(app_engine.url.set(username='root', password=os.environ['MYSQL_ROOT_PASSWORD']))
with root.begin() as conn:
    sql = '\n'.join(l for l in (ROOT / 'database/mysql/008_devices.sql').read_text().splitlines() if not l.lstrip().startswith('--'))
    for stmt in sql.split(';'):
        if stmt.strip():
            conn.execute(text(stmt))
    for t, rights in (('Device_Registry', 'SELECT, INSERT, UPDATE'), ('Untrusted_Reading', 'SELECT, INSERT'), ('Equipment', 'SELECT, INSERT'), ('v_device_registry', 'SELECT')):
        conn.execute(text(f"GRANT {rights} ON frostguard.{t} TO 'frostguard'@'%'"))
    reg = dict(conn.execute(text('SELECT owner_kind, COUNT(*) FROM Device_Registry GROUP BY owner_kind')).fetchall())
    missing = conn.execute(text('SELECT COUNT(*) FROM Equipment e LEFT JOIN Device_Registry d ON d.device_id=e.device_id WHERE d.device_id IS NULL')).scalar()
    # stored trips: one registered logger per vehicle, as generator 1.2.0 writes it
    has = conn.execute(text("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='Trip_Route_Point' AND column_name='device_id'")).scalar()
    if not has:
        conn.execute(text('ALTER TABLE Trip_Route_Point ADD COLUMN device_id VARCHAR(100) NULL COMMENT "device that sent the reading (B13b); no foreign key, so readings from unknown devices can be kept", ADD KEY ix_point_device (device_id)'))
    filled = conn.execute(text("""UPDATE Trip_Route_Point r JOIN Trip t ON t.trip_id=r.trip_id JOIN Shipment s ON s.shipment_id=t.shipment_id
                                   SET r.device_id=CONCAT('DEV-VLOG-', LPAD(s.vehicle_id, 3, '0')) WHERE r.device_id IS NULL""")).rowcount
    per_trip = conn.execute(text('SELECT trip_id, MIN(device_id) d, COUNT(DISTINCT device_id) n FROM Trip_Route_Point GROUP BY trip_id')).fetchall()
print('Registry:', reg, '| equipment without an owner:', missing, '| trip points filled now:', filled)
# check against the generated files (generator 1.2.0 writes device_id itself)
csv = ROOT / 'data/generated/synthetic_trips_v1/readings.csv'
if csv.exists():
    head = pd.read_csv(csv, nrows=1)
    if 'device_id' in head.columns:
        gen = pd.read_csv(csv, usecols=['trip_id', 'device_id']).drop_duplicates()
        db = {t: d for t, d, n in per_trip}
        bad = sum(1 for t, d in gen.itertuples(index=False) if db.get(t) != d) + sum(1 for _, _, n in per_trip if n != 1)
        print(f'Trip device ids match the generated files: {bad == 0} ({len(gen)} trips, {bad} mismatches)')
    else:
        print('Generated files predate generator 1.2.0 (no device_id); regenerate with: python -m synthetic.generator --seed 20261215')
col = dataset_mongo('original').trip_route_points
done = 0
for t, d, n in per_trip:
    done += col.update_many({'trip_id': t, 'device_id': {'$ne': d}}, {'$set': {'device_id': d}}).modified_count
print('MongoDB trip points updated:', done)
