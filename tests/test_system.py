import math
import uuid
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DatabaseError
from werkzeug.security import generate_password_hash
from backend.analytics import cpis, mkt, ersl, risk_tier, propagate
from backend.app import app
from backend.config import engine

@pytest.mark.parametrize('score,tier',[(0,'compromised'),(.2499,'compromised'),(.25,'assess'),(.5,'monitor'),(.75,'intact'),(1,'intact')])
def test_tier_boundaries(score,tier):
    assert risk_tier(score) == tier

def test_reference_calculations():
    factors=('thermal','humidity','light','mechanical','age')
    result=cpis(dict(zip(factors,[.4,.1,.02,.05,.08])),dict(zip(factors,[.45,.25,.05,.1,.15])))
    assert result['score'] == pytest.approx(.777)
    assert 8.5 < mkt([5,12],[2,2]) < 12
    assert mkt([5,5],[1,3]) == pytest.approx(5)
    assert ersl('2024-08-10','2024-07-01',['medium','medium'])['ersl_days']==28

@pytest.mark.parametrize('values,durations', [([],[]),([5],[0]),([-274],[1]),([float('nan')],[1]),([5,6],[1])])
def test_mkt_rejects_invalid_input(values,durations):
    with pytest.raises(ValueError):mkt(values,durations)

def test_cycle_protection():
    result=propagate('A',[{'source':'A','target':'B'},{'source':'B','target':'A'}])
    assert [row['batch_id'] for row in result]==['A','B']

@pytest.fixture
def client():
    username='test_'+uuid.uuid4().hex
    with engine.begin() as conn:
        conn.execute(text('INSERT INTO app_users VALUES (:name,:hash,"viewer")'),{'name':username,'hash':generate_password_hash('test-password-123')})
    with app.test_client() as client:
        response=client.post('/api/login',json={'username':username,'password':'test-password-123'})
        assert response.status_code==200
        client.environ_base['HTTP_X_CSRF_TOKEN']=response.json['csrf']
        yield client
    with engine.begin() as conn:
        conn.execute(text('DELETE FROM app_users WHERE username=:name'),{'name':username})

def test_authentication():
    with app.test_client() as client:
        assert client.get('/api/batches').status_code==401
        assert client.post('/api/login',json={'username':'missing','password':'bad'}).status_code==401

def test_live_api(client):
    assert client.get('/api/health').status_code==200
    response=client.get('/api/overview')
    assert response.status_code==200
    assert response.json['counts']['batches']==500
    data=client.get('/api/batches').json
    assert len(data['items'])==25 and data['total']==500
    batch=client.get('/api/batches/'+data['items'][0]['batch_id'])
    assert batch.status_code==200 and 'readings' in batch.json
    assert client.get('/api/batches/missing').status_code==404
    assert client.get('/api/batches?page=garbage').status_code==400
    assert client.get('/api/batches?search=%27%20OR%201=1--').json['total']==0
    for resource in ('events','quarantine','audit'):
        assert client.get('/api/'+resource).status_code==200

def test_role_and_csrf(client):
    assert client.post('/api/quarantine/1',json={'status':'acknowledged','version':1}).status_code==403
    assert client.post('/api/calculate',json={'kind':'mkt','temperatures':[5,12],'durations':[2,2]},headers={'X-CSRF-Token':'bad'}).status_code==403

def test_database_cpis_parity():
    with engine.connect() as conn:
        transaction=conn.begin()
        row=conn.execute(text('SELECT * FROM CPIS_Result LIMIT 1')).mappings().one()
        weights=conn.execute(text('SELECT * FROM CPIS_Weight_Configuration WHERE weight_config_id=:id'),{'id':row['weight_config_id']}).mappings().one()
        expected=cpis({f:row[f+'_stress'] for f in ('thermal','humidity','light','mechanical','age')},{f:weights[f+'_weight'] for f in ('thermal','humidity','light','mechanical','age')})
        conn.execute(text('CALL sp_compute_cpis(:id)'),{'id':row['batch_id']})
        actual=conn.execute(text('SELECT cpis_value FROM CPIS_Result WHERE cpis_id=:id'),{'id':row['cpis_id']}).scalar()
        assert actual==pytest.approx(expected['score'],abs=1e-6)
        transaction.rollback()

def test_audit_immutable():
    with engine.connect() as conn:
        transaction=conn.begin()
        result=conn.execute(text("INSERT INTO audit_log(actor,action,detail) VALUES ('test','verification','rollback')"))
        with pytest.raises(DatabaseError):
            conn.execute(text('UPDATE audit_log SET action="changed" WHERE id=:id'),{'id':result.lastrowid})
        with pytest.raises(DatabaseError):
            conn.execute(text('DELETE FROM audit_log WHERE id=:id'),{'id':result.lastrowid})
        transaction.rollback()

def test_event_propagation(client):
    response=client.get('/api/events/1/propagation')
    assert response.status_code==200
    ids=[item['batch_id'] for item in response.json['assessments']]
    assert ids and len(ids)==len(set(ids))
    assert client.get('/api/events/missing/propagation').status_code==404

def test_malformed_requests(client):
    for value in (None,[],42,'string'):
        assert client.post('/api/calculate',json=value).status_code==400

