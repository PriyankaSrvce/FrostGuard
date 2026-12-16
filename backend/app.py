"""Authenticated FastAPI backend with native Swagger UI (/docs) for FrostGuard."""
from contextvars import ContextVar
from datetime import datetime, timezone, timedelta
from functools import partial
import json
import logging
import math
import os
import re
import secrets
import time
from typing import Any, Literal, Optional

from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict, Field
from pymongo.errors import PyMongoError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.sessions import SessionMiddleware
import uvicorn
from werkzeug.security import check_password_hash, generate_password_hash

from backend.analytics import cpis, ersl, mkt, propagate, sensor_integrity, update_stress
from backend.devices import check_reading, record_untrusted
from backend.config import (
    DATASETS,
    active_dataset_id,
    dataset_engine,
    dataset_mongo,
    engine,
    mongo,
    original_engine,
    reset_active_dataset,
    set_active_dataset,
)

logger = logging.getLogger('frostguard.api')
MAX_CONTENT_LENGTH = 64 * 1024
_current_actor: ContextVar[str] = ContextVar('current_actor', default='system')

# Security policy, not an experimentally tuned value: NIST SP 800-63B requires failed attempts to be
# limited (at most 100 consecutive). Kept in process memory, so it resets on restart and is per worker.
LOGIN_MAX_FAILURES = int(os.environ.get('LOGIN_MAX_FAILURES', '10'))
LOGIN_WINDOW_SECONDS = int(os.environ.get('LOGIN_WINDOW_SECONDS', '900'))
_login_failures: dict[tuple[str, str], list[float]] = {}


def _recent_failures(key):
    cutoff = time.monotonic() - LOGIN_WINDOW_SECONDS
    recent = [moment for moment in _login_failures.get(key, []) if moment > cutoff]
    if recent:
        _login_failures[key] = recent
    else:
        _login_failures.pop(key, None)
    return recent


class ApiError(Exception):
    def __init__(self, status_code: int, error: str):
        self.status_code = status_code
        self.error = error


class LoginPayload(BaseModel):
    model_config = ConfigDict(extra='allow')
    username: str = ''
    email: str = ''
    password: str = ''


class RegisterPayload(BaseModel):
    model_config = ConfigDict(extra='allow')
    username: str = ''
    email: str = ''
    password: str = ''


class DatasetPayload(BaseModel):
    model_config = ConfigDict(extra='allow')
    dataset: Any = None


class QuarantineTransitionPayload(BaseModel):
    model_config = ConfigDict(extra='allow')
    status: str
    version: Optional[int] = None


class CalculatePayload(BaseModel):
    model_config = ConfigDict(extra='allow')
    kind: str


class PropagatePayload(BaseModel):
    model_config = ConfigDict(extra='allow')
    batch_id: str
    max_depth: int = 20


class SensorReadingPayload(BaseModel):
    model_config = ConfigDict(extra='allow')
    batch_id: str
    device_id: str
    recorded_at: str
    duration_minutes: float = 10
    temperature_c: float
    humidity_pct: float
    light_lux: float
    shock_g: float


TAGS_METADATA = [
    {'name': 'System', 'description': 'Health, authentication, and dataset selection'},
    {'name': 'Dashboard', 'description': 'Overview, batch inventory, and location history'},
    {'name': 'Telemetry & Events', 'description': 'Sensor readings, ingestion, and breach events'},
    {'name': 'Analytics & Lineage', 'description': 'CPIS/MKT/ERSL calculations and risk propagation'},
    {'name': 'Operations', 'description': 'Quarantine workflow and audit trail'},
]

app = FastAPI(
    title='FrostGuard Cold-Chain Intelligence API',
    version='1.0.0',
    description=(
        'Hybrid SQL–NoSQL cold-chain batch integrity, risk propagation, '
        'sensor ingestion, and quarantine management API. '
        'Sign in via **POST /api/login**, then pass the returned `csrf` token '
        'in the `X-CSRF-Token` header for `POST` endpoints.'
    ),
    openapi_tags=TAGS_METADATA,
    docs_url='/docs',
    redoc_url='/redoc',
    openapi_url='/openapi.json',
)


def rows(sql, parameters=None, connection_engine=None):
    """Execute a parameterized SQL query and return rows as a list of dicts."""
    with (connection_engine if connection_engine is not None else engine).connect() as conn:
        return [dict(row) for row in conn.execute(text(sql), parameters or {}).mappings()]


@app.exception_handler(ApiError)
async def api_error_handler(request: Request, exc: ApiError):
    return JSONResponse(status_code=exc.status_code, content={'error': exc.error})


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=400, content={'error': 'Invalid request parameters'})


@app.exception_handler(ValueError)
@app.exception_handler(KeyError)
@app.exception_handler(TypeError)
async def invalid_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=400, content={'error': f'Invalid request: {exc}'})


@app.exception_handler(SQLAlchemyError)
@app.exception_handler(PyMongoError)
async def unavailable_handler(request: Request, exc: Exception):
    logger.exception('Database operation failed')
    return JSONResponse(status_code=503, content={'error': 'Database operation failed. Please retry.'})


