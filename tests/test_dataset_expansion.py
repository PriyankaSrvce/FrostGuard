"""Read-only checks for deterministic replication and source fidelity."""
from copy import deepcopy
from pathlib import Path
import json
import pytest
from scripts import expand_dataset as expansion


SCHEMA = '''
CREATE TABLE `Facility` (
 location_id VARCHAR(100) NOT NULL,
 PRIMARY KEY (location_id)
);
CREATE TABLE `Batch` (
 batch_id VARCHAR(100) NOT NULL,
 parent_batch_id VARCHAR(100),
 current_location VARCHAR(100),
 PRIMARY KEY (batch_id),
 FOREIGN KEY(parent_batch_id) REFERENCES `Batch` (batch_id),
 FOREIGN KEY(current_location) REFERENCES `Facility` (location_id)
);
CREATE TABLE `Shipment` (
 shipment_id VARCHAR(100) NOT NULL,
 batch_id VARCHAR(100),
 PRIMARY KEY (shipment_id),
 FOREIGN KEY(batch_id) REFERENCES `Batch` (batch_id)
);
'''


@pytest.fixture
def source():
    return {
        'Facility': [{'location_id': '7', 'name': 'Source facility'}],
        'Batch': [
            {'batch_id': 'BATCH-TEST-202401-0001', 'parent_batch_id': None, 'current_location': '7', 'quantity_current': 1234},
            {'batch_id': 'BATCH-TEST-202401-0001-SPLIT-001', 'parent_batch_id': 'BATCH-TEST-202401-0001', 'current_location': '7', 'quantity_current': 100},
        ],
        'Shipment': [{'shipment_id': '5', 'batch_id': 'BATCH-TEST-202401-0001', 'temperature': 5.123456789012345}],
    }


@pytest.fixture
def keys():
    return {'Facility': 'location_id', 'Batch': 'batch_id', 'Shipment': 'shipment_id'}


def test_linked_copies_preserve_values_and_source(source, keys):
    before = deepcopy(source)
    output = expansion.expand(source, keys, 3)
    assert len(output['Batch']) == 6
    assert len(output['Shipment']) == 3
    assert output['Facility'] == source['Facility']
    assert source == before
    for replica in range(3):
        root, child = output['Batch'][replica * 2:replica * 2 + 2]
        assert root['batch_id'] == expansion.copy_id(source['Batch'][0]['batch_id'], replica)
        assert root['parent_batch_id'] is None
        assert child['parent_batch_id'] == root['batch_id']
        assert root['current_location'] == '7'
        assert root['quantity_current'] == 1234
        assert child['source_record_id'] == source['Batch'][1]['batch_id']
        assert child['replica_index'] == replica
        assert child['is_replica'] == (replica != 0)
        assert output['Shipment'][replica]['batch_id'] == root['batch_id']
        assert output['Shipment'][replica]['temperature'] == source['Shipment'][0]['temperature']
    assert expansion.validate(output, source, keys, 3, SCHEMA)['status'] == 'passed'


def test_copy_null_and_original_identity():
    assert expansion.copy_id(None, 9) is None
    assert expansion.copy_id('123', 0) == '123'
    assert expansion.copy_id('123', 9) == 'COPY09--123'
    assert expansion.identifier(float('nan')) is None
    assert expansion.identifier(123.0) == '123'


def test_embedded_identifier_tokens_match_whole_ids():
    text = 'Event-13 -> Batch(BATCH-ROT-202401-0034) -> Batch(BATCH-ROT-202401-0034-SPLIT-123). During event 13, zone 37, 363 minutes.'
    copied = expansion.copy_text(text, 2)
    assert copied == 'Event-COPY02--13 -> Batch(COPY02--BATCH-ROT-202401-0034) -> Batch(COPY02--BATCH-ROT-202401-0034-SPLIT-123). During event COPY02--13, zone 37, 363 minutes.'
    assert expansion.copy_text(text, 0) == text
    assert expansion.copy_text(None, 2) is None
    assert expansion.copy_text('COPY02--BATCH-ROT-202401-0034', 2) == 'COPY02--BATCH-ROT-202401-0034'