def test_sensor_integrity():
    from datetime import datetime,timedelta
    from backend.analytics import sensor_integrity
    start=datetime(2024,1,1)
    readings=[{'temperature_c':5,'recorded_at':start+timedelta(hours=index)} for index in range(3)]
    assert sensor_integrity(readings)==['flatline','gap']

def test_ingestion_idempotency():
    from backend.config import mongo
    with app.test_client() as client:
        with client.session_transaction() as state:
            state.update(username='integration_test',role='admin',csrf='integration-token')
        key='test-'+uuid.uuid4().hex
        headers={'X-CSRF-Token':'integration-token','Idempotency-Key':key}
        batch_id='BATCH-BCG-202401-0057'
        payload={'batch_id':batch_id,'device_id':'DEV-TEL-02','recorded_at':'2024-06-30T12:00:00Z','temperature_c':9,'humidity_pct':50,'light_lux':10,'shock_g':.1}   # gateway registered at the batch's facility (B13b)
        try:
            first=client.post('/api/sensor-readings',json=payload,headers=headers)
            assert first.status_code==201
            assert first.json['excursions']==['thermal']
            with engine.connect() as conn:
                assert conn.execute(text('SELECT COUNT(*) FROM live_assessments WHERE reading_id=:id'),{'id':key}).scalar()==1
                assert conn.execute(text('SELECT COUNT(*) FROM live_risk_assessments WHERE reading_id=:id'),{'id':key}).scalar()>=1
            assert client.post('/api/sensor-readings',json=payload,headers=headers).status_code==200
            assert client.post('/api/sensor-readings',json={**payload,'temperature_c':10},headers=headers).status_code==409
            assert mongo.sensor_readings.count_documents({'_id':'live-'+key})==1
            # B13b: an unregistered device is refused and kept as evidence; a facility device elsewhere is refused too
            bad=client.post('/api/sensor-readings',json={**payload,'device_id':'ROGUE-TEST-1'},headers={**headers,'Idempotency-Key':key+'-x'})
            assert bad.status_code==403 and 'not in the device registry' in bad.json['error']
            assert client.post('/api/sensor-readings',json={**payload,'device_id':'DEV-TEL-01'},headers={**headers,'Idempotency-Key':key+'-y'}).json['error'].startswith('Device DEV-TEL-01 is registered to facility 1')
            with engine.connect() as conn:
                assert conn.execute(text("SELECT reason FROM Untrusted_Reading WHERE device_id='ROGUE-TEST-1'")).scalar()=='unregistered'
                assert conn.execute(text('SELECT COUNT(*) FROM ingestion_outbox WHERE id IN (:a,:b)'),{'a':key+'-x','b':key+'-y'}).scalar()==0
        finally:
            mongo.sensor_readings.delete_one({'_id':'live-'+key})
            with engine.begin() as conn:
                conn.execute(text("DELETE FROM Untrusted_Reading WHERE device_id IN ('ROGUE-TEST-1','DEV-TEL-01') AND actor='integration_test'"))
                conn.execute(text('DELETE FROM live_risk_assessments WHERE reading_id=:id'),{'id':key})
                conn.execute(text('DELETE FROM live_assessments WHERE reading_id=:id'),{'id':key})
                conn.execute(text('DELETE FROM ingestion_outbox WHERE id=:id'),{'id':key})


def test_stress_accumulation_bounds():
    from backend.analytics import update_stress
    previous={factor:0 for factor in ('thermal','humidity','light','mechanical','age')}
    product={'temp_min_celsius':2,'temp_max_celsius':8,'humidity_max_pct':50,'light_max_lux':50,'vibration_max_g':2,'nominal_shelf_days':730}
    reading={'temperature_c':100,'humidity_pct':100,'light_lux':10000,'shock_g':100}
    result=update_stress(previous,reading,product,1440,1000)
    assert all(0 <= value <= 1 for value in result.values())
    assert result['thermal']==1 and result['age']==1
    with pytest.raises(ValueError):update_stress(previous,reading,product,0,100)


def test_automatic_quarantine_transaction():
    from backend.app import _current_actor, evaluate_ingestion
    actor_token=_current_actor.set('integration_test')
    try:
        with engine.connect() as conn:
            transaction=conn.begin()
            try:
                batch=conn.execute(text('SELECT b.batch_id,p.* FROM Batch b JOIN Product p ON p.product_id=b.product_id LIMIT 1')).mappings().one()
                key='assessment-test-'+uuid.uuid4().hex
                document={'batch_id':batch['batch_id'],'recorded_at':'2030-01-01T12:00:00+00:00','temperature_c':1000,'humidity_pct':100,'light_lux':100000,'shock_g':1000,'duration_minutes':1440,'excursions':['thermal','humidity','light','mechanical']}
                evaluate_ingestion(conn,key,document,batch)
                assessment=conn.execute(text('SELECT * FROM live_assessments WHERE reading_id=:id'),{'id':key}).mappings().one()
                assert assessment['risk_tier']=='compromised'
                assert conn.execute(text('SELECT status FROM quarantine_orders WHERE batch_id=:id'),{'id':batch['batch_id']}).scalar() in ('pending','acknowledged')
                assert conn.execute(text('SELECT COUNT(*) FROM live_risk_assessments WHERE reading_id=:id'),{'id':key}).scalar()>=1
            finally:
                transaction.rollback()
    finally:
        _current_actor.reset(actor_token)
