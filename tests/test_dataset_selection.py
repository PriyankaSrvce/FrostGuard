"""Dataset isolation checks; no source records are inserted or changed."""
import importlib
import pytest
from werkzeug.security import generate_password_hash
from backend.config import (active_dataset_id, dataset_engine, dataset_mongo,
                            engine, mongo, original_engine,
                            reset_active_dataset, set_active_dataset)

module = importlib.import_module('backend.app')
app = module.app


@pytest.fixture
def client():
    with app.test_client() as client:
        with client.session_transaction() as state:
            state.update(username='read_only_dataset_test', role='admin', csrf='test-token')
        client.environ_base['HTTP_X_CSRF_TOKEN'] = 'test-token'
        yield client


def catalog(dataset_id):
    expanded = dataset_id == 'expanded_10x'
    return {'id': dataset_id, 'label': '10× replicated demo' if expanded else 'Original V3 synthetic',
            'available': True, 'read_only': expanded, 'replication_factor': 10 if expanded else 1,
            'batches': 5000 if expanded else 500, 'observations': 100000 if expanded else 10000}


def test_original_default_and_request_scoped_connections():
    assert active_dataset_id() == 'original'
    assert engine._get_current_object() is original_engine
    token = set_active_dataset('expanded_10x')
    try:
        assert engine._get_current_object() is dataset_engine('expanded_10x')
        assert mongo._get_current_object().name == 'frostguard_expanded_10x'
    finally:
        reset_active_dataset(token)
    assert engine._get_current_object() is original_engine
    assert mongo._get_current_object().name == 'frostguard'


def test_unknown_session_dataset_cannot_select_arbitrary_database():
    token = set_active_dataset('mysql')
    try:
        assert active_dataset_id() == 'original'
    finally:
        reset_active_dataset(token)


def test_dataset_list_and_switch(client, monkeypatch):
    monkeypatch.setattr(module, 'dataset_summary', catalog)
    data = client.get('/api/datasets').json
    assert data['selected'] == 'original'
    assert len(data['items']) == 2
    assert client.post('/api/dataset', json={'dataset': 'expanded_10x'}).json['dataset']['read_only']
    assert client.get('/api/session').json['dataset'] == 'expanded_10x'
    assert client.post('/api/dataset', json={'dataset': 'original'}).status_code == 200
    assert client.get('/api/session').json['dataset'] == 'original'


def test_unready_copy_cannot_replace_session(client, monkeypatch):
    monkeypatch.setattr(module, 'dataset_summary', lambda key: {**catalog(key), 'available': False})
    assert client.post('/api/dataset', json={'dataset': 'expanded_10x'}).status_code == 409
    assert client.get('/api/session').json['dataset'] == 'original'


@pytest.mark.parametrize('value', ['other', 'frostguard_expanded_10x', 'original;DROP DATABASE frostguard', None, []])
def test_reject_unsupported_dataset(client, value):
    assert client.post('/api/dataset', json={'dataset': value}).status_code == 400


def test_switch_requires_csrf_and_authentication(client):
    assert client.post('/api/dataset', json={'dataset': 'expanded_10x'}, headers={'X-CSRF-Token': 'bad'}).status_code == 403
    with app.test_client() as anonymous:
        assert anonymous.get('/api/datasets').status_code == 401
        assert anonymous.post('/api/dataset', json={'dataset': 'original'}).status_code == 401


@pytest.mark.parametrize('route', ['sensor-readings', 'retry-ingestion', 'quarantine/1'])
def test_replicated_copy_blocks_writes_before_database_access(client, route):
    with client.session_transaction() as state:
        state['dataset'] = 'expanded_10x'
    response = client.post('/api/' + route, json={})
    assert response.status_code == 403
    assert 'read only' in response.json['error']


def test_replicated_copy_allows_calculation_previews(client):
    with client.session_transaction() as state:
        state['dataset'] = 'expanded_10x'
    response = client.post('/api/calculate', json={'kind': 'mkt', 'temperatures': [5, 5], 'durations': [1, 1]})
    assert response.status_code == 200 and response.json['mkt_celsius'] == pytest.approx(5)


def test_replicated_copy_allows_lineage_preview(client, monkeypatch):
    with client.session_transaction() as state:
        state['dataset'] = 'expanded_10x'
    monkeypatch.setattr(module, 'rows', lambda query, parameters=None: [{'batch_id': 'copy-batch'}] if parameters else [])
    response = client.post('/api/propagate', json={'batch_id': 'copy-batch'})
    assert response.status_code == 200


def test_login_always_uses_original_accounts_and_resets_dataset(client, monkeypatch):
    with client.session_transaction() as state:
        state['dataset'] = 'expanded_10x'
    used = []
    def account_query(query, parameters=None, connection_engine=None):
        used.append(connection_engine)
        return [{'username': 'reader', 'role': 'viewer', 'password_hash': generate_password_hash('test-password')}]
    monkeypatch.setattr(module, 'rows', account_query)
    response = client.post('/api/login', json={'username': 'reader', 'password': 'test-password'})
    assert response.status_code == 200
    assert used == [original_engine]
    assert response.json['dataset'] == 'original'


def test_browser_request_rejects_changed_dataset(client):
    with client.session_transaction() as state:
        state['dataset'] = 'expanded_10x'
    response = client.get('/api/batches', headers={'X-FrostGuard-Dataset': 'original'})
    assert response.status_code == 409
    assert 'another tab' in response.json['error']
