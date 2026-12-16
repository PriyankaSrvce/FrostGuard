"""Copy observed trip route points into MongoDB (collection trip_route_points) with a 2dsphere index so location queries work (plan item D27). Idempotent."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pymongo
from sqlalchemy import text
from backend.config import original_engine, dataset_mongo

col = dataset_mongo('original').trip_route_points; col.delete_many({}); batch = []; total = 0
with original_engine.connect() as conn:
    # device_id exists once scripts/install_devices.py has run (B13b)
    dev = 'p.device_id' if conn.execute(text("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='Trip_Route_Point' AND column_name='device_id'")).scalar() else 'NULL AS device_id'
    res = conn.execution_options(stream_results=True).execute(text(f"SELECT p.trip_id, s.batch_id, p.step, p.recorded_at, p.lat_obs, p.lng_obs, p.temp_obs_c, {dev} FROM Trip_Route_Point p JOIN Trip t ON t.trip_id=p.trip_id JOIN Shipment s ON s.shipment_id=t.shipment_id WHERE p.lat_obs IS NOT NULL AND p.lng_obs IS NOT NULL"))
    for r in res:
        batch.append({'trip_id': r.trip_id, 'batch_id': r.batch_id, 'step': r.step, 'recorded_at': r.recorded_at, 'loc': {'type': 'Point', 'coordinates': [r.lng_obs, r.lat_obs]}, 'temp_c': r.temp_obs_c, 'device_id': r.device_id, 'provenance': 'SYNTHETIC_TRIPS'})
        if len(batch) == 5000: col.insert_many(batch); total += len(batch); batch = []
if batch: col.insert_many(batch); total += len(batch)
col.create_index([('loc', pymongo.GEOSPHERE)]); col.create_index([('trip_id', 1), ('step', 1)])
print('trip_route_points loaded:', total)
