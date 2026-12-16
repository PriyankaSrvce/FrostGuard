"""Check that everything the demo needs is in place (plan item G9); with --fix, run the missing setup steps in order.
Every step it can run is idempotent. Needs the databases running and .env (MYSQL_ROOT_PASSWORD for the installers)."""
import subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from backend.config import ROOT, original_engine, dataset_mongo

def scalar(sql):
    try:
        with original_engine.connect() as c: return c.execute(text(sql)).scalar()
    except Exception:
        return None
def has_table(t): return bool(scalar(f"SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE() AND table_name='{t}'"))
def has_col(t, c): return bool(scalar(f"SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='{t}' AND column_name='{c}'"))

CHECKS = [  # (what, check, command that fixes it)
    ('MySQL reachable with the original dataset', lambda: (scalar('SELECT COUNT(*) FROM Batch') or 0) > 0, ['sh', 'scripts/setup.sh']),
    ('Synthetic trips generated', lambda: (ROOT / 'data/generated/synthetic_trips_v1/manifest.json').exists(), [sys.executable, '-m', 'synthetic.generator', '--seed', '20261215']),
    ('Trip tables loaded', lambda: has_table('Trip') and (scalar('SELECT COUNT(*) FROM Trip') or 0) > 0, [sys.executable, 'scripts/load_synthetic_trips.py']),
    ('Device registry and trip device ids (B13b)', lambda: has_table('Device_Registry') and has_col('Trip_Route_Point', 'device_id') and not scalar('SELECT COUNT(*) FROM Trip_Route_Point WHERE device_id IS NULL'), [sys.executable, 'scripts/install_devices.py']),
    ('High-value products and dispatch guard', lambda: has_table('High_Value_Product'), [sys.executable, 'scripts/install_early_warning.py']),
    ('Alert acknowledgement and email outbox', lambda: has_col('Incident_Report', 'acknowledged_at') and has_table('Alert_Notification'), [sys.executable, 'scripts/install_operations.py']),
    ('Scan and hash-chain tables', lambda: has_table('Scan_Event') and has_table('Record_Chain'), [sys.executable, 'scripts/install_extras.py']),
    ('Trip records sealed in hash chains', lambda: (scalar("SELECT COUNT(DISTINCT chain_id) FROM Record_Chain WHERE chain_id LIKE 'trip:%'") or 0) > 0, [sys.executable, 'scripts/seal_records.py']),
    ('Trip points in MongoDB', lambda: dataset_mongo('original').trip_route_points.estimated_document_count() > 0, [sys.executable, 'scripts/load_trip_points_mongo.py']),
    ('Learned models trained', lambda: (ROOT / 'models/model_card.json').exists(), [sys.executable, 'scripts/train_models.py']),
    ('Early-warning incidents computed', lambda: (scalar('SELECT COUNT(*) FROM Incident_Report') or 0) > 0, [sys.executable, 'scripts/run_early_warning.py']),
    ('Demo scenarios and offline recordings', lambda: (ROOT / 'frontend/demo/recordings/bundle.js').exists() and any((ROOT / 'demo/scenarios').glob('*.json')), [sys.executable, 'scripts/make_demo.py']),
]

fix = '--fix' in sys.argv; missing = 0
for what, ok, cmd in CHECKS:
    try:
        good = bool(ok())
    except Exception:
        good = False
    print(f"[{'ok' if good else 'missing'}] {what}")
    if not good:
        missing += 1
        if fix:
            print('      running: ' + ' '.join(cmd))
            if subprocess.run(cmd, cwd=ROOT).returncode != 0:
                print('      failed; stopping here.'); sys.exit(1)
        else:
            print('      fix with: ' + ' '.join(cmd))
print('Everything the demo needs is in place.' if not missing else (f'{missing} step(s) were run.' if fix else f'{missing} step(s) missing; run with --fix.'))
sys.exit(0 if (not missing or fix) else 1)
