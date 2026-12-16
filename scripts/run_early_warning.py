"""Run the early-warning rules over every stored trip and write Threat_Event and Incident_Report rows (idempotent: replaces earlier rule-based rows).
Uses only Trip_Route_Point (observed data), never Trip_Ground_Truth. High-value products use the strict profile.  Needs the same environment as the app."""
import json, os, sys
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT, engine as app_engine
from backend.early_warning import TripMonitor, load_limits, threat_score, incident_summary, RULES, Alert, ACTION, SEVERITY, POLICY_PRECISION
from backend.devices import DeviceRegistry
from ml.runtime import Models, build_trip, MODELS, FORECAST_MESSAGE

try:
    ML = Models() if (MODELS / 'model_card.json').exists() else None
except Exception as exc:   # models are optional; the rules always run
    print('Learned models not loaded:', exc); ML = None
L = load_limits(); engine = create_engine(app_engine.url.set(username='root', password=os.environ['MYSQL_ROOT_PASSWORD']))
with engine.begin() as conn:
    trips = pd.read_sql(text("""SELECT t.trip_id, s.batch_id, s.vehicle_id, s.origin_location o, s.destination_loc d, b.product_id, p.name product_name, (h.product_id IS NOT NULL) hv,
        p.temp_min_celsius, p.temp_max_celsius, p.light_max_lux, p.vibration_max_g, v.insulation_rating, v.refrigeration_type, f1.gps_lat olat, f1.gps_lng olng, f2.gps_lat dlat, f2.gps_lng dlng
        FROM Trip t JOIN Shipment s ON s.shipment_id=t.shipment_id JOIN Batch b ON b.batch_id=s.batch_id JOIN Product p ON p.product_id=b.product_id
        LEFT JOIN High_Value_Product h ON h.product_id=p.product_id JOIN Vehicle v ON v.vehicle_id=s.vehicle_id JOIN Facility f1 ON f1.location_id=s.origin_location JOIN Facility f2 ON f2.location_id=s.destination_loc ORDER BY t.trip_id"""), conn)
    # B13b: device ids and the registry exist once scripts/install_devices.py has run; without them the device check is skipped
    devices = conn.execute(text("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='Trip_Route_Point' AND column_name='device_id'")).scalar()
    registry = DeviceRegistry([dict(r) for r in conn.execute(text('SELECT device_id, owner_kind, location_id, vehicle_id, status FROM Device_Registry')).mappings()]) if devices else None
    pts = pd.read_sql(text('SELECT trip_id,step,recorded_at,lat_obs,lng_obs,temp_obs_c,humidity_obs_pct,light_obs_lux,shock_obs_g,moving' + (',device_id' if devices else '') + ' FROM Trip_Route_Point ORDER BY trip_id,step'), conn)
    conn.execute(text("UPDATE Threat_Event SET incident_id=NULL")); conn.execute(text('DELETE FROM Incident_Report')); conn.execute(text("DELETE FROM Threat_Event WHERE detector LIKE 'rule:%' OR detector LIKE 'model:%' OR detector LIKE 'registry:%'"))
    groups = dict(tuple(pts.groupby('trip_id'))); made = {'events': 0, 'incidents': 0}
    for t in trips.itertuples():
        profile = 'strict' if t.hv else 'standard'; lim = L['profiles'][profile]; prec = L['precision'][profile]
        check = (lambda d, v=t.vehicle_id: registry.check(d, vehicle_id=v)) if registry else None
        mon = TripMonitor((t.olat, t.olng), (t.dlat, t.dlng), {'temp_min_celsius': t.temp_min_celsius, 'temp_max_celsius': t.temp_max_celsius, 'light_max_lux': t.light_max_lux, 'vibration_max_g': t.vibration_max_g}, lim, device_check=check)
        for x in groups[t.trip_id].itertuples():
            mon.update(int(x.step), x.recorded_at, {'lat': x.lat_obs, 'lng': x.lng_obs, 'temp': x.temp_obs_c, 'humidity': x.humidity_obs_pct, 'light': x.light_obs_lux, 'shock': x.shock_obs_g, 'moving': x.moving,
                                                    'device': getattr(x, 'device_id', None)})
        extra = []; forecast = None
        if ML is not None:
            trip = build_trip({'trip_id': t.trip_id, 'temp_min_celsius': t.temp_min_celsius, 'temp_max_celsius': t.temp_max_celsius, 'light_max_lux': t.light_max_lux, 'vibration_max_g': t.vibration_max_g,
                               'insulation_high': t.insulation_rating == 'high', 'passive': t.refrigeration_type == 'passive', 'olat': t.olat, 'olng': t.olng, 'dlat': t.dlat, 'dlng': t.dlng}, groups[t.trip_id])
            breach = next((a.step for a in mon.alerts if a.rule == 'temperature_out_of_range'), None)
            hit = ML.first_forecast_alert(trip, breach)
            if hit:
                step, p, c = hit
                forecast = Alert(step, 'breach_forecast', SEVERITY['breach_forecast'], p, c, FORECAST_MESSAGE.format(p=p, c=c), ACTION['breach_forecast'], str(groups[t.trip_id].recorded_at.iloc[step]))
                mon.alerts.append(forecast)
            if mon.alerts:
                kind, conf = ML.classify(trip)
                extra.append(f"Model estimate of the threat type: {kind} (confidence {conf:.0%}); learned models are advisory and never replace the rule checks.")
        if not mon.alerts:
            continue
        fired, rows = [], []
        for a in mon.alerts:
            if (a.rule in prec or a.rule in POLICY_PRECISION) and a.rule != 'impact': fired.append(a.rule)
            rows.append((a, threat_score(fired, prec)))
        final = threat_score(fired, prec); level = 'alert' if final >= lim['alert_score'] else ('watch' if fired else 'info')
        incident_id = None
        if fired or any(a.rule in ('temperature_out_of_range', 'breach_forecast') for a in mon.alerts):
            summary = incident_summary({'trip_id': t.trip_id, 'batch_id': t.batch_id}, t.product_name, bool(t.hv), [a for a, _ in rows], final, level, extra)
            incident_id = conn.execute(text("INSERT INTO Incident_Report(trip_id,batch_id,opened_at,status,summary) VALUES (:t,:b,:o,'open',:s)"),
                                       {'t': t.trip_id, 'b': t.batch_id, 'o': min(a.recorded_at for a, _ in rows)[:19], 's': summary}).lastrowid
            made['incidents'] += 1
        for a, sc in rows:
            conn.execute(text("""INSERT INTO Threat_Event(trip_id,batch_id,incident_id,event_type,severity,detected_step,detected_at,score,reason,detector)
                VALUES (:t,:b,:i,:e,:sev,:st,:at,:sc,:r,:d)"""), {'t': t.trip_id, 'b': t.batch_id, 'i': incident_id, 'e': a.rule, 'sev': a.severity, 'st': a.step, 'at': a.recorded_at[:19], 'sc': a.value if a.rule == 'breach_forecast' else sc, 'r': a.reason, 'd': 'model:E3:gb' if a.rule == 'breach_forecast' else ('registry:E15' if a.rule == 'unknown_device' else f'rule:E6:{profile}')})
            made['events'] += 1
print('Early warning written:', made)