@app.middleware('http')
async def request_context_middleware(request: Request, call_next):
    """Bind request-scoped dataset/actor ContextVars and enforce JSON object bodies on POST."""
    session = request.session
    selected = session.get('dataset', 'original') if 'username' in session else 'original'
    dataset_token = set_active_dataset(selected)
    actor_token = _current_actor.set(session.get('username', 'system'))
    try:
        if request.method == 'POST':
            raw = await request.body()
            if len(raw) > MAX_CONTENT_LENGTH:
                return JSONResponse(status_code=413, content={'error': 'Request body too large'})
            try:
                parsed = json.loads(raw) if raw else None
            except ValueError:
                parsed = None
            if not isinstance(parsed, dict):
                return JSONResponse(status_code=400, content={'error': 'Provide a JSON object'})
        return await call_next(request)
    finally:
        _current_actor.reset(actor_token)
        reset_active_dataset(dataset_token)


_secret_key = os.environ['APP_SECRET']
_cors_env = os.environ.get('CORS_ORIGINS', '').strip()
_cors_origins = (
    [origin.strip().rstrip('/') for origin in _cors_env.split(',') if origin.strip()]
    if _cors_env
    else ['http://127.0.0.1:3000', 'http://localhost:3000']
)
_cookie_samesite = os.environ.get('SESSION_COOKIE_SAMESITE', 'lax').lower()
_cookie_secure = os.environ.get('SESSION_COOKIE_SECURE', 'false').lower() in {'1', 'true', 'yes'}

# Middleware order matters: SessionMiddleware runs before request_context_middleware,
# and CORSMiddleware is added last so it wraps all responses (including errors/preflight).
app.add_middleware(
    SessionMiddleware,
    secret_key=_secret_key,
    same_site=_cookie_samesite,
    https_only=_cookie_secure,
    session_cookie='session',
)

if _cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins,
        allow_credentials=True,
        allow_methods=['GET', 'POST', 'OPTIONS'],
        allow_headers=['Content-Type', 'X-CSRF-Token', 'X-FrostGuard-Dataset', 'Idempotency-Key'],
    )


def require_user(
    request: Request,
    x_csrf_token: Optional[str] = Header(default=None, alias='X-CSRF-Token'),
    x_frostguard_dataset: Optional[str] = Header(default=None, alias='X-FrostGuard-Dataset'),
):
    """Verify authenticated session, CSRF token on writes, tab dataset sync, and read-only guard."""
    session = request.session
    if 'username' not in session:
        raise ApiError(401, 'Sign in to continue')
    try:
        mongo_user = dataset_mongo('original').app_users.find_one({'username': session['username']}, {'_id': 0, 'role': 1})
        if mongo_user and mongo_user.get('role') and session.get('role') != mongo_user['role']:
            session['role'] = mongo_user['role']
    except PyMongoError:
        pass
    if request.method != 'GET' and not secrets.compare_digest(x_csrf_token or '', session.get('csrf', '')):
        raise ApiError(403, 'Invalid session token')
    endpoint_name = request.scope.get('endpoint').__name__ if request.scope.get('endpoint') else ''
    if (
        x_frostguard_dataset is not None
        and x_frostguard_dataset != active_dataset_id()
        and endpoint_name not in {'current_session', 'datasets', 'select_dataset', 'logout'}
    ):
        raise ApiError(409, 'The selected dataset changed in another tab. Reload the dashboard before continuing.')
    if (
        DATASETS[active_dataset_id()]['read_only']
        and request.method != 'GET'
        and endpoint_name not in {'logout', 'select_dataset', 'calculate', 'propagation', 'sim_check_load', 'sim_create', 'sim_advance', 'sim_trigger'}   # simulations write nothing
    ):
        raise ApiError(403, 'The replicated demo is read only. Switch to the original workspace to submit readings or change orders.')
    return session


@app.get('/', include_in_schema=False)
def root_redirect():
    return RedirectResponse(url='/docs')


@app.get('/api/health', tags=['System'], summary='Check MySQL and MongoDB readiness')
def health():
    rows('SELECT 1')
    mongo.command('ping')
    return {
        'status': 'ready',
        'dataset': DATASETS[active_dataset_id()]['label'],
        'dataset_id': active_dataset_id(),
        'reference_date': '2024-06-30',
    }


def _find_user(identifier: str):
    """Look up an operator account by username or email in MongoDB first, falling back to MySQL."""
    cleaned = identifier.strip()
    if not cleaned:
        return None
    try:
        mongo_user = dataset_mongo('original').app_users.find_one(
            {'$or': [{'username': cleaned}, {'email': cleaned.lower()}]},
            {'_id': 0},
        )
        if mongo_user:
            return mongo_user
    except PyMongoError:
        pass
    sql_users = rows(
        'SELECT * FROM app_users WHERE username=:name',
        {'name': cleaned},
        connection_engine=original_engine,
    )
    return sql_users[0] if sql_users else None


