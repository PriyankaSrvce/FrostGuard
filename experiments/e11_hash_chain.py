"""E11 - hash-chained records detect tampering (G3). Pre-registered in the experiment log. Writes results/E11_hash_chain.json."""
import copy, json, random, sys, time
from pathlib import Path
import pandas as pd
from sqlalchemy import text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.config import original_engine
from backend.extras import build_chain, verify_chain, canonical
from experiments.common import RESULTS

with original_engine.connect() as c:
    pts = pd.read_sql(text('SELECT trip_id,step,recorded_at,lat_obs,lng_obs,temp_obs_c,humidity_obs_pct,light_obs_lux,shock_obs_g,moving FROM Trip_Route_Point ORDER BY trip_id,step'), c)
    audit = pd.read_sql(text('SELECT id,actor,action,batch_id,detail,created_at FROM audit_log ORDER BY id'), c)
def to_recs(df):
    out = []
    for r in df.to_dict('records'):
        out.append({k: (None if pd.isna(v) else (v.item() if hasattr(v, 'item') else v)) for k, v in r.items()} | {k: str(r[k]) for k in ('recorded_at', 'created_at') if k in r})
    return out
groups = {k: to_recs(g) for k, g in pts.groupby('trip_id')}; groups['audit_log'] = to_recs(audit)
t0 = time.perf_counter(); chains = {k: build_chain(v) for k, v in groups.items()}; build_s = time.perf_counter() - t0
total = sum(len(v) for k, v in groups.items() if k != 'audit_log')
rng = random.Random(20261215); keys = [k for k, v in groups.items() if len(v) >= 5]
def tamper(kind, recs, hashes):
    recs = copy.deepcopy(recs); h = list(hashes); i = rng.randrange(1, len(recs) - 1)
    if kind == 'edit_value':
        f = next(k for k in ('temp_obs_c', 'detail') if k in recs[i]); v = recs[i][f]; recs[i][f] = (v + 0.1) if isinstance(v, (int, float)) and v is not None else str(v) + ' '
    elif kind == 'delete_middle': del recs[i]
    elif kind == 'insert': recs.insert(i, copy.deepcopy(recs[i]))
    elif kind == 'swap_adjacent': recs[i], recs[i + 1] = recs[i + 1], recs[i]
    elif kind == 'truncate_tail': recs = recs[:-rng.randint(1, 3)]; h = h[:]  # stored hashes kept, as if only the data rows were removed
    elif kind == 'truncate_tail_and_hashes': k = rng.randint(1, 3); recs = recs[:-k]; h = h[:-k]
    return recs, h
res = {}
for kind in ('edit_value', 'delete_middle', 'insert', 'swap_adjacent', 'truncate_tail', 'truncate_tail_and_hashes'):
    hit_plain = hit_head = trials = 0
    for _ in range(1000):
        k = rng.choice(keys); recs, h = tamper(kind, groups[k], chains[k]); trials += 1
        hit_plain += not verify_chain(recs, h)['ok']
        hit_head += not verify_chain(recs, h, head=chains[k][-1])['ok']
    res[kind] = {'trials': trials, 'detected_chain_only': hit_plain, 'detected_with_saved_head': hit_head}
clean_ok = all(verify_chain(groups[k], chains[k])['ok'] for k in groups)
out = {'chains': len(groups), 'records_in_trip_chains': total, 'build_seconds_all_records': round(build_s, 2), 'bytes_stored_hashes': total * 64, 'untampered_all_verify': clean_ok, 'tamper_results': res}
(RESULTS / 'E11_hash_chain.json').write_text(json.dumps(out, indent=2)); print(json.dumps(out, indent=2))
