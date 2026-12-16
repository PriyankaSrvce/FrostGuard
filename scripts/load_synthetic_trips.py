"""Create the trip tables (database/mysql/004_trips.sql) and load a generated dataset into them. Idempotent: reloads replace the trip rows.
Run after scripts/load_database.py and scripts/install_operations.py, with the same environment variables.
    python scripts/load_synthetic_trips.py [data/generated/synthetic_trips_v1]"""
import json, os, sys
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT, engine as app_engine

src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'data/generated/synthetic_trips_v1'
manifest = json.loads((src / 'manifest.json').read_text())
trips = pd.read_csv(src / 'trips.csv', dtype={'shipment_id': str}); rd = pd.read_csv(src / 'readings.csv', parse_dates=['ts'])
engine = create_engine(app_engine.url.set(username='root', password=os.environ['MYSQL_ROOT_PASSWORD']))
with engine.begin() as conn:
    ddl = '\n'.join(l for l in (ROOT / 'database/mysql/004_trips.sql').read_text().splitlines() if not l.lstrip().startswith('--'))
    for stmt in ddl.split(';'):
        if stmt.strip():
            conn.execute(text(stmt))
    for t in ('Threat_Event', 'Incident_Report', 'Trip_Ground_Truth', 'Trip_Route_Point', 'Trip'):
        conn.execute(text(f'DELETE FROM {t}'))
    T = pd.DataFrame({'trip_id': trips.trip_id, 'shipment_id': trips.shipment_id, 'data_source': 'SYNTHETIC_V1', 'generator_version': manifest['generator_version'],
                      'seed': manifest['seed'], 'scenario': trips.scenario, 'departed_at': pd.to_datetime(trips.departed_at), 'sample_interval_min': 10,
                      'sample_count': trips.samples, 'road_km': trips.road_km, 'avg_speed_kmh': trips.avg_speed_kmh, 'onset_step': trips.onset_step,
                      'end_step': trips.end_step, 'first_true_breach_step': trips.first_true_breach_step}).astype(object).where(lambda d: d.notna(), None)
    T.to_sql('Trip', conn, if_exists='append', index=False, method='multi', chunksize=500)
    cols = ['trip_id', 'step', 'recorded_at', 'lat_obs', 'lng_obs', 'temp_obs_c', 'humidity_obs_pct', 'light_obs_lux', 'shock_obs_g', 'moving']
    # generator 1.2.0 adds device_id; the column exists once scripts/install_devices.py has run (B13b)
    if 'device_id' in rd.columns and conn.execute(text("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='Trip_Route_Point' AND column_name='device_id'")).scalar():
        cols.append('device_id')
    obs = rd.rename(columns={'ts': 'recorded_at'})[cols].copy()
    obs['moving'] = obs.moving.astype(int); obs = obs.astype(object).where(obs.notna(), None)
    obs.to_sql('Trip_Route_Point', conn, if_exists='append', index=False, method='multi', chunksize=2000)
    gt = rd[['trip_id', 'step', 'lat_true', 'lng_true', 'temp_true_c', 'door_open_true', 'cooling_on_true', 'label', 'attack_active', 'true_breach']].copy()
    for c in ('door_open_true', 'cooling_on_true', 'attack_active', 'true_breach'): gt[c] = gt[c].astype(int)
    gt.to_sql('Trip_Ground_Truth', conn, if_exists='append', index=False, method='multi', chunksize=2000)
    counts = {t: conn.execute(text(f'SELECT COUNT(*) FROM {t}')).scalar() for t in ('Trip', 'Trip_Route_Point', 'Trip_Ground_Truth')}
print('Loaded', counts, 'seed', manifest['seed'], 'generator', manifest['generator_version'])