@app.post('/api/register', tags=['System'], summary='Create a new operator account and sign in')
def register(payload: RegisterPayload, request: Request):
    username = payload.username.strip()
    email = payload.email.strip().lower()
    password = payload.password
    if not re.fullmatch(r'[A-Za-z0-9_.-]{3,64}', username):
        raise ApiError(400, 'Username must be 3–64 characters (letters, numbers, _, ., -)')
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email) or len(email) > 254:
        raise ApiError(400, 'Provide a valid email address')
    if len(password) < 5:
        raise ApiError(400, 'Password must be at least 5 characters')
    db = dataset_mongo('original')
    if db.app_users.find_one({'$or': [{'username': username}, {'email': email}]}, {'_id': 1}):
        raise ApiError(409, 'Username or email is already registered')
    if rows('SELECT username FROM app_users WHERE username=:name', {'name': username}, connection_engine=original_engine):
        raise ApiError(409, 'Username is already registered')
    password_hash = generate_password_hash(password)
    now = datetime.now(timezone.utc)
    db.app_users.insert_one({
        'username': username,
        'email': email,
        'password_hash': password_hash,
        'role': 'viewer',
        'created_at': now,
        'last_login_at': now,
    })
    with original_engine.begin() as conn:
        conn.execute(
            text('INSERT INTO app_users(username, password_hash, role) VALUES (:u, :h, :r)'),
            {'u': username, 'h': password_hash, 'r': 'viewer'},
        )
    request.session.clear()
    request.session.update(
        username=username,
        email=email,
        role='viewer',
        csrf=secrets.token_hex(32),
        dataset='original',
    )
    return JSONResponse(status_code=201, content=dict(request.session))


@app.post('/api/login', tags=['System'], summary='Sign in with username or email and start session')
def login(payload: LoginPayload, request: Request):
    identifier = (payload.username or payload.email).strip()
    user = _find_user(identifier)
    attempt = (
        request.client.host if request.client else 'unknown',
        (user['username'] if user else identifier).lower(),
    )
    if len(_recent_failures(attempt)) >= LOGIN_MAX_FAILURES:
        raise ApiError(429, 'Too many failed sign-in attempts. Please try again later.')
    if not user or not check_password_hash(user['password_hash'], payload.password):
        _login_failures.setdefault(attempt, []).append(time.monotonic())
        try:  # best effort: the audit trail feeds backend/cyber_signals.py; never block the response
            with original_engine.begin() as conn:
                conn.execute(text("INSERT INTO audit_log(actor,action,detail) VALUES (:actor,'login_failed',:detail)"),
                             {'actor': attempt[1][:100], 'detail': 'client ' + attempt[0][:60]})
        except SQLAlchemyError:
            pass
        raise ApiError(401, 'Username/email or password is incorrect')
    _login_failures.pop(attempt, None)
    try:
        dataset_mongo('original').app_users.update_one(
            {'username': user['username']},
            {'$set': {'last_login_at': datetime.now(timezone.utc)}},
        )
    except PyMongoError:
        pass
    request.session.clear()
    request.session.update(
        username=user['username'],
        role=user['role'],
        csrf=secrets.token_hex(32),
        dataset='original',
    )
    return dict(request.session)


@app.get('/api/session', tags=['System'], summary='Get current signed-in session')
def current_session(session=Depends(require_user)):
    return {**dict(session), 'dataset': active_dataset_id()}


@app.post('/api/logout', tags=['System'], summary='Clear session')
async def logout(request: Request, session=Depends(require_user)):
    await request.json()
    session.clear()
    return {'status': 'signed_out'}


def dataset_summary(dataset_id):
    """The completion marker is written only after both expanded stores validate."""
    summary = {
        'id': dataset_id,
        **{key: value for key, value in DATASETS[dataset_id].items() if key != 'database'},
        'available': False,
        'batches': None,
        'observations': None,
    }
    try:
        with dataset_engine(dataset_id).connect() as conn:
            if dataset_id != 'original':
                completed = conn.execute(
                    text('SELECT COUNT(*) FROM expansion_runs WHERE dataset_id=:id'),
                    {'id': dataset_id},
                ).scalar()
                if not completed:
                    return summary
            summary['batches'] = conn.execute(text('SELECT COUNT(*) FROM Batch')).scalar()
        summary['observations'] = dataset_mongo(dataset_id).sensor_readings.count_documents({})
        summary['available'] = True
    except (SQLAlchemyError, PyMongoError):
        # An absent/unready copy is a disabled choice, never a fallback onto source data.
        summary['batches'] = summary['observations'] = None
    return summary


@app.get('/api/datasets', tags=['System'], summary='List available datasets and active selection')
def datasets(session=Depends(require_user)):
    return {'selected': active_dataset_id(), 'items': [dataset_summary(key) for key in DATASETS]}


@app.post('/api/dataset', tags=['System'], summary='Switch session dataset')
def select_dataset(payload: DatasetPayload, session=Depends(require_user)):
    selected = payload.dataset
    if not isinstance(selected, str) or selected not in DATASETS:
        raise ValueError('Choose a supported dataset')
    data = dataset_summary(selected)
    if not data['available']:
        raise ApiError(409, 'This dataset is not ready yet. Complete its import and verification first.')
    session['dataset'] = selected
    return {'dataset': data}


@app.get('/api/overview', tags=['Dashboard'], summary='Overview counts and integrity distribution')
def overview(session=Depends(require_user)):
    counts = rows(
        "SELECT COUNT(*) AS batches, SUM(risk_tier='intact') AS intact, "
        "SUM(risk_tier IN ('assess','compromised')) AS attention, "
        "ROUND(AVG(cpis_value),3) AS average_cpis FROM vw_batch_dashboard"
    )[0]
    return {
        'dataset_id': active_dataset_id(),
        'dataset_label': DATASETS[active_dataset_id()]['label'],
        'read_only': DATASETS[active_dataset_id()]['read_only'],
        'counts': counts,
        'tiers': rows('SELECT risk_tier,COUNT(*) AS count FROM vw_cpis GROUP BY risk_tier'),
        'facilities': rows('SELECT COUNT(*) AS count FROM Facility')[0]['count'],
        'observations': mongo.sensor_readings.estimated_document_count(),
    }


