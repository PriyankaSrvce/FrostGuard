"""Seal the sensor records of every trip into hash chains (Phase 5, G3). Idempotent: trips already sealed are skipped; use --rebuild to reseal all.
Prints the number of chains and the combined head hash; keep that value outside the database (for example on the incident report) so a removed tail can be detected."""
import hashlib, os, sys
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.config import engine as app_engine
from backend.extras import build_chain

root = create_engine(app_engine.url.set(username='root', password=os.environ['MYSQL_ROOT_PASSWORD']))
COLS = 'trip_id,step,recorded_at,lat_obs,lng_obs,temp_obs_c,humidity_obs_pct,light_obs_lux,shock_obs_g,moving'
with root.begin() as conn:
    if '--rebuild' in sys.argv:
        conn.execute(text("DELETE FROM Record_Chain WHERE chain_id LIKE 'trip:%'"))
    done = {r[0] for r in conn.execute(text("SELECT DISTINCT chain_id FROM Record_Chain WHERE chain_id LIKE 'trip:%'"))}
    pts = pd.read_sql(text(f'SELECT {COLS} FROM Trip_Route_Point ORDER BY trip_id, step'), conn)
    heads, new = [], 0
    for trip_id, g in pts.groupby('trip_id'):
        recs = [{k: (None if pd.isna(v) else v) for k, v in r.items()} for r in g.to_dict('records')]
        for r in recs:
            r['recorded_at'] = str(r['recorded_at']); r['step'] = int(r['step']); r['moving'] = int(r['moving'])
        if f'trip:{trip_id}' not in done:
            hashes = build_chain(recs)
            conn.execute(text('INSERT INTO Record_Chain(chain_id,seq,record_key,entry_hash) VALUES (:c,:s,:k,:h)'),
                         [{'c': f'trip:{trip_id}', 's': i, 'k': str(r['step']), 'h': h} for i, (r, h) in enumerate(zip(recs, hashes))])
            new += 1
    heads = [r[0] for r in conn.execute(text("SELECT entry_hash FROM Record_Chain c WHERE chain_id LIKE 'trip:%' AND seq=(SELECT MAX(seq) FROM Record_Chain d WHERE d.chain_id=c.chain_id) ORDER BY chain_id"))]
print(f'Sealed {new} new trip chains; {len(heads)} in total. Combined head: {hashlib.sha256("".join(heads).encode()).hexdigest()}')
