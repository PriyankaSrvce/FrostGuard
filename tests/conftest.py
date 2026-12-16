"""Pytest helpers for testing the FastAPI application."""
from base64 import b64encode
from contextlib import contextmanager
import json
import os
from fastapi.testclient import TestClient
from itsdangerous import TimestampSigner
from backend.app import app


class CompatResponse:
    def __init__(self, response):
        self._response = response
        self.status_code = response.status_code
        self.headers = response.headers

    @property
    def json(self):
        return self._response.json()

    @property
    def text(self):
        return self._response.text


class CompatTestClient:
    def __init__(self, fastapi_app):
        self._client = TestClient(fastapi_app)
        self.environ_base = {}
        self._session_data = {}

    def __enter__(self):
        self._client.__enter__()
        return self

    def __exit__(self, *args):
        return self._client.__exit__(*args)

    @contextmanager
    def session_transaction(self):
        state = dict(self._session_data)
        yield state
        self._session_data = state
        payload = b64encode(json.dumps(state).encode('utf-8'))
        signed = TimestampSigner(os.environ['APP_SECRET']).sign(payload).decode('utf-8')
        self._client.cookies.set('session', signed)

    def _headers(self, extra):
        headers = {}
        if 'HTTP_X_CSRF_TOKEN' in self.environ_base:
            headers['X-CSRF-Token'] = self.environ_base['HTTP_X_CSRF_TOKEN']
        if extra:
            headers.update(extra)
        return headers

    def get(self, path, query_string=None, headers=None, **kwargs):
        return CompatResponse(
            self._client.get(path, params=query_string, headers=self._headers(headers), **kwargs)
        )

    def post(self, path, json=None, headers=None, **kwargs):
        return CompatResponse(
            self._client.post(path, json=json, headers=self._headers(headers), **kwargs)
        )


app.test_client = lambda: CompatTestClient(app)
