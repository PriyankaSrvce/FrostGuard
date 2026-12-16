"""Create Scan_Event and Record_Chain (Phase 5). Idempotent. Needs MYSQL_ROOT_PASSWORD."""
import os, sys
from pathlib import Path
from sqlalchemy import create_engine, text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT, engine as app_engine

root = create_engine(app_engine.url.set(username='root', password=os.environ['MYSQL_ROOT_PASSWORD']))
with root.begin() as conn:
    sql = '\n'.join(l for l in (ROOT / 'database/mysql/007_extras.sql').read_text().splitlines() if not l.lstrip().startswith('--'))
    for stmt in sql.split(';'):
        if stmt.strip():
            conn.execute(text(stmt))
    for t in ('Scan_Event', 'Record_Chain'):
        conn.execute(text(f"GRANT SELECT, INSERT, UPDATE, DELETE ON frostguard.{t} TO 'frostguard'@'%'"))
print('Scan_Event and Record_Chain ready')
