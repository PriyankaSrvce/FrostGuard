"""Device registry and the unknown-device check (plan item B13b).

A reading is UNTRUSTED when the device that sent it is not registered, is registered but not active, or belongs to someone else
(another vehicle, or a facility other than the one the batch is at). The check is exact: there is no limit to tune, and its only
errors are registry errors (a device replaced without updating the registry), which simulated data cannot measure (experiment E15).
Untrusted readings are kept as evidence (Untrusted_Reading, audit_log) and never feed integrity scores, shelf life or the rules.
A device that copies a registered device's own id is not visible to any registry; that needs per-device keys and signed readings."""
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import text

from backend.config import original_engine
from synthetic.devices import vehicle_logger_id

REASONS = {
    'unregistered': 'Device {d} is not in the device registry.',
    'inactive': 'Device {d} is registered but marked {status}.',
    'other_vehicle': 'Device {d} is registered to vehicle {owner}, not to {expected}.',
    'other_facility': 'Device {d} is registered to {owner}, not to {expected}.',
}


class DeviceRegistry:
    """In-memory view of Device_Registry rows: {device_id, owner_kind, location_id, vehicle_id, status}."""

    def __init__(self, records):
        self.by_id = {str(r['device_id']): dict(r) for r in records}

    @classmethod
    def load(cls, q):
        return cls(q('SELECT device_id, owner_kind, location_id, vehicle_id, status FROM Device_Registry'))

    @classmethod
    def for_vehicles(cls, vehicle_ids):
        """Registry holding one active logger per given vehicle (used without a database: tests and experiments)."""
        return cls([{'device_id': vehicle_logger_id(v), 'owner_kind': 'vehicle', 'location_id': None, 'vehicle_id': str(v), 'status': 'active'} for v in vehicle_ids])

    def logger_of(self, vehicle_id):
        return next((d for d, r in sorted(self.by_id.items()) if r['owner_kind'] == 'vehicle' and str(r['vehicle_id']) == str(vehicle_id) and r['status'] == 'active'), None)

    def other_vehicle_logger(self, vehicle_id):
        """An active logger registered to a different vehicle: what a copied id from another vehicle looks like (E15 variant O)."""
        return next((d for d, r in sorted(self.by_id.items()) if r['owner_kind'] == 'vehicle' and str(r['vehicle_id']) != str(vehicle_id) and r['status'] == 'active'), None)

    def check(self, device_id, vehicle_id=None, location_id=None, carriers=None):
        """Return None when the reading can be trusted, else (reason, text).
        vehicle_id: the reading is claimed to come from this vehicle (trips, offline sync).
        location_id: the batch is at this facility (direct ingestion); carriers: vehicles that have carried the batch (a vehicle logger must be one of them)."""
        d = str(device_id); r = self.by_id.get(d)
        if r is None:
            return 'unregistered', REASONS['unregistered'].format(d=d)
        if r['status'] != 'active':
            return 'inactive', REASONS['inactive'].format(d=d, status=r['status'])
        owner = f"vehicle {r['vehicle_id']}" if r['owner_kind'] == 'vehicle' else f"facility {r['location_id']}"
        if vehicle_id is not None:
            if r['owner_kind'] != 'vehicle':
                return 'other_facility', REASONS['other_facility'].format(d=d, owner=owner, expected=f'vehicle {vehicle_id}')
            if str(r['vehicle_id']) != str(vehicle_id):
                return 'other_vehicle', REASONS['other_vehicle'].format(d=d, owner=r['vehicle_id'], expected=vehicle_id)
            return None
        if r['owner_kind'] == 'facility' and location_id is not None and str(r['location_id']) != str(location_id):
            return 'other_facility', REASONS['other_facility'].format(d=d, owner=owner, expected=f'facility {location_id} where the batch is')
        if r['owner_kind'] == 'vehicle' and carriers is not None and str(r['vehicle_id']) not in {str(c) for c in carriers}:
            return 'other_vehicle', REASONS['other_vehicle'].format(d=d, owner=r['vehicle_id'], expected='a vehicle that has carried this batch')
        return None


def check_reading(device_id, batch_id, location_id, vehicle_id=None):
    """Database form of DeviceRegistry.check for one reading (ingestion, CSV upload, offline sync). Reads only the rows it needs."""
    with original_engine.connect() as conn:
        r = conn.execute(text('SELECT device_id, owner_kind, location_id, vehicle_id, status FROM Device_Registry WHERE device_id=:d'), {'d': str(device_id)}).mappings().first()
        carriers = None
        if r is not None and r['owner_kind'] == 'vehicle' and vehicle_id is None:
            carriers = conn.execute(text('SELECT DISTINCT vehicle_id FROM Shipment WHERE batch_id=:b'), {'b': batch_id}).scalars().all()
    return DeviceRegistry([r] if r else []).check(device_id, vehicle_id=vehicle_id, location_id=location_id, carriers=carriers)


def record_untrusted(actor, device_id, reason, batch_id, vehicle_id, payload_json, detail):
    """Keep the refused reading as evidence and write it to the audit trail, in one transaction."""
    with original_engine.begin() as conn:
        conn.execute(text('INSERT INTO Untrusted_Reading(device_id,reason,batch_id,vehicle_id,actor,payload) VALUES (:d,:r,:b,:v,:a,:p)'),
                     {'d': str(device_id)[:100], 'r': reason, 'b': batch_id, 'v': vehicle_id, 'a': actor, 'p': payload_json})
        conn.execute(text("INSERT INTO audit_log(actor,action,batch_id,detail) VALUES (:a,'untrusted_device',:b,:t)"), {'a': actor, 'b': batch_id, 't': detail[:1000]})