@app.get('/api/dashboard-options', tags=['Dashboard'], summary='Dropdown filter options and date bounds')
def dashboard_options(session=Depends(require_user)):
    bounds = rows('''SELECT MIN(recorded_at) AS first_at, MAX(recorded_at) AS last_at FROM (
        SELECT timestamp AS recorded_at FROM Master_Telemetry_Observation
        UNION ALL SELECT departed_at FROM Shipment
        UNION ALL SELECT arrived_at FROM Shipment
    ) dates''')[0]
    return {
        'batches': rows('SELECT batch_id,product_id,current_location FROM Batch ORDER BY batch_id'),
        'products': rows('SELECT product_id,name FROM Product ORDER BY name,product_id'),
        'facilities': rows('SELECT location_id,name FROM Facility ORDER BY name,location_id'),
        'first_date': bounds['first_at'].date().isoformat() if bounds['first_at'] else None,
        'last_date': bounds['last_at'].date().isoformat() if bounds['last_at'] else None,
        'timezone': 'UTC',
    }


def dashboard_order(allowed, default, sort, direction):
    if sort not in allowed or direction not in ('asc', 'desc'):
        raise ValueError('Unsupported sort field or direction')
    return allowed[sort] + ' ' + direction.upper()


@app.get('/api/batches', tags=['Dashboard'], summary='List batches with filters, sorting, and pagination')
def batches(
    batch_id: str = Query(default=''),
    product_id: str = Query(default=''),
    facility_id: str = Query(default=''),
    tier: str = Query(default=''),
    search: str = Query(default=''),
    sort: str = Query(default='batch_id'),
    direction: str = Query(default='asc'),
    page: str = Query(default='1'),
    session=Depends(require_user),
):
    page = min(1000000, max(1, int(page)))
    parameters = {
        'search': '%' + search[:100] + '%',
        'tier': tier,
        'batch': batch_id,
        'product': product_id,
        'facility': facility_id,
        'offset': (page - 1) * 25,
    }
    order = dashboard_order(
        {
            'batch_id': 'batch_id',
            'product': 'product_name',
            'facility': 'facility_name',
            'cpis': 'cpis_value',
            'shelf_life': 'effective_remaining_days',
            'expiry': 'expiry_date',
            'tier': 'risk_tier',
        },
        'batch_id',
        sort,
        direction,
    )
    where = ''' WHERE (batch_id LIKE :search OR product_name LIKE :search)
        AND (:tier='' OR risk_tier=:tier)
        AND (:batch='' OR batch_id=:batch)
        AND (:product='' OR product_id=:product)
        AND (:facility='' OR current_location=:facility)'''
    count = rows('SELECT COUNT(*) AS count FROM vw_batch_dashboard' + where, parameters)[0]['count']
    items = rows(
        'SELECT * FROM vw_batch_dashboard' + where + ' ORDER BY ' + order + ', batch_id ASC LIMIT 25 OFFSET :offset',
        parameters,
    )
    return {'items': items, 'total': count, 'page': page, 'page_size': 25}


@app.get('/api/location-history', tags=['Dashboard'], summary='Browse recorded observations and shipments in UTC')
def location_history(
    batch_id: str = Query(default=''),
    product_id: str = Query(default=''),
    facility_id: str = Query(default=''),
    date: str = Query(default=''),
    hour: str = Query(default=''),
    kind: str = Query(default=''),
    sort: str = Query(default='time'),
    direction: str = Query(default='asc'),
    page: str = Query(default='1'),
    session=Depends(require_user),
):
    page = min(1000000, max(1, int(page)))
    if kind not in ('', 'observation', 'shipment'):
        raise ValueError('Unsupported location evidence type')
    if hour and not date:
        raise ValueError('Choose a date for an hourly window')
    parameters = {
        'batch': batch_id,
        'product': product_id,
        'facility': facility_id,
        'kind': kind,
        'offset': (page - 1) * 25,
    }
    where = ''' WHERE (:batch='' OR h.batch_id=:batch)
        AND (:product='' OR h.product_id=:product)
        AND (:facility='' OR h.location_id=:facility OR h.destination_location_id=:facility)
        AND (:kind='' OR h.kind=:kind)'''
    if date:
        start = datetime.strptime(date, '%Y-%m-%d')
        duration = timedelta(days=1)
        if hour:
            parsed_hour = int(hour)
            if not 0 <= parsed_hour <= 23:
                raise ValueError('Hour must be between 0 and 23')
            start += timedelta(hours=parsed_hour)
            duration = timedelta(hours=1)
        parameters.update(start=start, end=start + duration)
        where += ''' AND h.occurred_at < :end AND (
            (h.kind='observation' AND h.occurred_at >= :start)
            OR (h.kind='shipment' AND h.ended_at > :start))'''
    order = dashboard_order(
        {
            'time': 'h.occurred_at',
            'batch_id': 'h.batch_id',
            'product': 'h.product_name',
            'facility': 'h.facility_name',
            'kind': 'h.kind',
        },
        'time',
        sort,
        direction,
    )
    history = '''(
        SELECT CONCAT('observation:',o.observation_id) AS record_id,
            o.batch_id,b.product_id,p.name AS product_name,'observation' AS kind,
            o.timestamp AS occurred_at,o.timestamp AS ended_at,
            o.location_id,NULL AS destination_location_id,
            f.name AS facility_name,NULL AS destination_name,o.temperature_c
        FROM Master_Telemetry_Observation o
        JOIN Batch b ON b.batch_id=o.batch_id
        JOIN Product p ON p.product_id=b.product_id
        JOIN Facility f ON f.location_id=o.location_id
        UNION ALL
        SELECT CONCAT('shipment:',s.shipment_id),s.batch_id,b.product_id,p.name,'shipment',
            s.departed_at,s.arrived_at,s.origin_location,s.destination_loc,
            origin.name,destination.name,NULL
        FROM Shipment s
        JOIN Batch b ON b.batch_id=s.batch_id
        JOIN Product p ON p.product_id=b.product_id
        JOIN Facility origin ON origin.location_id=s.origin_location
        JOIN Facility destination ON destination.location_id=s.destination_loc
    ) h'''
    count = rows('SELECT COUNT(*) AS count FROM ' + history + where, parameters)[0]['count']
    items = rows(
        'SELECT h.* FROM ' + history + where + ' ORDER BY ' + order + ',h.record_id ASC LIMIT 25 OFFSET :offset',
        parameters,
    )
    for item in items:
        item['occurred_at'] = item['occurred_at'].isoformat() + 'Z'
        item['ended_at'] = item['ended_at'].isoformat() + 'Z' if item['ended_at'] else None
    return {'items': items, 'total': count, 'page': page, 'page_size': 25, 'timezone': 'UTC'}


