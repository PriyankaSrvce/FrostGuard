"""Install views, append-only audit triggers and database-native CPIS calculation."""
import sys
from pathlib import Path
from sqlalchemy import text
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT, engine
import os
from sqlalchemy import create_engine
engine = create_engine(engine.url.set(username="root", password=os.environ["MYSQL_ROOT_PASSWORD"]))
with engine.begin() as conn:
    for sql in (ROOT/'database/mysql/002_operations.sql').read_text().split(';'):
        if sql.strip():
            conn.execute(text(sql))
    triggers = {row[0] for row in conn.execute(text('SHOW TRIGGERS'))}
    for action in ('UPDATE','DELETE'):
        name = 'audit_forbid_'+action.lower()
        if name not in triggers:
            conn.execute(text(f"CREATE TRIGGER {name} BEFORE {action} ON audit_log FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Audit records are immutable'"))
    if 'quarantine_audit' not in triggers:
        conn.execute(text("""CREATE TRIGGER quarantine_audit AFTER UPDATE ON quarantine_orders FOR EACH ROW
        INSERT INTO audit_log(actor,action,batch_id,detail) VALUES(COALESCE(@current_user_id,'database'),'quarantine_transition',NEW.batch_id,CONCAT(OLD.status,' -> ',NEW.status))"""))
    conn.execute(text("INSERT IGNORE INTO quarantine_orders(batch_id,reason) SELECT batch_id,CONCAT('V3 score tier ',risk_tier) FROM vw_cpis WHERE risk_tier IN ('assess','compromised')"))
    routines = conn.execute(text("SELECT COUNT(*) FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE() AND ROUTINE_NAME='sp_compute_cpis'")).scalar()
    if not routines:
        conn.execute(text("""CREATE PROCEDURE sp_compute_cpis(IN target_batch VARCHAR(100)) SQL SECURITY INVOKER
        BEGIN
          UPDATE CPIS_Result c JOIN CPIS_Weight_Configuration w ON c.weight_config_id=w.weight_config_id
          SET c.cpis_value=GREATEST(0,LEAST(1,1-(c.thermal_stress*w.thermal_weight+c.humidity_stress*w.humidity_weight+c.light_stress*w.light_weight+c.mechanical_stress*w.mechanical_weight+c.age_stress*w.age_weight)))
          WHERE c.batch_id=target_batch;
        END"""))
print('Operational views, audit protection, quarantine orders and CPIS procedure ready')

with engine.begin() as conn:
    for statement in (ROOT/'database/mysql/003_analytics.sql').read_text().split('$$'):
        if not statement.strip():
            continue
        routine=statement.split('PROCEDURE ',1)[1].split('(',1)[0]
        if not conn.execute(text('SELECT COUNT(*) FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA=DATABASE() AND ROUTINE_NAME=:name'),{'name':routine}).scalar():
            conn.execute(text(statement))
    conn.execute(text("REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'frostguard'@'%'"))
    conn.execute(text("GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON frostguard.* TO 'frostguard'@'%'"))
print('Runtime account restricted to data operations and procedure execution')