# ---------------------------------------------------------------- API
class DevicePayload(BaseModel):
    device_id: str
    device_type: str = 'vehicle_logger'
    owner_kind: str
    location_id: Optional[str] = None
    vehicle_id: Optional[str] = None


class DeviceStatusPayload(BaseModel):
    status: str


def build_devices_router(require_user, rows, ApiError):
    router = APIRouter(prefix='/api')
    q = lambda sql, p=None: rows(sql, p, connection_engine=original_engine)

    def audit(actor, action, detail):
        with original_engine.begin() as conn:
            conn.execute(text('INSERT INTO audit_log(actor,action,detail) VALUES (:a,:b,:d)'), {'a': actor, 'b': action, 'd': detail[:1000]})

    @router.get('/devices', tags=['Devices'], summary='Registered devices with their owner and status (B13b)')
    def list_devices(owner_kind: Optional[str] = Query(None, pattern='^(facility|vehicle)$'), status: Optional[str] = Query(None, pattern='^(active|retired|lost)$'),
                     session=Depends(require_user)):
        sql = 'SELECT * FROM v_device_registry WHERE 1=1' + (' AND owner_kind=:k' if owner_kind else '') + (' AND status=:s' if status else '') + ' ORDER BY owner_kind, device_id'
        items = q(sql, {'k': owner_kind, 's': status})
        return {'items': items, 'count': len(items)}

    @router.post('/devices', tags=['Devices'], summary='Register a device to a facility or a vehicle (admin)')
    def register_device(payload: DevicePayload, session=Depends(require_user)):
        if session['role'] != 'admin': raise ApiError(403, 'Only an admin can register devices')
        d = payload.device_id.strip()
        if not 3 <= len(d) <= 100: raise ApiError(400, 'Device id must be 3-100 characters')
        if payload.owner_kind == 'vehicle':
            if not payload.vehicle_id or payload.location_id or not q('SELECT 1 FROM Vehicle WHERE vehicle_id=:v', {'v': payload.vehicle_id}): raise ApiError(400, 'Give an existing vehicle_id (and no location_id)')
        elif payload.owner_kind == 'facility':
            if not payload.location_id or payload.vehicle_id or not q('SELECT 1 FROM Facility WHERE location_id=:l', {'l': payload.location_id}): raise ApiError(400, 'Give an existing location_id (and no vehicle_id)')
        else:
            raise ApiError(400, "owner_kind must be 'facility' or 'vehicle'")
        if q('SELECT 1 FROM Device_Registry WHERE device_id=:d', {'d': d}): raise ApiError(409, 'Device is already registered; change its status instead')
        with original_engine.begin() as conn:
            conn.execute(text('INSERT IGNORE INTO Equipment(device_id,device_type) VALUES (:d,:t)'), {'d': d, 't': payload.device_type[:255]})
            conn.execute(text('INSERT INTO Device_Registry(device_id,owner_kind,location_id,vehicle_id,basis) VALUES (:d,:k,:l,:v,:b)'),
                         {'d': d, 'k': payload.owner_kind, 'l': payload.location_id, 'v': payload.vehicle_id, 'b': f"registered by {session['username']}"})
        audit(session['username'], 'device_registered', f"{d} -> {payload.owner_kind} {payload.vehicle_id or payload.location_id}")
        return q('SELECT * FROM v_device_registry WHERE device_id=:d', {'d': d})[0]

    @router.post('/devices/{device_id}/status', tags=['Devices'], summary='Mark a device active, retired or lost (admin)')
    def device_status(device_id: str, payload: DeviceStatusPayload, session=Depends(require_user)):
        if session['role'] != 'admin': raise ApiError(403, 'Only an admin can change device status')
        if payload.status not in ('active', 'retired', 'lost'): raise ApiError(400, "status must be 'active', 'retired' or 'lost'")
        old = q('SELECT status FROM Device_Registry WHERE device_id=:d', {'d': device_id})
        if not old: raise ApiError(404, 'Device not registered')
        with original_engine.begin() as conn:
            conn.execute(text('UPDATE Device_Registry SET status=:s, status_changed_at=NOW() WHERE device_id=:d'), {'s': payload.status, 'd': device_id})
        audit(session['username'], 'device_status', f"{device_id}: {old[0]['status']} -> {payload.status}")
        return q('SELECT * FROM v_device_registry WHERE device_id=:d', {'d': device_id})[0]

    @router.get('/devices/untrusted', tags=['Devices'], summary='Readings refused because of their device (kept as evidence)')
    def untrusted(limit: int = Query(50, ge=1, le=200), session=Depends(require_user)):
        items = q('SELECT id,received_at,device_id,reason,batch_id,vehicle_id,actor FROM Untrusted_Reading ORDER BY id DESC LIMIT :n', {'n': limit})
        by_reason = {r['reason']: int(r['n']) for r in q('SELECT reason, COUNT(*) n FROM Untrusted_Reading GROUP BY reason')}
        return {'items': items, 'by_reason': by_reason}

    return router