@app.get('/api/batches/{batch_id}', tags=['Dashboard'], summary='Get detailed batch telemetry and risk evidence')
def batch(batch_id: str, session=Depends(require_user)):
    parameters = {'id': batch_id}
    data = rows('SELECT * FROM vw_batch_dashboard WHERE batch_id=:id', parameters)
    if not data:
        raise ApiError(404, 'Batch not found')
    readings = list(mongo.sensor_readings.find({'batch_id': batch_id}, {'_id': 0}).sort('recorded_at', 1).limit(200))
    return {
        'batch': data[0],
        'stress': rows('SELECT * FROM vw_cpis WHERE batch_id=:id', parameters),
        'readings': readings,
        'risk': rows('SELECT * FROM BRPE_Result WHERE assessed_batch_id=:id ORDER BY assessed_at DESC LIMIT 100', parameters),
        'shipments': rows('SELECT * FROM Shipment WHERE batch_id=:id ORDER BY departed_at', parameters),
        'children': rows('SELECT batch_id FROM Batch WHERE parent_batch_id=:id', parameters),
        'sensor_flags': sensor_integrity(readings, expected_interval_seconds=10800),
    }


@app.get('/api/readings', tags=['Telemetry & Events'], summary='Latest 100 MongoDB sensor readings')
def recent_readings(session=Depends(require_user)):
    return {'items': list(mongo.sensor_readings.find({}, {'_id': 0}).sort('recorded_at', -1).limit(100))}


@app.get('/api/events', tags=['Telemetry & Events'], summary='Latest 200 imported sensor breach events')
def events(session=Depends(require_user)):
    return {'items': rows('SELECT * FROM Sensor_Breach_Event ORDER BY detected_at DESC LIMIT 200')}


@app.get('/api/quarantine', tags=['Operations'], summary='List quarantine orders')
def quarantine(session=Depends(require_user)):
    return {
        'items': rows(
            'SELECT q.*,p.product_name FROM quarantine_orders q '
            'JOIN vw_batch_dashboard p ON p.batch_id=q.batch_id ORDER BY q.id'
        )
    }


@app.post('/api/quarantine/{order_id}', tags=['Operations'], summary='Transition quarantine order status')
def transition(order_id: int, payload: QuarantineTransitionPayload, session=Depends(require_user)):
    target = payload.status
    role = session['role']
    if role not in ('admin', 'quality_manager', 'warehouse_officer') or (
        target in ('released', 'discarded') and role == 'warehouse_officer'
    ):
        raise ApiError(403, 'Your role cannot perform this action')
    with engine.begin() as conn:
        order = conn.execute(
            text('SELECT * FROM quarantine_orders WHERE id=:id FOR UPDATE'),
            {'id': order_id},
        ).mappings().first()
        if not order:
            raise ApiError(404, 'Order not found')
        allowed = {'pending': ['acknowledged'], 'acknowledged': ['released', 'discarded'], 'released': [], 'discarded': []}
        if target not in allowed[order['status']] or payload.version != order['version']:
            raise ApiError(409, 'Order changed or transition is invalid. Refresh and retry.')
        conn.execute(text('SET @current_user_id=:actor'), {'actor': session['username']})
        conn.execute(
            text('UPDATE quarantine_orders SET status=:status,version=version+1 WHERE id=:id'),
            {'status': target, 'id': order_id},
        )
        conn.execute(text('SET @current_user_id=NULL'))
    return {'status': target}


@app.get('/api/audit', tags=['Operations'], summary='Latest 200 append-only audit trail records')
def audit(session=Depends(require_user)):
    return {'items': rows('SELECT * FROM audit_log ORDER BY id DESC LIMIT 200')}


