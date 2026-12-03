"""Load a fresh database transactionally; reruns verify the existing import."""
import json
import sys
from pathlib import Path
from datetime import datetime
from sqlalchemy import MetaData, text, select, func
from pymongo import UpdateOne
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT, engine, mongo
import os
from sqlalchemy import create_engine
engine = create_engine(engine.url.set(username="root", password=os.environ["MYSQL_ROOT_PASSWORD"]))

folder = ROOT/'data/normalized/exports'
manifest = json.loads((folder/'manifest.json').read_text())
with engine.connect() as conn:
    conn.execute(text('SELECT GET_LOCK("frostguard_migration", 30)'))
    try:
        conn.execute(text('CREATE TABLE IF NOT EXISTS migration_runs (source_sha256 VARCHAR(64) PRIMARY KEY, completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)'))
        conn.commit()
        imported = conn.execute(text('SELECT COUNT(*) FROM migration_runs')).scalar()
        conn.commit()
        if not imported:
            for statement in (ROOT/'database/mysql/001_schema.sql').read_text().split(';'):
                if statement.strip():
                    conn.execute(text(statement.replace('CREATE TABLE ', 'CREATE TABLE IF NOT EXISTS ')))
            conn.commit()
            metadata = MetaData()
            metadata.reflect(bind=conn)
            conn.commit()
            with conn.begin():
                for name in manifest['load_order']:
                    table = metadata.tables[name]
                    rows = json.loads((folder/f'{name}.json').read_text())
                    for row in rows:
                        for col in table.columns:
                            if col.type.__class__.__name__ in ('DATETIME','TIMESTAMP') and row[col.name] is not None:
                                row[col.name] = datetime.fromisoformat(row[col.name])
                    if name == 'Batch':
                        rows.sort(key=lambda row: row['parent_batch_id'] is not None)
                    for start in range(0,len(rows),200):
                        conn.execute(table.insert(),rows[start:start+200])
                    assert conn.execute(select(func.count()).select_from(table)).scalar() == manifest['counts'][name]
                conn.execute(text('INSERT INTO migration_runs(source_sha256) VALUES (:sha)'),{'sha':manifest['source_sha256']})
        counts = {name:conn.execute(text(f'SELECT COUNT(*) FROM `{name}`')).scalar() for name in manifest['load_order']}
        assert counts == manifest['counts'], (counts,manifest['counts'])
        print('SQL row counts verified',counts)
    finally:
        conn.execute(text('SELECT RELEASE_LOCK("frostguard_migration")'))
# Mongo receives actual observations, with source provenance and idempotent IDs.
for name in ('sensor_readings','advisories'):
    if name not in mongo.list_collection_names():
        mongo.create_collection(name,validator={'$jsonSchema':{'bsonType':'object','required':['source','recorded_at'],'properties':{'source':{'bsonType':'string'},'recorded_at':{'bsonType':'date'}}}})
mongo.sensor_readings.create_index([('batch_id',1),('recorded_at',1)])
mongo.sensor_readings.create_index([('device_id',1),('recorded_at',-1)])
rows = json.loads((folder/'Master_Telemetry_Observation.json').read_text())
operations = []
for row in rows:
    row['_id'] = 'v3-'+str(row['observation_id'])
    row['source'] = 'V3_SYNTHETIC'
    row['recorded_at'] = datetime.fromisoformat(row['timestamp'])
    operations.append(UpdateOne({'_id':row['_id']},{'$setOnInsert':row},upsert=True))
mongo.sensor_readings.bulk_write(operations)
assert mongo.sensor_readings.count_documents({'source':'V3_SYNTHETIC'}) == len(rows)
print('MongoDB verified',len(rows),'observations')
