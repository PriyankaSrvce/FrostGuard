"""Install the High_Value_Product table, its demo seed rows and the dispatch guard trigger. Idempotent. Needs MYSQL_ROOT_PASSWORD."""
import os, sys
from pathlib import Path
from sqlalchemy import create_engine, text
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT, engine as app_engine

DEMO_HIGH_VALUE = {'9': 'Covaxin: demo default', '10': 'Covishield: demo default', '11': 'Corbevax: demo default', '13': 'Insulin glargine: demo default'}
root = create_engine(app_engine.url.set(username='root', password=os.environ['MYSQL_ROOT_PASSWORD']))
with root.begin() as conn:
    ddl = '\n'.join(l for l in (ROOT / 'database/mysql/005_early_warning.sql').read_text().splitlines() if not l.lstrip().startswith('--'))
    for stmt in ddl.split(';'):
        if stmt.strip():
            conn.execute(text(stmt))
    for pid, why in DEMO_HIGH_VALUE.items():
        conn.execute(text("INSERT IGNORE INTO High_Value_Product(product_id,reason,set_by) VALUES (:p,:r,'installer: no price data in the dataset')"), {'p': pid, 'r': why})
    if 'shipment_quarantine_guard' not in {row[0] for row in conn.execute(text('SHOW TRIGGERS'))}:
        conn.execute(text("""CREATE TRIGGER shipment_quarantine_guard BEFORE INSERT ON Shipment FOR EACH ROW
        BEGIN
          IF EXISTS (SELECT 1 FROM quarantine_orders q WHERE q.batch_id = NEW.batch_id AND q.status IN ('pending','acknowledged')) THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Batch is under quarantine review: dispatch blocked';
          END IF;
        END"""))
    conn.execute(text("GRANT SELECT, INSERT, UPDATE, DELETE ON frostguard.High_Value_Product TO 'frostguard'@'%'"))
print('High_Value_Product and dispatch guard ready')