@pytest.mark.parametrize('factor', [0, 100, -1, True, 2.5, '10'])
def test_invalid_factors_rejected(source, keys, factor):
    with pytest.raises(ValueError):
        expansion.expand(source, keys, factor)


def test_mixed_replica_reference_is_rejected(source, keys):
    output = expansion.expand(source, keys, 2)
    output['Shipment'][1]['batch_id'] = source['Batch'][0]['batch_id']
    with pytest.raises(AssertionError):
        expansion.validate(output, source, keys, 2, SCHEMA)


def test_duplicate_primary_key_is_rejected(source, keys):
    output = expansion.expand(source, keys, 2)
    output['Batch'][1] = dict(output['Batch'][0])
    with pytest.raises(AssertionError, match='primary keys'):
        expansion.validate(output, source, keys, 2, SCHEMA)


def test_missing_foreign_key_is_rejected(source, keys):
    source['Shipment'][0]['batch_id'] = 'missing-batch'
    output = expansion.expand(source, keys, 2)
    with pytest.raises(AssertionError, match='foreign key'):
        expansion.validate(output, source, keys, 2, SCHEMA)


def test_duplicate_unique_tuple_is_rejected():
    source = {'Master_Telemetry_Observation': [
        {'observation_id': '1', 'batch_id': 'B', 'timestamp': '2024-01-01T00:00:00.000000'},
        {'observation_id': '2', 'batch_id': 'B', 'timestamp': '2024-01-01T00:00:00.000000'},
    ]}
    keys = {'Master_Telemetry_Observation': 'observation_id'}
    schema = '''CREATE TABLE `Master_Telemetry_Observation` (
        observation_id VARCHAR(100), batch_id VARCHAR(100), timestamp DATETIME,
        PRIMARY KEY (observation_id), UNIQUE (batch_id, timestamp)
    );'''
    output = expansion.expand(source, keys, 2)
    with pytest.raises(AssertionError, match='unique key'):
        expansion.validate(output, source, keys, 2, schema)


def test_actual_schema_includes_quoted_foreign_targets():
    sql = (expansion.ROOT / 'database/mysql/001_schema.sql').read_text()
    metadata = expansion.schema_metadata(sql)
    assert len(metadata) == 21
    assert ('parent_batch_id', 'Batch', 'batch_id') in metadata['Batch']['foreign']
    assert ['source_event_id', 'assessed_batch_id'] in metadata['BRPE_Result']['uniques']


def test_json_round_trip_keeps_full_numeric_precision():
    row = {'measurement': 5.123456789012345, 'missing': None, 'phone': '919813356886', 'time': '2026-11-02T15:48:52.501153'}
    assert json.loads(expansion.encode(row)) == row
    with pytest.raises(ValueError):
        expansion.encode({'measurement': float('nan')})


def test_replica_identifier_coverage_is_exact(source, keys):
    output = expansion.expand(source, keys, 2)
    # All IDs remain unique and all references resolve, but replica 1 is missing.
    for name in ('Batch', 'Shipment'):
        for row in output[name]:
            if row['replica_index'] == 1:
                row['replica_index'] = 99
                for field in expansion.REMAP[name]:
                    if row[field] is not None:
                        row[field] = row[field].replace('COPY01--', 'COPY99--')
    with pytest.raises(AssertionError, match='expected replica coverage'):
        expansion.validate(output, source, keys, 2, SCHEMA)


@pytest.mark.parametrize('field,value', [
    ('replica_index', True),
    ('replica_index', 1.0),
    ('replica_index', -1),
    ('is_replica', 1),
    ('is_replica', False),
    ('source_record_id', 'missing-source'),
])
def test_replica_provenance_metadata_is_validated(source, keys, field, value):
    output = expansion.expand(source, keys, 2)
    output['Shipment'][1][field] = value
    with pytest.raises(AssertionError):
        expansion.validate(output, source, keys, 2, SCHEMA)


def test_missing_replica_metadata_is_rejected(source, keys):
    output = expansion.expand(source, keys, 2)
    del output['Shipment'][0]['replica_index']
    with pytest.raises(AssertionError, match='replica metadata'):
        expansion.validate(output, source, keys, 2, SCHEMA)
