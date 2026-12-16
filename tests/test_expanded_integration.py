"""Read-only verification of the separately installed 10x demo."""
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from backend.app import app
from backend.config import dataset_engine, dataset_mongo

@pytest.fixture
def client():
    with app.test_client() as client:
        with client.session_transaction() as state:
            state.update(username='expansion_verification',role='admin',csrf='read-only-check',dataset='original')
        client.environ_base['HTTP_X_CSRF_TOKEN'] = 'read-only-check'
        yield client


def choose(client, key):
    response = client.post('/api/dataset',json={'dataset':key})
    assert response.status_code == 200,response.json


def test_expanded_selection_and_source_recovery(client):
    catalog = client.get('/api/datasets').json
    assert all(item['available'] for item in catalog['items'])
    choose(client,'expanded_10x')
    overview = client.get('/api/overview').json
    assert overview['counts']['batches'] == 5000
    assert overview['observations'] == 100000 and overview['read_only']
    assert client.get('/api/location-history').json['total'] == 110000
    choose(client,'original')
    source = client.get('/api/overview').json
    assert source['counts']['batches'] == 500
    # Live readings may have been added locally; only the imported ones are fixed.
    assert dataset_mongo('original').sensor_readings.count_documents({'source':'V3_SYNTHETIC'}) == 10000


def test_replica_detail_and_filters(client):
    choose(client,'expanded_10x')
    batch_id = 'COPY09--BATCH-BCG-202401-0057'
    response = client.get('/api/batches',query_string={'batch_id':batch_id})
    assert response.status_code == 200 and response.json['total'] == 1
    batch = response.json['items'][0]
    assert batch['source_record_id'] == 'BATCH-BCG-202401-0057' and batch['replica_index'] == 9
    detail = client.get('/api/batches/'+batch_id)
    assert detail.status_code == 200
    assert all(row['batch_id'] == batch_id for row in detail.json['readings'])
    history = client.get('/api/location-history',query_string={'batch_id':batch_id,'facility_id':'2','date':'2024-01-21','hour':21}).json
    assert history['total'] == 1 and history['items'][0]['batch_id'] == batch_id
    assert len(client.get('/api/dashboard-options').json['batches']) == 5000


@pytest.mark.parametrize('path,payload',[
    ('sensor-readings',{}), ('retry-ingestion',{}), ('quarantine/1',{'status':'acknowledged','version':1}),
])
def test_expanded_rejects_mutations(client,path,payload):
    choose(client,'expanded_10x')
    assert client.post('/api/'+path,json=payload).status_code == 403


def test_reader_has_only_expanded_select_access():
    with dataset_engine('expanded_10x').connect() as conn:
        grants = [row[0] for row in conn.execute(text('SHOW GRANTS'))]
        assert len(grants) == 2 and sum('GRANT SELECT ON `frostguard_expanded_10x`.*' in grant for grant in grants) == 1
        assert any('GRANT USAGE ON *.*' in grant for grant in grants)
        with pytest.raises(DBAPIError):
            conn.execute(text('SELECT batch_id FROM frostguard.Batch LIMIT 1'))
