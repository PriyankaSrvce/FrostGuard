"""Write the saved demo scenarios (demo/scenarios/*.json) and their recordings (frontend/demo/recordings/*.json, the offline backup) - plan item G8.
Each scenario is run through the real simulation session, and its expected story is checked; the script fails if a story does not happen.
Scenarios are ILLUSTRATIONS chosen to show one behaviour each: for each one the script tries seeds upward from the listed one and keeps the first
whose run tells the story with no unrelated alert before the first trigger. The evidence for how often things happen is in experiments E3-E14. Needs the database (same environment as the app).  Usage: python scripts/make_demo.py [--check-only]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app import rows
from backend.config import ROOT, original_engine
from backend import simulation as S
from synthetic.live import TRIGGERS
from backend.devices import DeviceRegistry

q = lambda sql, p=None: rows(sql, p, connection_engine=original_engine)
HV = [{'batch_id': 'BATCH-COV-202401-0200', 'doses': 5000}, {'batch_id': 'BATCH-COR-202402-0071', 'doses': 5000}]   # Covaxin and Corbevax, both on the high-value list
BASE = {'origin': '2', 'destination': '41', 'start': '2024-06-30T08:00:00'}            # Bharat Biotech Genome Valley -> Devangere Rural PHC
SPECS = [
    {'name': '1_normal_trip', 'title': 'Normal trip', 'vehicle_id': '1', 'seed': 3, 'triggers': [],
     'description': 'High-value vaccines in an active, well-insulated van. Nothing goes wrong: the line stays green. (Seed chosen for a clean run: E13 found an alert on 16.8 % of normal trips.)',
     'expect': {'level': 'green', 'no_alerts': True}},
    {'name': '2_cooling_failure', 'title': 'Cooling failure, warned before the breach', 'vehicle_id': '2', 'seed': 4, 'triggers': [{'kind': 'cooling_failure', 'start': 24, 'duration_steps': 48}],
     'description': 'The refrigeration of a passive, medium-insulation van fails. The forecast model warns (amber) before the temperature leaves 2-8 °C (red), and the nearest suitable facility is proposed.',
     'expect': {'level': 'red', 'first': 'breach_forecast', 'has': ['temperature_out_of_range'], 'recommendation': True}},
    {'name': '3_hijack_attempt', 'title': 'Hijack attempt on a high-value load', 'vehicle_id': '1', 'seed': 5, 'triggers': [{'kind': 'route_deviation', 'start': 30, 'duration_steps': 16}, {'kind': 'jamming', 'start': 36, 'duration_steps': 12}],
     'description': 'The van leaves its route and the signal is then jammed. Route deviation and signal silence are raised; the temperature never leaves its range, so the original system would have seen nothing.',
     'expect': {'level': 'amber', 'has': ['route_deviation', 'signal_silence']}},
    {'name': '4_power_cut_offline_sync', 'title': 'Power cut with offline buffering', 'vehicle_id': '2', 'seed': 6, 'start': '2024-06-30T10:00:00', 'triggers': [{'kind': 'power_cut', 'start': 20, 'duration_steps': 24}],
     'description': 'Vehicle power is lost for 4 hours: cooling and the data link stop, the logger keeps recording on its battery. Signal silence is raised during the cut; the buffered readings arrive when power returns and are checked then.',
     'expect': {'has': ['signal_silence'], 'late': True}},
    {'name': '5_door_tamper', 'title': 'Door opened at an unplanned stop', 'vehicle_id': '1', 'seed': 7, 'triggers': [{'kind': 'door_open', 'start': 40, 'duration_steps': 6}],
     'description': 'The van stops and the container is opened for an hour. Light in the sealed container and the long stop are raised; warm air pushes the temperature out of range.',
     'expect': {'has': ['door_light_persistent']}},
    {'name': '6_frozen_sensor', 'title': 'Frozen sensor hiding a cooling failure', 'vehicle_id': '2', 'seed': 8, 'triggers': [{'kind': 'sensor_freeze', 'start': 24, 'duration_steps': 48}],
     'description': 'An attacker disables cooling and freezes the temperature reading so nothing looks wrong. The frozen-sensor rule fires while the true temperature (grey dashes, simulation only) climbs.',
     'expect': {'has': ['frozen_sensor']}},
    {'name': '7_gps_spoof', 'title': 'GPS spoofing', 'vehicle_id': '1', 'seed': 9, 'triggers': [{'kind': 'gps_spoof', 'start': 35, 'duration_steps': 10}],
     'description': 'The reported position jumps far from the real one. The impossible-speed rule fires; the dashed circle shows where the van really is.',
     'expect': {'has': ['speed_jump']}},
    {'name': '8_unknown_device', 'title': 'Unknown device feeding fake readings', 'vehicle_id': '2', 'seed': 11, 'triggers': [{'kind': 'rogue_device', 'start': 24, 'duration_steps': 48}],
     'description': "An attacker switches off cooling and plants a device that reports normal values. The device registry flags it at its first reading; its readings are shown in purple and not used, so signal silence follows. The grey dashes show the real temperature climbing. (B13b, experiment E15)",
     'expect': {'first': 'unknown_device', 'has': ['signal_silence']}},
]

fac, zones, used = S.load_reference(q); by = {str(f['location_id']): f for f in fac}
registry = DeviceRegistry.load(q)
trigger_labels = [{'kind': k, 'label': v['label'], 'group': v['group']} for k, v in TRIGGERS.items()]
index, failed = [], []
def run(sp, seed):
    start = sp.get('start', BASE['start'])
    items = S.build_items(q, HV, BASE['origin']); veh = q('SELECT * FROM Vehicle WHERE vehicle_id=:v', {'v': sp['vehicle_id']})[0]
    s = S.SimSession({'origin': by[BASE['origin']], 'destination': by[BASE['destination']], 'vehicle': veh, 'items': items}, seed, start, sp['triggers'], fac, zones, used, registry=registry)
    ticks = []
    while not s.done:
        ticks.append(s.advance(1))
    alerts = [a for t in ticks for a in t['alerts']]; rules = [a['rule'] for a in alerts]; st = s.state(); ex = sp['expect']
    problems = []
    if 'level' in ex and st['level'] != ex['level']: problems.append(f"level {st['level']} != {ex['level']}")
    if ex.get('no_alerts') and alerts: problems.append(f'alerts {rules}')
    if 'first' in ex and (not rules or rules[0] != ex['first']): problems.append(f'first alert {rules[:1]}')
    for r in ex.get('has', []):
        if r not in rules: problems.append(f'missing {r}')
    if ex.get('recommendation') and not st['recommendation']: problems.append('no recommendation')
    if ex.get('late') and not any(t['late'] for t in ticks): problems.append('no synced readings')
    if sp['triggers'] and any(a['step'] < min(t['start'] for t in sp['triggers']) for a in alerts): problems.append('alert before the first trigger')
    return s, ticks, alerts, rules, st, problems

for sp in SPECS:
    for seed in range(sp['seed'], sp['seed'] + 60):
        s, ticks, alerts, rules, st, problems = run(sp, seed)
        if not problems: break
    breach = next((a['step'] for a in alerts if a['rule'] == 'temperature_out_of_range'), None); first = alerts[0]['step'] if alerts else None
    print(f"{sp['name']}: seed {seed}, {len(ticks)} samples, level {st['level']}, alerts {rules}, first alert step {first}, breach step {breach}{'  PROBLEMS: ' + '; '.join(problems) if problems else ''}")
    if problems: failed.append(sp['name']); continue
    scen = {**s.scenario(), 'title': sp['title'], 'description': sp['description']}
    index.append({'name': sp['name'], 'title': sp['title'], 'description': sp['description'], 'seed': seed, 'samples': len(ticks), 'alerts': rules, 'final_level': st['level']})
    if '--check-only' not in sys.argv:
        (ROOT / 'demo/scenarios' / f"{sp['name']}.json").write_text(json.dumps(scen, indent=1))
        rec = {'format': 'frostguard-sim-recording/1', 'note': 'SIMULATED trip recorded by scripts/make_demo.py. Plays without a backend (frontend/demo.html).', 'title': sp['title'],
               'description': sp['description'], 'meta': s.meta(), 'facilities': fac, 'scan': None, 'trigger_labels': trigger_labels, 'ticks': ticks}
        (ROOT / 'frontend/demo/recordings' / f"{sp['name']}.json").write_text(json.dumps(rec, separators=(',', ':'), default=str))
if '--check-only' not in sys.argv and not failed:
    (ROOT / 'frontend/demo/recordings/index.json').write_text(json.dumps(index, indent=1))
    # one script file with every recording, so frontend/demo.html also works when opened straight from disk (browsers block fetch() on file://)
    bundle = {i['name']: json.loads((ROOT / 'frontend/demo/recordings' / f"{i['name']}.json").read_text()) for i in index}
    (ROOT / 'frontend/demo/recordings/bundle.js').write_text('/* Generated by scripts/make_demo.py. SIMULATED recordings for the offline demo. */\nwindow.FROSTGUARD_RECORDINGS = '
                                                            + json.dumps({'index': index, 'items': bundle}, separators=(',', ':'), default=str) + ';\n')
print('FAILED: ' + ', '.join(failed) if failed else 'All demo stories happened as described.')
sys.exit(1 if failed else 0)
