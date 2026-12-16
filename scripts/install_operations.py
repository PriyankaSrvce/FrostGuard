"""Add acknowledgement/escalation columns and Alert_Notification (Phase 4). Idempotent. Needs MYSQL_ROOT_PASSWORD."""
import os, sys
from pathlib import Path
from sqlalchemy import create_engine, text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT, engine as app_engine

root = create_engine(app_engine.url.set(username='root', password=os.environ['MYSQL_ROOT_PASSWORD']))
COLUMNS = {'acknowledged_by': 'VARCHAR(100) NULL', 'acknowledged_at': 'DATETIME NULL', 'escalation_level': 'INT NOT NULL DEFAULT 0',
           'escalated_at': 'DATETIME NULL', 'created_at': 'TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP'}
with root.begin() as conn:
    have = {r[0] for r in conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='Incident_Report'"))}
    for name, ddl in COLUMNS.items():
        if name not in have:
            conn.execute(text(f'ALTER TABLE Incident_Report ADD COLUMN {name} {ddl}'))
    sql = '\n'.join(l for l in (ROOT / 'database/mysql/006_operations.sql').read_text().splitlines() if not l.lstrip().startswith('--'))
    for stmt in sql.split(';'):
        if stmt.strip():
            conn.execute(text(stmt))
    # Index adopted by experiment E9 (route-point time windows: 30 ms -> 5 ms on 190k rows). The other candidates were not adopted.
    if 'ix_trp_time' not in {r[2] for r in conn.execute(text('SHOW INDEX FROM Trip_Route_Point'))}:
        conn.execute(text('CREATE INDEX ix_trp_time ON Trip_Route_Point (recorded_at)'))
    conn.execute(text("GRANT SELECT, INSERT, UPDATE, DELETE ON frostguard.Alert_Notification TO 'frostguard'@'%'"))
    conn.execute(text("GRANT SELECT, INSERT, UPDATE, DELETE ON frostguard.Incident_Report TO 'frostguard'@'%'"))
print('Incident acknowledgement/escalation columns and Alert_Notification ready')