@app.post('/api/calculate', tags=['Analytics & Lineage'], summary='Evaluate CPIS, MKT, or ERSL formula')
async def calculate(request: Request, payload: CalculatePayload, session=Depends(require_user)):
    raw = await request.json()
    kind = payload.kind
    if kind == 'cpis':
        return cpis(raw['stresses'], raw['weights'])
    if kind == 'mkt':
        return {'mkt_celsius': mkt(raw['temperatures'], raw['durations'], raw.get('activation_energy', 83144))}
    if kind == 'ersl':
        return ersl(raw['expiry'], raw['assessed_on'], raw['severities'], raw.get('penalty_per_unit', 3))
    raise ValueError('Unknown calculation')


@app.post('/api/propagate', tags=['Analytics & Lineage'], summary='Evaluate bounded split lineage from batch_id')
def propagation(payload: PropagatePayload, session=Depends(require_user)):
    origin = payload.batch_id
    if not rows('SELECT batch_id FROM Batch WHERE batch_id=:id', {'id': origin}):
        raise ApiError(404, 'Batch not found')
    links = rows('SELECT parent_batch_id AS source,batch_id AS target FROM Batch WHERE parent_batch_id IS NOT NULL')
    return {
        'assessments': propagate(origin, links, int(payload.max_depth)),
        'basis': 'Recorded split lineage. Historical co-location requires interval evidence.',
    }


@app.post('/api/sensor-readings', tags=['Telemetry & Events'], summary='Ingest a validated sensor reading')
def ingest(
    payload: SensorReadingPayload,
    idempotency_key: str = Header(default='', alias='Idempotency-Key'),
    session=Depends(require_user),
    vehicle_id: Optional[str] = None,
):
    """vehicle_id (optional): the vehicle that sent the reading; when given, the device must be registered to it (B13b)."""
    if session['role'] not in ('admin', 'warehouse_officer'):
        raise ApiError(403, 'Your role cannot ingest readings')
    if not 1 <= len(idempotency_key) <= 100:
        raise ValueError('Provide an Idempotency-Key of 1–100 characters')
    batch_id = payload.batch_id
    values = {
        'temperature_c': float(payload.temperature_c),
        'humidity_pct': float(payload.humidity_pct),
        'light_lux': float(payload.light_lux),
        'shock_g': float(payload.shock_g),
    }
    if (
        not all(math.isfinite(value) for value in values.values())
        or values['temperature_c'] <= -273.15
        or not 0 <= values['humidity_pct'] <= 100
        or min(values['light_lux'], values['shock_g']) < 0
    ):
        raise ValueError('Sensor values are outside their supported ranges')
    recorded = datetime.fromisoformat(payload.recorded_at.replace('Z', '+00:00'))
    if recorded.tzinfo is None:
        raise ValueError('Timestamp must include a timezone')
    data = rows(
        'SELECT b.batch_id,b.current_location,b.current_zone_id,p.* FROM Batch b '
        'JOIN Product p ON p.product_id=b.product_id WHERE batch_id=:id',
        {'id': batch_id},
    )
    if not data:
        raise ApiError(404, 'Batch not found')
    batch_row = data[0]
    # B13b: only a registered, active device that belongs where the reading says it was may change a batch's assessment
    untrusted = check_reading(payload.device_id, batch_id, batch_row['current_location'], vehicle_id)
    if untrusted:
        evidence = json.dumps({**payload.model_dump(), 'idempotency_key': idempotency_key, 'vehicle_id': vehicle_id}, default=str)
        record_untrusted(session['username'], payload.device_id, untrusted[0], batch_id, vehicle_id, evidence, f'{untrusted[1]} Reading for {batch_id} refused (key {idempotency_key}).')
        raise ApiError(403, untrusted[1] + ' The reading was kept as evidence and not used.')
    document = {
        'source': 'LOCAL_INGESTION',
        'batch_id': batch_id,
        'device_id': str(payload.device_id)[:100],
        'recorded_at': recorded.astimezone(timezone.utc).isoformat(),
        **values,
        'duration_minutes': float(payload.duration_minutes),
    }
    if not 0 < document['duration_minutes'] <= 1440:
        raise ValueError('Duration must be between zero and 1440 minutes')
    document['excursions'] = [
        name
        for name, breached in {
            'thermal': not batch_row['temp_min_celsius'] <= values['temperature_c'] <= batch_row['temp_max_celsius'],
            'humidity': values['humidity_pct'] > batch_row['humidity_max_pct'],
            'light': values['light_lux'] > batch_row['light_max_lux'],
            'mechanical': values['shock_g'] > batch_row['vibration_max_g'],
        }.items()
        if breached
    ]
    encoded = json.dumps(document, sort_keys=True)
    with engine.begin() as conn:
        conn.execute(text('SELECT batch_id FROM Batch WHERE batch_id=:id FOR UPDATE'), {'id': batch_id})
        inserted = (
            conn.execute(
                text('INSERT IGNORE INTO ingestion_outbox(id,payload) VALUES (:id,:payload)'),
                {'id': idempotency_key, 'payload': encoded},
            ).rowcount
            == 1
        )
        stored = conn.execute(
            text('SELECT payload FROM ingestion_outbox WHERE id=:id FOR UPDATE'),
            {'id': idempotency_key},
        ).scalar_one()
        previous = json.loads(stored) if isinstance(stored, str) else stored
        if previous != document:
            raise ApiError(409, 'Idempotency key already belongs to another reading')
        if inserted:
            evaluate_ingestion(conn, idempotency_key, document, batch_row)
            conn.execute(
                text("INSERT INTO audit_log(actor,action,batch_id,detail) VALUES (:actor,'sensor_ingestion',:batch,:detail)"),
                {'actor': session['username'], 'batch': batch_id, 'detail': encoded},
            )
    delivered = deliver_outbox(idempotency_key)
    return JSONResponse(
        status_code=201 if inserted else 200,
        content={'id': idempotency_key, 'excursions': document['excursions'], 'status': 'stored' if delivered else 'queued'},
    )


