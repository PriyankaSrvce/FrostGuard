"""E14 part C - engineering checks of a full simulation session (needs the database): replay determinism and time per simulated sample.
Writes results/E14c_session.json."""
import json, statistics, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app import rows
from backend.config import original_engine
from backend import simulation as S
from experiments.common import RESULTS

q = lambda sql, p=None: rows(sql, p, connection_engine=original_engine)
fac, zones, used = S.load_reference(q); by = {str(f['location_id']): f for f in fac}
cases = [('2', '24', '21', ['BATCH-COV-202401-0200', 'BATCH-COV-202402-0196'], [{'kind': 'cooling_failure', 'start': 30, 'duration_steps': 30}, {'kind': 'route_deviation', 'start': 70}]),
         ('4', '30', '41', None, [{'kind': 'power_cut', 'start': 20, 'duration_steps': 18}, {'kind': 'door_open', 'start': 60}])]
out = {'model_loaded': S.ML is not None, 'cases': []}
for o, d, v, ids, trig in cases:
    if ids is None:
        ids = [r['batch_id'] for r in q("SELECT b.batch_id FROM Batch b JOIN Product p ON p.product_id=b.product_id WHERE b.current_location=:o AND b.deleted_at IS NULL AND p.temp_max_celsius>0 LIMIT 2", {'o': o})]
    items = S.build_items(q, [{'batch_id': b, 'doses': 3000} for b in ids], o); veh = q('SELECT * FROM Vehicle WHERE vehicle_id=:v', {'v': v})[0]
    runs, times = [], []
    for rep in range(2):
        s = S.SimSession({'origin': by[o], 'destination': by[d], 'vehicle': veh, 'items': items}, 42, S.SIM_START, trig, fac, zones, used)
        frames = []
        while not s.done:
            t = time.perf_counter(); r = s.advance(1); times.append((time.perf_counter() - t) * 1000); frames.append((r['frames'], r['late'], [a['rule'] for a in r['alerts']]))
        runs.append(json.dumps(frames, default=str))
    q95 = statistics.quantiles(times, n=20)[18]
    out['cases'].append({'route': f'{o}->{d}', 'vehicle': v, 'samples': len(frames), 'identical_on_replay': runs[0] == runs[1], 'ms_per_sample_median': round(statistics.median(times), 2),
                         'ms_per_sample_p95': round(q95, 2), 'alerts': sorted({a for f in frames for a in f[2]}), 'final_level': s.state()['level']})
    print(out['cases'][-1])
(RESULTS / 'E14c_session.json').write_text(json.dumps(out, indent=2))
