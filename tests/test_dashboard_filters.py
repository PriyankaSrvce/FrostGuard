"""Read-only integration checks for browsing the imported dataset."""
from datetime import datetime
import pytest
from backend.app import app, rows


@pytest.fixture
def viewer():
    # A signed test session avoids creating users or writing source/audit records.
    with app.test_client() as client:
        with client.session_transaction() as state:
            state.update(username='dashboard_read_only_check', role='viewer', csrf='test')
        yield client


def fetch(viewer, path, **query):
    response = viewer.get('/api/' + path, query_string=query)
    assert response.status_code == 200, response.json
    return response.json


def test_options_cover_imported_records(viewer):
    data = fetch(viewer, 'dashboard-options')
    assert (len(data['batches']), len(data['products']), len(data['facilities'])) == (500, 16, 50)
    assert [row['batch_id'] for row in data['batches']] == sorted(row['batch_id'] for row in data['batches'])
    assert data['timezone'] == 'UTC'
    assert data['first_date'] <= data['last_date']


def test_inventory_combines_filters_and_legacy_search(viewer):
    batch = rows('SELECT * FROM vw_batch_dashboard ORDER BY batch_id LIMIT 1')[0]
    data = fetch(viewer, 'batches', batch_id=batch['batch_id'], product_id=batch['product_id'], facility_id=batch['current_location'], tier=batch['risk_tier'])
    assert data['total'] == 1 and data['items'][0]['batch_id'] == batch['batch_id']
    assert fetch(viewer, 'batches', search=batch['batch_id'])['total'] == 1
    assert fetch(viewer, 'batches', batch_id=batch['batch_id'], product_id='missing')['total'] == 0


@pytest.mark.parametrize('direction', ['asc', 'desc'])
def test_inventory_sort_applies_before_pagination(viewer, direction):
    first = fetch(viewer, 'batches', sort='cpis', direction=direction)
    second = fetch(viewer, 'batches', sort='cpis', direction=direction, page=2)
    actual = [row['batch_id'] for row in first['items'] + second['items']]
    expected = rows('SELECT batch_id FROM vw_batch_dashboard ORDER BY cpis_value ' + direction + ',batch_id ASC LIMIT 50')
    assert actual == [row['batch_id'] for row in expected]
    assert len(set(actual)) == 50
    assert first['total'] == second['total'] == 500


def test_history_source_coverage_and_sort(viewer):
    assert fetch(viewer, 'location-history')['total'] == 11000
    assert fetch(viewer, 'location-history', kind='observation')['total'] == 10000
    assert fetch(viewer, 'location-history', kind='shipment')['total'] == 1000
    first = fetch(viewer, 'location-history', direction='desc')
    second = fetch(viewer, 'location-history', direction='desc', page=2)
    combined = first['items'] + second['items']
    assert len({row['record_id'] for row in combined}) == 50
    times = [datetime.fromisoformat(row['occurred_at']) for row in combined]
    assert times == sorted(times, reverse=True)
    assert all(row['occurred_at'].endswith('Z') for row in combined)


def test_history_observation_exact_batch_place_day_hour(viewer):
    observation = rows('SELECT o.*,b.product_id FROM Master_Telemetry_Observation o JOIN Batch b USING(batch_id) ORDER BY observation_id LIMIT 1')[0]
    time = observation['timestamp']
    query = dict(kind='observation', batch_id=observation['batch_id'], product_id=observation['product_id'], facility_id=observation['location_id'], date=time.date().isoformat(), hour=time.hour)
    data = fetch(viewer, 'location-history', **query)
    assert 'observation:' + str(observation['observation_id']) in {row['record_id'] for row in data['items']}
    for row in data['items']:
        assert row['batch_id'] == observation['batch_id']
        assert row['location_id'] == observation['location_id']
        timestamp = datetime.fromisoformat(row['occurred_at'])
        assert timestamp.date() == time.date() and timestamp.hour == time.hour
    assert fetch(viewer, 'location-history', **{**query, 'facility_id': 'missing'})['total'] == 0


def test_history_shipment_overlap_and_both_endpoints(viewer):
    shipment = rows('SELECT * FROM Shipment WHERE MINUTE(departed_at)=0 AND MINUTE(arrived_at)=0 AND SECOND(arrived_at)=0 ORDER BY shipment_id LIMIT 1')[0]
    identity = 'shipment:' + str(shipment['shipment_id'])
    start, end = shipment['departed_at'], shipment['arrived_at']
    query = dict(kind='shipment', batch_id=shipment['batch_id'], date=start.date().isoformat(), hour=start.hour)
    for facility in [shipment['origin_location'], shipment['destination_loc']]:
        data = fetch(viewer, 'location-history', **query, facility_id=facility)
        assert identity in {row['record_id'] for row in data['items']}
    end_window = fetch(viewer, 'location-history', **{**query, 'date': end.date().isoformat(), 'hour': end.hour})
    assert identity not in {row['record_id'] for row in end_window['items']}


@pytest.mark.parametrize('endpoint,query', [
    ('batches', {'sort': 'batch_id; DROP TABLE Batch'}),
    ('batches', {'direction': 'sideways'}),
    ('location-history', {'sort': 'missing'}),
    ('location-history', {'kind': 'invented'}),
    ('location-history', {'date': 'not-a-date'}),
    ('location-history', {'date': '2024-04-01', 'hour': 24}),
    ('location-history', {'hour': 8}),
])
def test_reject_invalid_filters(viewer, endpoint, query):
    assert viewer.get('/api/' + endpoint, query_string=query).status_code == 400


@pytest.mark.parametrize('endpoint', ['dashboard-options', 'location-history', 'batches'])
def test_browsing_requires_authentication(endpoint):
    with app.test_client() as client:
        assert client.get('/api/' + endpoint).status_code == 401