def evaluate_ingestion(conn, reading_id, document, product):
    """Compute live stress, CPIS, MKT, ERSL, lineage risk, and quarantine triggers in one SQL transaction."""
    batch_id = document['batch_id']
    recorded = datetime.fromisoformat(document['recorded_at']).replace(tzinfo=None)
    prior = conn.execute(
        text('SELECT * FROM live_assessments WHERE batch_id=:id ORDER BY recorded_at DESC LIMIT 1'),
        {'id': batch_id},
    ).mappings().first()
    if prior and recorded <= prior['recorded_at']:
        raise ValueError('New readings must follow the last assessed timestamp for this batch')
    source = conn.execute(
        text(
            'SELECT c.*,w.thermal_weight,w.humidity_weight,w.light_weight,w.mechanical_weight,w.age_weight '
            'FROM CPIS_Result c JOIN CPIS_Weight_Configuration w ON c.weight_config_id=w.weight_config_id '
            'WHERE c.batch_id=:id'
        ),
        {'id': batch_id},
    ).mappings().one()
    batch_row = conn.execute(
        text('SELECT manufactured_date,expiry_date FROM Batch WHERE batch_id=:id'),
        {'id': batch_id},
    ).mappings().one()
    baseline = {factor: source[factor + '_stress'] for factor in ('thermal', 'humidity', 'light', 'mechanical', 'age')}
    if prior:
        baseline = json.loads(prior['stresses']) if isinstance(prior['stresses'], str) else prior['stresses']
    stresses = update_stress(
        baseline,
        document,
        product,
        document['duration_minutes'],
        (recorded.date() - batch_row['manufactured_date'].date()).days,
    )
    weights = {factor: source[factor + '_weight'] for factor in ('thermal', 'humidity', 'light', 'mechanical', 'age')}
    score = cpis(stresses, weights)
    # Each declared interval contributes its duration to the stable weighted MKT calculation.
    history = conn.execute(
        text(
            'SELECT payload FROM ingestion_outbox WHERE delivered IN (TRUE,FALSE) '
            'AND id<>:key AND JSON_UNQUOTE(JSON_EXTRACT(payload,"$.batch_id"))=:batch'
        ),
        {'key': reading_id, 'batch': batch_id},
    ).scalars().all()
    readings = [json.loads(item) if isinstance(item, str) else item for item in history] + [document]
    temperature = mkt(
        [item['temperature_c'] for item in readings],
        [item.get('duration_minutes', 10) for item in readings],
        product['mkt_activation_energy'],
    )
    penalty = sum(3 for item in readings if item.get('excursions'))
    remaining = max(0, (batch_row['expiry_date'].date() - recorded.date()).days - penalty)
    conn.execute(
        text(
            '''INSERT INTO live_assessments(reading_id,batch_id,recorded_at,duration_minutes,stresses,cpis_value,risk_tier,ersl_days,mkt_celsius,excursion_flags,formula_version,weight_config_id)
            VALUES (:reading,:batch,:recorded,:duration,:stresses,:score,:tier,:ersl,:mkt,:flags,'EXPOSURE-24H-PROTOTYPE-1',:config)'''
        ),
        {
            'reading': reading_id,
            'batch': batch_id,
            'recorded': recorded,
            'duration': document['duration_minutes'],
            'stresses': json.dumps(stresses),
            'score': score['score'],
            'tier': score['tier'],
            'ersl': remaining,
            'mkt': temperature,
            'flags': json.dumps(document['excursions']),
            'config': source['weight_config_id'],
        },
    )
    if document['excursions']:
        edges = [
            dict(row)
            for row in conn.execute(
                text('SELECT parent_batch_id AS source,batch_id AS target FROM Batch WHERE parent_batch_id IS NOT NULL')
            ).mappings()
        ]
        for affected in propagate(batch_id, edges):
            conn.execute(
                text('INSERT INTO live_risk_assessments VALUES (:reading,:batch,:depth,:relation)'),
                {
                    'reading': reading_id,
                    'batch': affected['batch_id'],
                    'depth': affected['depth'],
                    'relation': 'direct' if affected['depth'] == 0 else 'split_child',
                },
            )
    if score['tier'] in ('assess', 'compromised'):
        conn.execute(text('SET @current_user_id=:actor'), {'actor': _current_actor.get()})
        try:
            conn.execute(
                text(
                    '''INSERT INTO quarantine_orders(batch_id,reason) VALUES (:batch,:reason)
                    ON DUPLICATE KEY UPDATE version=version+IF(status IN ('released','discarded'),1,0),
                    status=IF(status IN ('released','discarded'),'pending',status),reason=VALUES(reason)'''
                ),
                {'batch': batch_id, 'reason': 'Live prototype assessment ' + score['tier']},
            )
        finally:
            conn.execute(text('SET @current_user_id=NULL'))


