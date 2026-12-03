"""Load only the isolated 10x databases, preserving all original records."""
import hashlib
import json
import os
import sys
from pathlib import Path
from datetime import datetime
from sqlalchemy import create_engine, MetaData, text
from pymongo import UpdateOne
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT, original_engine, mongo_client
from scripts.expand_dataset import OUTPUT, SOURCE, EXPECTED_HASH, digest, encode
DATABASE = 'frostguard_expanded_10x'
DATASET = 'expanded_10x'


def original_snapshot():
    result = {}
    with original_engine.connect() as conn:
        for name,_ in conn.execute(text('SHOW FULL TABLES WHERE Table_type="BASE TABLE"')).all():
            encoded = sorted(json.dumps(dict(row),sort_keys=True,default=str,separators=(',',':')) for row in conn.execute(text(f'SELECT * FROM `{name}`')).mappings())
            result[name] = {'count':len(encoded),'sha256':hashlib.sha256('\n'.join(encoded).encode()).hexdigest()}
    hasher,count = hashlib.sha256(),0
    for row in mongo_client.frostguard.sensor_readings.find({}).sort('_id',1):
        hasher.update(json.dumps(row,sort_keys=True,default=str,separators=(',',':')).encode()+b'\n')
        count += 1
    result['Mongo_sensor_readings'] = {'count':count,'sha256':hasher.hexdigest()}
    result['raw_workbook_sha256'] = digest(SOURCE)
    return result


def records(name):
    return json.loads((OUTPUT/f'{name}.json').read_text())


def topological_batches(items):
    remaining = {row['batch_id']:row for row in items}
    completed,result = set(),[]
    while remaining:
        ready = [key for key,row in remaining.items() if row['parent_batch_id'] is None or row['parent_batch_id'] in completed]
        if not ready:
            raise ValueError('Batch lineage has a missing parent or cycle')
        for key in ready:
            result.append(remaining.pop(key))
            completed.add(key)
    return result


def verify_sql(conn,manifest):
    counts,checked = {},0
    for name in manifest['load_order']:
        key = manifest['primary_keys'][name]
        expected = {row[key]:row for row in records(name)}
        counts[name] = conn.execute(text(f'SELECT COUNT(*) FROM `{name}`')).scalar_one()
        assert counts[name] == len(expected),(name,'count')
        for actual in conn.execute(text(f'SELECT * FROM `{name}`')).mappings():
            source = expected.pop(actual[key])
            for column,value in actual.items():
                wanted = datetime.fromisoformat(source[column]) if isinstance(value,datetime) else source[column]
                assert value == wanted,(name,actual[key],column,'saved value differs')
                checked += 1
        assert not expected
    return {'counts':counts,'checked_sql_values':checked,'all_saved_values_match_exports':True}


