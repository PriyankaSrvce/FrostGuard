"""Sign-up role and failed-login limit."""
import importlib
import uuid

from sqlalchemy import text
from werkzeug.security import generate_password_hash

from backend.config import original_engine, dataset_mongo

module = importlib.import_module('backend.app')
app = module.app


def test_new_accounts_are_viewers():
    name = 'test_' + uuid.uuid4().hex[:20]
    try:
        with app.test_client() as client:
            response = client.post('/api/register', json={'username': name, 'email': name + '@example.test', 'password': 'test-password'})
            assert response.status_code == 201
            assert response.json['role'] == 'viewer'
    finally:
        dataset_mongo('original').app_users.delete_one({'username': name})
        with original_engine.begin() as conn:
            conn.execute(text('DELETE FROM app_users WHERE username=:name'), {'name': name})


def test_repeated_failed_logins_are_blocked(monkeypatch):
    user = {'username': 'limit_check', 'role': 'viewer', 'password_hash': generate_password_hash('right-password')}
    monkeypatch.setattr(module, '_find_user', lambda identifier: user)
    monkeypatch.setattr(module, 'LOGIN_MAX_FAILURES', 3)
    monkeypatch.setattr(module, '_login_failures', {})
    with app.test_client() as client:
        wrong = {'username': 'limit_check', 'password': 'wrong'}
        assert [client.post('/api/login', json=wrong).status_code for _ in range(4)] == [401, 401, 401, 429]
        right = {'username': 'limit_check', 'password': 'right-password'}
        assert client.post('/api/login', json=right).status_code == 429
        monkeypatch.setattr(module, 'LOGIN_WINDOW_SECONDS', 0)
        assert client.post('/api/login', json=right).status_code == 200