@app.get('/api/live-assessments', tags=['Telemetry & Events'], summary='Latest 100 persisted live assessments')
def live_assessments(session=Depends(require_user)):
    return {'items': rows('SELECT * FROM live_assessments ORDER BY recorded_at DESC LIMIT 100')}


def deliver_outbox(key):
    """Idempotently upsert a committed SQL outbox reading into MongoDB and mark it delivered."""
    records = rows('SELECT payload FROM ingestion_outbox WHERE id=:id', {'id': key})
    document = records[0]['payload']
    if isinstance(document, str):
        document = json.loads(document)
    document['recorded_at'] = datetime.fromisoformat(document['recorded_at'])
    try:
        mongo.sensor_readings.update_one({'_id': 'live-' + key}, {'$setOnInsert': document}, upsert=True)
    except PyMongoError:
        return False
    with engine.begin() as conn:
        conn.execute(text('UPDATE ingestion_outbox SET delivered=TRUE WHERE id=:id'), {'id': key})
    return True


@app.post('/api/retry-ingestion', tags=['Telemetry & Events'], summary='Retry queued MongoDB writes (admin only)')
async def retry_ingestion(request: Request, session=Depends(require_user)):
    await request.json()
    if session['role'] != 'admin':
        raise ApiError(403, 'Administrator role required')
    pending = rows('SELECT id FROM ingestion_outbox WHERE delivered=FALSE LIMIT 100')
    return {'delivered': sum(deliver_outbox(item['id']) for item in pending), 'attempted': len(pending)}


@app.get('/api/events/{event_id}/propagation', tags=['Analytics & Lineage'], summary='Evaluate exposure graph for an event')
def event_propagation(event_id: str, session=Depends(require_user)):
    event = rows('SELECT * FROM Sensor_Breach_Event WHERE event_id=:id', {'id': event_id})
    if not event:
        raise ApiError(404, 'Event not found')
    # The supplied occupancy intervals are synthetic evidence, explicitly retained as such.
    links = rows(
        '''SELECT origin.batch_id AS source, assessed.batch_id AS target
        FROM BRPE_Synthetic_Evidence origin
        JOIN BRPE_Synthetic_Evidence assessed ON assessed.assessment_id=origin.assessment_id
        JOIN BRPE_Result result ON result.assessment_id=origin.assessment_id
        JOIN Sensor_Breach_Event event ON event.event_id=result.source_event_id
        WHERE event.event_id=:id AND origin.batch_role='origin' AND assessed.batch_role='assessed'
        AND origin.facility_id=assessed.facility_id AND origin.storage_zone_id=assessed.storage_zone_id
        AND GREATEST(origin.occupancy_start,assessed.occupancy_start,event.detected_at)
          < LEAST(origin.occupancy_end,assessed.occupancy_end,event.resolved_at)''',
        {'id': event_id},
    )
    links += rows('SELECT parent_batch_id AS source,batch_id AS target FROM Batch WHERE parent_batch_id IS NOT NULL')
    roots = rows(
        "SELECT DISTINCT origin_batch_id FROM BRPE_Result WHERE source_event_id=:id AND propagation_status='DIRECT_EXPOSURE'",
        {'id': event_id},
    )
    downstream = rows(
        '''SELECT DISTINCT shipment.batch_id AS origin_batch_id FROM Shipment shipment
        JOIN Sensor_Breach_Event event ON event.event_id=:id
        WHERE shipment.origin_location=event.location_id AND shipment.origin_zone_id=event.zone_id
        AND shipment.departed_at BETWEEN event.detected_at AND event.resolved_at''',
        {'id': event_id},
    )
    roots += downstream
    assessed = {}
    for root in roots:
        for item in propagate(root['origin_batch_id'], links):
            previous = assessed.get(item['batch_id'])
            if previous is None or item['depth'] < previous['depth']:
                assessed[item['batch_id']] = item
    scores = {row['batch_id']: row['cpis_value'] for row in rows('SELECT batch_id,cpis_value FROM CPIS_Result')}
    for item in assessed.values():
        score = scores.get(item['batch_id'])
        item['cpis_at_assessment'] = score
        item['risk_tier'] = (
            'unknown' if score is None else 'confirmed' if score < 0.25 else 'probable' if score < 0.5 else 'possible' if score < 0.75 else 'none'
        )
    return {
        'event': event[0],
        'assessments': list(assessed.values()),
        'evidence': 'V3 synthetic direct-exposure roots, overlapping occupancy evidence, departures from the breach zone during its window, and recorded split lineage',
    }


from backend.operations import build_router  # noqa: E402  (needs require_user and ingest defined above)
app.include_router(build_router(require_user, rows, ApiError, ingest, SensorReadingPayload))
from backend.devices import build_devices_router  # noqa: E402
app.include_router(build_devices_router(require_user, rows, ApiError))
from backend.extras import build_extras_router  # noqa: E402
app.include_router(build_extras_router(require_user, rows, ApiError, ingest, SensorReadingPayload))
from backend.simulation import build_sim_router  # noqa: E402
app.include_router(build_sim_router(require_user, rows, ApiError))


if __name__ == '__main__':
    uvicorn.run(
        app,
        host=os.environ.get('HOST', '127.0.0.1'),
        port=int(os.environ.get('PORT', '5050')),
    )