def load():
    manifest = json.loads((OUTPUT/'manifest.json').read_text())
    assert manifest['dataset_id'] == DATASET and manifest['factor'] == 10
    assert digest(SOURCE) == manifest['source_sha256'] == EXPECTED_HASH
    assert digest(OUTPUT/manifest['source_workbook_copy']) == EXPECTED_HASH
    for name,expected in manifest['file_sha256'].items():
        assert digest(OUTPUT/name) == expected,name
    manifest_hash = digest(OUTPUT/'manifest.json')
    baseline = original_snapshot()
    print('Original database fingerprints captured',flush=True)
    admin_url = original_engine.url.set(username='root',password=os.environ['MYSQL_ROOT_PASSWORD'],database=None)
    with create_engine(admin_url).begin() as conn:
        conn.execute(text('CREATE DATABASE IF NOT EXISTS frostguard_expanded_10x'))
    target = create_engine(admin_url.set(database=DATABASE))
    assert target.url.database == DATABASE != original_engine.url.database
    mongo = mongo_client[DATABASE]
    with target.connect() as conn:
        assert conn.execute(text("SELECT GET_LOCK('frostguard_expanded_10x_load',30)")).scalar_one() == 1
        conn.commit()
        try:
            existing = {row[0] for row in conn.execute(text('SHOW TABLES'))}
            if existing and 'expansion_build' not in existing:
                raise ValueError('Unrecognized target tables; refusing to alter')
            conn.execute(text('CREATE TABLE IF NOT EXISTS expansion_build(dataset_id VARCHAR(100) PRIMARY KEY, manifest_sha256 VARCHAR(64) NOT NULL)'))
            conn.execute(text('CREATE TABLE IF NOT EXISTS expansion_runs(dataset_id VARCHAR(100) PRIMARY KEY, manifest_sha256 VARCHAR(64) NOT NULL, completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)'))
            previous = conn.execute(text('SELECT manifest_sha256 FROM expansion_build WHERE dataset_id=:id'),{'id':DATASET}).scalar()
            if previous and previous != manifest_hash:
                raise ValueError('Expansion manifest differs; refusing to overwrite')
            if not previous:
                conn.execute(text('INSERT INTO expansion_build VALUES (:id,:sha)'),{'id':DATASET,'sha':manifest_hash})
            conn.commit()
            for statement in (OUTPUT/'schema.sql').read_text().split(';'):
                if statement.strip():
                    conn.execute(text(statement.replace('CREATE TABLE ','CREATE TABLE IF NOT EXISTS ')))
            conn.commit()
            metadata = MetaData()
            metadata.reflect(bind=conn,only=manifest['load_order'])
            counts = [conn.execute(text(f'SELECT COUNT(*) FROM `{name}`')).scalar_one() for name in manifest['load_order']]
            conn.commit()
            if not any(counts):
                with conn.begin():
                    for name in manifest['load_order']:
                        table,items = metadata.tables[name],records(name)
                        if name == 'Batch':
                            items = topological_batches(items)
                        for row in items:
                            for col in table.columns:
                                if col.type.__class__.__name__ in ('DATETIME','TIMESTAMP') and row[col.name] is not None:
                                    row[col.name] = datetime.fromisoformat(row[col.name])
                        for start in range(0,len(items),1000):
                            conn.execute(table.insert(),items[start:start+1000])
                        print(f'Loaded {name}: {len(items):,}',flush=True)
            sql_result = verify_sql(conn,manifest)
            conn.commit()
            for statement in (ROOT/'database/mysql/002_operations.sql').read_text().split(';'):
                if statement.strip():
                    conn.execute(text(statement))
            conn.execute(text("INSERT IGNORE INTO quarantine_orders(batch_id,reason) SELECT batch_id,CONCAT('Replicated demo score tier ',risk_tier) FROM vw_cpis WHERE risk_tier IN ('assess','compromised')"))
            conn.commit()
            if 'sensor_readings' not in mongo.list_collection_names():
                mongo.create_collection('sensor_readings',validator={'$jsonSchema':{'bsonType':'object','required':['source','recorded_at','source_record_id','replica_index'],'properties':{'source':{'bsonType':'string'},'recorded_at':{'bsonType':'date'}}}})
            mongo.sensor_readings.create_index([('batch_id',1),('recorded_at',1)])
            mongo.sensor_readings.create_index([('device_id',1),('recorded_at',-1)])
            items = records('Master_Telemetry_Observation')
            for start in range(0,len(items),1000):
                operations = []
                for row in items[start:start+1000]:
                    doc = dict(row,_id='expanded10x-'+row['observation_id'],source='V3_REPLICATED_10X',source_sha256=EXPECTED_HASH,recorded_at=datetime.fromisoformat(row['timestamp']))
                    operations.append(UpdateOne({'_id':doc['_id']},{'$setOnInsert':doc},upsert=True))
                mongo.sensor_readings.bulk_write(operations)
            assert mongo.sensor_readings.count_documents({}) == 100000
            expected = {row['observation_id']:row for row in items}
            checked_mongo = 0
            for actual in mongo.sensor_readings.find({}):
                source = expected.pop(actual['observation_id'])
                for column,value in source.items():
                    assert actual[column] == value,(actual['_id'],column)
                    checked_mongo += 1
                assert actual['_id'] == 'expanded10x-'+source['observation_id']
                assert actual['source'] == 'V3_REPLICATED_10X' and actual['source_sha256'] == EXPECTED_HASH
                timestamp = datetime.fromisoformat(source['timestamp'])
                assert actual['recorded_at'] == timestamp.replace(microsecond=timestamp.microsecond//1000*1000)
            assert not expected
            print('All SQL and Mongo values verified',flush=True)
            after = original_snapshot()
            assert baseline == after,'Original data changed during expansion'
            conn.execute(text('INSERT IGNORE INTO expansion_runs(dataset_id,manifest_sha256) VALUES(:id,:sha)'),{'id':DATASET,'sha':manifest_hash})
            conn.commit()
            report = {'dataset_id':DATASET,'manifest_sha256':manifest_hash,'sql':sql_result,'mongo_count':100000,'checked_mongo_values':checked_mongo,'original_before':baseline,'original_after':after,'original_unchanged':True,'data_ready':True,'dashboard_reader':'configured separately by enable_expanded_reader.py'}
            target_dir = ROOT/'tasks/task_017_dataset_expansion'
            target_dir.mkdir(parents=True,exist_ok=True)
            (target_dir/'verification.json').write_text(encode(report))
            print(encode({'data_ready':True,'original_unchanged':True,'sql_rows':sum(sql_result['counts'].values()),'mongo_rows':100000,'checked_sql_values':sql_result['checked_sql_values'],'checked_mongo_values':checked_mongo}))
        finally:
            conn.execute(text("SELECT RELEASE_LOCK('frostguard_expanded_10x_load')"))


if __name__ == '__main__':
    load()
