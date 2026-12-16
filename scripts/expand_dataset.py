"""Build a deterministic, traceable 10x copy without changing source assets."""
import csv
import hashlib
import json
import math
import re
import shutil
from pathlib import Path
from datetime import datetime, date
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx'
EXPECTED_HASH = 'a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d'
OUTPUT = ROOT / 'data/generated/expanded_10x'
FACTOR = 10
MAPPING = {'Product':'Products','Facility':'Facilities','Storage_Zone':'Storage_Zones','Vehicle':'Vehicles','Batch':'Batches','Shipment':'Shipments','Master_Telemetry_Observation':'Master_Observations','Sensor_Breach_Event':'Sensor_Events','CPIS_Weight_Configuration':'CPIS_Weight_Config','CPIS_Result':'CPIS_Results','ERSL_Result':'ERSL_Results','MKT_Result':'MKT_Results','BRPE_Result':'BRPE_Results','BRPE_Synthetic_Evidence':'BRPE_Synthetic_Evidence'}
REMAP = {
 'Batch': ('batch_id','parent_batch_id'),
 'Shipment': ('shipment_id','batch_id'),
 'Master_Telemetry_Observation': ('observation_id','batch_id'),
 'Sensor_Breach_Event': ('event_id',),
 'CPIS_Result': ('cpis_id','batch_id','triggered_by_event'),
 'ERSL_Result': ('batch_id',), 'MKT_Result': ('batch_id',),
 'BRPE_Result': ('assessment_id','source_event_id','origin_batch_id','assessed_batch_id','parent_batch_id','shipment_id'),
 'BRPE_Synthetic_Evidence': ('synthetic_evidence_id','assessment_id','batch_id'),
}
DATE_COLUMNS = {'timestamp','manufactured_date','expiry_date','deleted_at','batch_status_as_of_date','departed_at','arrived_at','detected_at','resolved_at','computed_at','assessment_date','exposure_start','exposure_end','assessed_at','occupancy_start','occupancy_end','last_calibration'}
BATCH_TOKEN = re.compile(r'(?<![A-Za-z0-9_-])BATCH-[A-Z]+-\d{6}-\d+(?:-SPLIT-\d+)?(?![A-Za-z0-9_-])')
EVENT_TOKEN = re.compile(r'\b(Event-|event )(\d+)\b')
TEXT_COLUMNS = ('propagation_path','explanation','scenario_note')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encode(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + '\n'


def identifier(value):
    if value is None or pd.isna(value):
        return None
    return str(int(value)) if isinstance(value,(int,float)) and not isinstance(value,bool) else str(value)


def copy_id(value, replica):
    return value if value is None or replica == 0 else f'COPY{replica:02d}--{value}'


def copy_text(value, replica):
    if not isinstance(value,str) or replica == 0:
        return value
    result = BATCH_TOKEN.sub(lambda match:copy_id(match.group(),replica),value)
    return EVENT_TOKEN.sub(lambda match:match.group(1)+copy_id(match.group(2),replica),result)


def source_records():
    """Read typed workbook values, retaining source precision in JSON-compatible data."""
    if digest(SOURCE) != EXPECTED_HASH:
        raise ValueError('Original workbook differs from the reviewed source')
    workbook = pd.read_excel(SOURCE, sheet_name=None, dtype=object)
    schemas = list(csv.DictReader((ROOT/'tasks/task_006_formal_normalization/reports/normalized_relation_schema.csv').open()))
    frames, keys = {}, {}
    omitted = {'CPIS_Result':{'risk_tier'}, 'MKT_Result':{'mkt_kelvin'}, 'BRPE_Synthetic_Evidence':{'source_event_id'}}
    for schema in schemas:
        name = schema['normalized_relation_name']
        if name in MAPPING:
            columns = [col for col in schema['attribute_list'].split(', ') if col not in omitted.get(name,set())]
            frames[name] = workbook[MAPPING[name]].rename(columns={'cpis_tier':'risk_tier'})[columns].copy()
            keys[name] = schema['primary_key']
    frames['Postal_Code_Directory'] = workbook['Facilities'][['pincode','district','state']].drop_duplicates()
    frames['Manufacturer'] = workbook['Products'][['manufacturer_id']].drop_duplicates()
    gateways = workbook['Master_Observations'][['device_id']].drop_duplicates()
    loggers = workbook['Sensor_Events'][['device_id']].drop_duplicates()
    frames['Equipment'] = pd.concat([gateways.assign(device_type='telemetry_gateway'),loggers.assign(device_type='incident_logger')],ignore_index=True)
    frames['Telemetry_Gateway'], frames['Incident_Logger'] = gateways, loggers
    frames['BRPE_Propagation_Rule'] = workbook['BRPE_Results'][['rule_id','relationship_type','rule_version']].drop_duplicates()
    frames['CPIS_Risk_Tier_Lookup'] = workbook['CPIS_Results'][['cpis_tier','recommendation']].drop_duplicates().rename(columns={'cpis_tier':'risk_tier'})
    keys.update(Postal_Code_Directory='pincode',Manufacturer='manufacturer_id',Equipment='device_id',Telemetry_Gateway='device_id',Incident_Logger='device_id',BRPE_Propagation_Rule='rule_id',CPIS_Risk_Tier_Lookup='risk_tier')
    result = {}
    for name, frame in frames.items():
        converted = []
        for record in frame.to_dict('records'):
            row = {}
            for column, value in record.items():
                if pd.isna(value):
                    value = None
                elif column == keys[name] or column.endswith('_id') or column in ('current_location','destination_loc','origin_location','pincode','triggered_by_event','contact_phone'):
                    value = identifier(value)
                elif column in DATE_COLUMNS:
                    value = pd.Timestamp(value).tz_localize('UTC') if pd.Timestamp(value).tzinfo is None else pd.Timestamp(value).tz_convert('UTC')
                    value = value.tz_localize(None).isoformat(timespec='microseconds')
                elif hasattr(value,'item'):
                    value = value.item()
                row[column] = value
            converted.append(row)
        result[name] = converted
    return result, keys


def expand(base, keys, factor=FACTOR):
    if not isinstance(factor,int) or isinstance(factor,bool) or not 1 <= factor <= 99:
        raise ValueError('Replica factor must be an integer between 1 and 99')
    tables = {}
    for name, records in base.items():
        if name not in REMAP:
            tables[name] = [dict(row) for row in records]
            continue
        tables[name] = []
        for replica in range(factor):
            for source in records:
                row = dict(source)
                for column in REMAP[name]:
                    row[column] = copy_id(row[column],replica)
                for column in TEXT_COLUMNS:
                    if column in row:
                        row[column] = copy_text(row[column],replica)
                row.update(source_record_id=source[keys[name]],replica_index=replica,is_replica=replica != 0)
                tables[name].append(row)
    return tables


def schema_metadata(sql):
    """Read generated SQL declarations for identity and relationship validation."""
    tables = {}
    for match in re.finditer(r'CREATE TABLE `?(\w+)`?\s*\((.*?)\)\s*;',sql,re.S):
        name,body = match.groups()
        primary = re.search(r'PRIMARY KEY \(([^)]+)\)',body)
        foreign = re.findall(r'FOREIGN KEY\(([^)]+)\) REFERENCES `?(\w+)`? \(([^)]+)\)',body)
        uniques = re.findall(r'UNIQUE \(([^)]+)\)',body)
        tables[name] = {'pk':primary.group(1).strip(), 'foreign':foreign, 'uniques':[[c.strip() for c in item.split(',')] for item in uniques]}
    return tables


def validate(tables, base, keys, factor, sql):
    metadata = schema_metadata(sql)
    if set(metadata) != set(tables):
        raise AssertionError('Schema and export table sets differ')
    checked_values = 0
    for name, records in tables.items():
        expected = len(base[name]) * (factor if name in REMAP else 1)
        assert len(records) == expected, name
        primary = keys[name]
        ids = [row[primary] for row in records]
        assert None not in ids and len(ids) == len(set(ids)), (name,'primary keys')
        assert all(len(str(value)) <= 100 for value in ids), (name,'identifier length')
        source_map = {row[primary]:row for row in base[name]}
        if name in REMAP:
            expected_ids = {copy_id(source_id, replica) for source_id in source_map for replica in range(factor)}
            assert set(ids) == expected_ids, (name, 'expected replica coverage')
        for row in records:
            replica = row.get('replica_index',0)
            if name in REMAP:
                assert type(replica) is int and 0 <= replica < factor, (name, 'replica index')
                assert 'replica_index' in row and row.get('is_replica') is (replica != 0), (name, 'replica metadata')
                assert row.get('source_record_id') in source_map, (name, 'source record identity')
            source = source_map[row.get('source_record_id',row[primary])]
            for column,value in source.items():
                expected_value = copy_id(value,replica) if column in REMAP.get(name,()) else copy_text(value,replica) if column in TEXT_COLUMNS else value
                assert row[column] == expected_value, (name,row[primary],column)
                checked_values += 1
        for column,target,target_column in metadata[name]['foreign']:
            allowed = {row[target_column.strip()] for row in tables[target]}
            assert all(row[column.strip()] is None or row[column.strip()] in allowed for row in records), (name,column,'foreign key')
        for columns in metadata[name]['uniques']:
            values = [tuple(row[column] for column in columns) for row in records if all(row[column] is not None for column in columns)]
            assert len(values) == len(set(values)), (name,columns,'unique key')
    return {'status':'passed','checked_source_values':checked_values,'all_primary_keys_unique':True,'all_foreign_keys_resolve':True,'all_declared_unique_keys_pass':True,'copied_values_exact':True}


def build(output=OUTPUT):
    base, keys = source_records()
    tables = expand(base,keys)
    sql = (ROOT/'database/mysql/001_schema.sql').read_text()
    verification = validate(tables,base,keys,FACTOR,sql)
    sql = re.sub(r'DATETIME(?!\()','DATETIME(6)',sql).replace('FLOAT','DOUBLE')
    sql = re.sub(r'(contact_phone\s+)DOUBLE',r'\1VARCHAR(32)',sql)
    for name in REMAP:
        sql = sql.replace(f'CREATE TABLE `{name}` (',f'CREATE TABLE `{name}` (\n\tsource_record_id VARCHAR(100) NOT NULL,\n\treplica_index SMALLINT NOT NULL,\n\tis_replica BOOLEAN NOT NULL,')
    source_manifest = json.loads((ROOT/'data/normalized/exports/manifest.json').read_text())
    payloads = {f'{name}.json':encode(records) for name,records in tables.items()}
    payloads['schema.sql'] = sql
    manifest = {'dataset_id':'expanded_10x','label':'10× replicated demo','factor':FACTOR,'method':'deterministic linked replication, no measurement perturbation','source_sha256':EXPECTED_HASH,'source_workbook_copy':'source/FROSTGUARD_Master_FINAL_v3.xlsx','load_order':source_manifest['load_order'],'primary_keys':keys,'source_counts':{name:len(records) for name,records in base.items()},'counts':{name:len(records) for name,records in tables.items()},'replicated_tables':list(REMAP),'file_sha256':{name:hashlib.sha256(value.encode()).hexdigest() for name,value in payloads.items()},'validation':verification,'limitations':['Replication adds scale, not independent observations.','Products, facilities, zones, vehicles and devices are shared reference identities.','Dates, measurements and scores remain source values; repeated device/time combinations are expected.','Existing source inconsistencies and placeholder Mongo GPS/raw references are preserved.','Original dataset and its separate import-precision defects are unchanged.']}
    payloads['manifest.json'] = encode(manifest)
    if output.exists():
        for name,content in payloads.items():
            if not (output/name).exists() or (output/name).read_text() != content:
                raise ValueError('Existing expanded files differ; refusing to overwrite '+str(output/name))
        assert digest(output/manifest['source_workbook_copy']) == EXPECTED_HASH
        print('Existing deterministic expansion verified')
        return manifest
    output.mkdir(parents=True)
    for name,content in payloads.items():
        (output/name).write_text(content)
    copied_source = output/manifest['source_workbook_copy']
    copied_source.parent.mkdir()
    shutil.copy2(SOURCE,copied_source)
    assert digest(copied_source) == digest(SOURCE) == EXPECTED_HASH
    print(encode({'created':str(output),'counts':manifest['counts'],'validation':verification}))
    return manifest


if __name__ == '__main__':
    build()
