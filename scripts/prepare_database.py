"""Generate reviewed SQL and deterministic normalized exports from immutable V3."""
import csv
import hashlib
import json
from pathlib import Path
import pandas as pd
from sqlalchemy import MetaData, Table, Column, String, Text, Float, BigInteger, DateTime, ForeignKeyConstraint, UniqueConstraint, CheckConstraint
from sqlalchemy.schema import CreateTable
from sqlalchemy.dialects.mysql import DATETIME, dialect

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data/raw/original_dataset/FROSTGUARD_Master_FINAL_v3 (1).xlsx'
MAPPING = {'Product':'Products','Facility':'Facilities','Storage_Zone':'Storage_Zones','Vehicle':'Vehicles','Batch':'Batches','Shipment':'Shipments','Master_Telemetry_Observation':'Master_Observations','Sensor_Breach_Event':'Sensor_Events','CPIS_Weight_Configuration':'CPIS_Weight_Config','CPIS_Result':'CPIS_Results','ERSL_Result':'ERSL_Results','MKT_Result':'MKT_Results','BRPE_Result':'BRPE_Results','BRPE_Synthetic_Evidence':'BRPE_Synthetic_Evidence'}

def prepare():
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == 'a1c0579a44773806f101e0b9c43da7a5e37d81cedc0a55d466f026cb09f26f5d'
    workbook = pd.read_excel(SOURCE, sheet_name=None)
    schemas = list(csv.DictReader((ROOT/'tasks/task_006_formal_normalization/reports/normalized_relation_schema.csv').open()))
    frames = {}
    keys = {}
    for schema in schemas:
        name = schema['normalized_relation_name']
        if name not in MAPPING:
            continue
        frame = workbook[MAPPING[name]].rename(columns={'cpis_tier':'risk_tier'}).copy()
        columns = schema['attribute_list'].split(', ')
        if name == 'CPIS_Result':
            columns.remove('risk_tier')  # Derived through the score-tier view.
        if name == 'MKT_Result':
            columns.remove('mkt_kelvin')  # Derived in view.
        if name == 'BRPE_Synthetic_Evidence':
            columns.remove('source_event_id')  # Recovered from assessment.
        frames[name] = frame[columns]
        keys[name] = schema['primary_key']
    frames['Postal_Code_Directory'] = workbook['Facilities'][['pincode','district','state']].drop_duplicates()
    assert frames['Postal_Code_Directory'].pincode.is_unique
    # Preserve referenced facility identities; role inconsistencies are documented for review.
    frames['Manufacturer'] = workbook['Products'][['manufacturer_id']].drop_duplicates()
    observations = workbook['Master_Observations']
    events = workbook['Sensor_Events']
    gateways = observations[['device_id']].drop_duplicates()
    loggers = events[['device_id']].drop_duplicates()
    frames['Equipment'] = pd.concat([gateways.assign(device_type='telemetry_gateway'),loggers.assign(device_type='incident_logger')], ignore_index=True)
    assert frames['Equipment'].device_id.is_unique
    frames['Telemetry_Gateway'] = gateways
    frames['Incident_Logger'] = loggers
    frames['BRPE_Propagation_Rule'] = workbook['BRPE_Results'][['rule_id','relationship_type','rule_version']].drop_duplicates()
    frames['CPIS_Risk_Tier_Lookup'] = workbook['CPIS_Results'][['cpis_tier','recommendation']].drop_duplicates().rename(columns={'cpis_tier':'risk_tier'})
    keys.update(Postal_Code_Directory='pincode',Manufacturer='manufacturer_id',Equipment='device_id',Telemetry_Gateway='device_id',Incident_Logger='device_id',BRPE_Propagation_Rule='rule_id',CPIS_Risk_Tier_Lookup='risk_tier')
    foreign = {
        'Facility': {'pincode':'Postal_Code_Directory.pincode'},
        'Manufacturer': {'manufacturer_id':'Facility.location_id'},
        'Product': {'manufacturer_id':'Manufacturer.manufacturer_id'},
        'Storage_Zone': {'location_id':'Facility.location_id'},
        'Batch': {'parent_batch_id':'Batch.batch_id','product_id':'Product.product_id','current_location':'Facility.location_id','current_zone_id':'Storage_Zone.zone_id'},
        'Shipment': {'batch_id':'Batch.batch_id','origin_location':'Facility.location_id','destination_loc':'Facility.location_id','vehicle_id':'Vehicle.vehicle_id','origin_zone_id':'Storage_Zone.zone_id','dest_zone_id':'Storage_Zone.zone_id'},
        'Telemetry_Gateway': {'device_id':'Equipment.device_id'},
        'Incident_Logger': {'device_id':'Equipment.device_id'},
        'Master_Telemetry_Observation': {'batch_id':'Batch.batch_id','device_id':'Telemetry_Gateway.device_id','location_id':'Facility.location_id','zone_id':'Storage_Zone.zone_id'},
        'Sensor_Breach_Event': {'device_id':'Incident_Logger.device_id','location_id':'Facility.location_id','zone_id':'Storage_Zone.zone_id'},
        'CPIS_Weight_Configuration': {'product_id':'Product.product_id'},
        'CPIS_Result': {'batch_id':'Batch.batch_id','weight_config_id':'CPIS_Weight_Configuration.weight_config_id','triggered_by_event':'Sensor_Breach_Event.event_id'},
        'ERSL_Result': {'batch_id':'Batch.batch_id'}, 'MKT_Result': {'batch_id':'Batch.batch_id'},
        'BRPE_Result': {'source_event_id':'Sensor_Breach_Event.event_id','origin_batch_id':'Batch.batch_id','assessed_batch_id':'Batch.batch_id','parent_batch_id':'Batch.batch_id','shipment_id':'Shipment.shipment_id','source_facility_id':'Facility.location_id','dest_facility_id':'Facility.location_id','storage_zone_id':'Storage_Zone.zone_id','rule_id':'BRPE_Propagation_Rule.rule_id'},
        'BRPE_Synthetic_Evidence': {'assessment_id':'BRPE_Result.assessment_id','batch_id':'Batch.batch_id','facility_id':'Facility.location_id','storage_zone_id':'Storage_Zone.zone_id'}}
    unique = {'Storage_Zone':[('location_id','zone_label')],'Vehicle':[('registration',)],'Master_Telemetry_Observation':[('batch_id','timestamp')],'CPIS_Result':[('batch_id',)],'BRPE_Result':[('source_event_id','assessed_batch_id')],'BRPE_Synthetic_Evidence':[('assessment_id','batch_role')]}
    metadata = MetaData()
    for name, frame in frames.items():
        columns = []
        for column in frame:
            series = frame[column]
            is_key = column == keys[name] or column in foreign.get(name,{}) or column.endswith('_id') or column in ('current_location','destination_loc','origin_location','pincode')
            if column == 'contact_phone':
                datatype = String(32)  # FLOAT rounded phone numbers
                frame[column] = series.map(lambda value: None if pd.isna(value) else str(int(value)) if isinstance(value,(float,int)) else str(value))
            elif is_key:
                datatype = String(100)
                frame[column] = series.map(lambda value: None if pd.isna(value) else str(int(value)) if isinstance(value,(float,int)) else str(value))
            elif column in ('timestamp','manufactured_date','expiry_date','deleted_at','batch_status_as_of_date','departed_at','arrived_at','detected_at','resolved_at','computed_at','assessment_date','exposure_start','exposure_end','assessed_at','occupancy_start','occupancy_end','last_calibration'):
                # These two source columns carry fractional seconds.
                datatype = DATETIME(fsp=6) if column in ('computed_at','assessed_at') else DateTime()
                frame[column] = pd.to_datetime(series, format='mixed', utc=True).dt.tz_localize(None)
            elif pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
                datatype = Float()
            else:
                datatype = Text() if column in ('explanation','propagation_path','scenario_note','config_source','address') else String(255)
            columns.append(Column(column, datatype, primary_key=column == keys[name], nullable=column != keys[name] and (series.isna().any() or column == 'parent_batch_id')))
        constraints = [ForeignKeyConstraint([col],[target]) for col,target in foreign.get(name,{}).items()]
        constraints += [UniqueConstraint(*cols) for cols in unique.get(name,[])]
        if name == 'CPIS_Weight_Configuration':
            constraints.append(CheckConstraint('ABS(thermal_weight + humidity_weight + light_weight + mechanical_weight + age_weight - 1) < 0.000001'))
        if name == 'CPIS_Result':
            constraints.append(CheckConstraint('cpis_value BETWEEN 0 AND 1'))
        if name == 'Batch':
            constraints.append(CheckConstraint('quantity_current >= 0 AND quantity_initial >= quantity_current'))
        Table(name,metadata,*columns,*constraints)
    out = ROOT/'data/normalized/exports'
    out.mkdir(parents=True,exist_ok=True)
    order = [table.name for table in metadata.sorted_tables]
    for name, frame in frames.items():
        frame.to_json(out/f'{name}.json',orient='records',date_format='iso',date_unit='us',indent=2)
    (out/'manifest.json').write_text(json.dumps({'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'load_order':order,'counts':{name:len(frame) for name,frame in frames.items()}},indent=2))
    sql = '\n\n'.join(str(CreateTable(metadata.tables[name]).compile(dialect=dialect()))+';' for name in order)
    (ROOT/'database/mysql/001_schema.sql').write_text('-- Generated by scripts/prepare_database.py from V3 and documented physical decisions.\n'+sql)
    print(json.dumps({name:len(frame) for name,frame in frames.items()},indent=2))

if __name__ == '__main__':
    prepare()
