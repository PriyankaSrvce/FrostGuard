"""Database connections with an allowlisted, request-scoped dataset selection."""
from contextvars import ContextVar
import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from pymongo import MongoClient
from werkzeug.local import LocalProxy

ROOT = Path(__file__).resolve().parents[1]
_active_dataset: ContextVar[str] = ContextVar('active_dataset', default='original')


def load_environment():
    """Load key=value pairs from .env into os.environ without overriding existing host env vars."""
    path = ROOT / '.env'
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip() and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ.setdefault(key, value)


load_environment()
DATASETS = {
    'original': {
        'database': os.environ.get('MYSQL_DATABASE', 'frostguard'),
        'label': 'Original V3 synthetic',
        'read_only': False,
        'replication_factor': 1,
    },
    'expanded_10x': {
        'database': os.environ.get('MYSQL_EXPANDED_DATABASE', 'frostguard_expanded_10x'),
        'label': '10× replicated demo',
        'read_only': True,
        'replication_factor': 10,
    },
}


def _mysql_connect_args():
    """Configure optional TLS/SSL arguments for managed Cloud MySQL providers (e.g., Aiven, TiDB)."""
    ca_path = os.environ.get('MYSQL_SSL_CA')
    if ca_path:
        return {'ssl': {'ca': ca_path}}
    if os.environ.get('MYSQL_SSL', '').lower() in {'1', 'true', 'yes', 'required'}:
        return {'ssl': {}}
    return {}


_mysql_host = os.environ.get('MYSQL_HOST', '127.0.0.1')
_mysql_port = int(os.environ.get('MYSQL_PORT', '3307'))
_mysql_connect = _mysql_connect_args()

DATASET_ENGINES = {
    key: create_engine(URL.create(
        'mysql+pymysql',
        username=os.environ.get('MYSQL_USER', 'frostguard') if key == 'original' else os.environ.get('MYSQL_EXPANDED_USER', 'frostguard_expanded_reader'),
        password=os.environ.get('MYSQL_PASSWORD' if key == 'original' else 'MYSQL_EXPANDED_PASSWORD'),
        host=_mysql_host, port=_mysql_port, database=spec['database'],
    ), pool_pre_ping=True, connect_args=_mysql_connect)
    for key, spec in DATASETS.items()
}
original_engine = DATASET_ENGINES['original']
mongo_client = MongoClient(os.environ.get('MONGO_URI', 'mongodb://127.0.0.1:27018'), serverSelectionTimeoutMS=3000)


def set_active_dataset(dataset_id: str):
    """Bind the selected dataset ID to the current async/thread request context."""
    return _active_dataset.set(dataset_id if dataset_id in DATASETS else 'original')


def reset_active_dataset(token):
    _active_dataset.reset(token)


def active_dataset_id():
    """CLI imports and unsigned/legacy sessions always use the original dataset."""
    selected = _active_dataset.get()
    return selected if selected in DATASETS else 'original'


def dataset_engine(dataset_id):
    return DATASET_ENGINES[dataset_id]


def dataset_mongo(dataset_id):
    return mongo_client[DATASETS[dataset_id]['database']]


# Existing queries use the selected request's database. No global connection is mutated.
engine = LocalProxy(lambda: dataset_engine(active_dataset_id()))
mongo = LocalProxy(lambda: dataset_mongo(active_dataset_id()))
