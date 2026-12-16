"""E10 - nearest suitable facility on a breach (G1). Pre-registered in the experiment log. Writes results/E10_nearest_facility.json."""
import json, statistics, sys
from pathlib import Path
import pandas as pd
from sqlalchemy import text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.config import original_engine
from backend.extras import rank_facilities, product_kind
from experiments.common import RESULTS

with original_engine.connect() as c:
    fac = pd.read_sql(text('SELECT location_id,name,location_type,gps_lat,gps_lng FROM Facility'), c).to_dict('records')
    zones = pd.read_sql(text('SELECT zone_id,location_id,zone_label,capacity_vials,has_backup_power FROM Storage_Zone'), c).to_dict('records')
    used = {str(r.zone_id): float(r.v) for r in pd.read_sql(text('SELECT current_zone_id zone_id, SUM(quantity_current) v FROM Batch WHERE deleted_at IS NULL GROUP BY current_zone_id'), c).itertuples()}
    trips = pd.read_sql(text("""SELECT t.trip_id, t.first_true_breach_step fb, b.quantity_current q, p.temp_max_celsius tmax, f2.gps_lat dlat, f2.gps_lng dlng,
        (SELECT MIN(detected_step) FROM Threat_Event e WHERE e.trip_id=t.trip_id) first_alert
        FROM Trip t JOIN Shipment s ON s.shipment_id=t.shipment_id JOIN Batch b ON b.batch_id=s.batch_id JOIN Product p ON p.product_id=b.product_id
        JOIN Facility f2 ON f2.location_id=s.destination_loc WHERE t.first_true_breach_step IS NOT NULL"""), c)
    pts = pd.read_sql(text('SELECT trip_id,step,lat_obs,lng_obs FROM Trip_Route_Point ORDER BY trip_id,step'), c)
pts[['lat_obs', 'lng_obs']] = pts.groupby('trip_id')[['lat_obs', 'lng_obs']].ffill()
at = {k: g.set_index('step') for k, g in pts.groupby('trip_id')}
unsuitable, extra, to_dest, no_suit, reasons, kinds = 0, [], [], 0, {}, {'freezer': 0, 'cold': 0}
from backend.extras import haversine_km
n = 0
for t in trips.itertuples():
    step = int(t.first_alert) if pd.notna(t.first_alert) else int(t.fb)
    row = at[t.trip_id].loc[min(step, at[t.trip_id].index.max())]
    if pd.isna(row.lat_obs): continue
    need = product_kind(t.tmax); kinds[need] += 1; n += 1
    ranked = rank_facilities(row.lat_obs, row.lng_obs, need, t.q, fac, zones, used)
    best = next((r for r in ranked if r['suitable']), None)
    if best is None: no_suit += 1; continue
    if not ranked[0]['suitable']:
        unsuitable += 1; extra.append(best['distance_km'] - ranked[0]['distance_km'])
        w = ranked[0]['why_not'] or ''   # a facility can fail for several reasons in different zones; each reason present is counted once
        for label in ('no backup power', 'zone type is', 'not enough free space'):
            if label in w: reasons[label] = reasons.get(label, 0) + 1
    to_dest.append((best['distance_km'], haversine_km(row.lat_obs, row.lng_obs, t.dlat, t.dlng)))
q = lambda v: statistics.quantiles(v, n=4) if len(v) >= 2 else [0, 0, 0]
out = {'trips_with_true_breach': n, 'product_needs': kinds, 'no_suitable_facility_at_all': no_suit, 'nearest_any_unsuitable': unsuitable,
       'share_nearest_any_unsuitable': unsuitable / max(1, n), 'extra_km_when_unsuitable': {'median': statistics.median(extra) if extra else None, 'q1': q(extra)[0], 'q3': q(extra)[2], 'max': max(extra) if extra else None},
       'nearest_suitable_vs_destination_km': {'median_suitable': statistics.median(a for a, _ in to_dest), 'median_destination': statistics.median(b for _, b in to_dest),
                                              'share_suitable_closer_than_destination': sum(a < b for a, b in to_dest) / len(to_dest)},
       'reasons_listed_for_unsuitable_nearest_facility_(first_3_zones,_multi-count)': reasons, 'distance': 'straight line'}
(RESULTS / 'E10_nearest_facility.json').write_text(json.dumps(out, indent=2)); print(json.dumps(out, indent=2))
