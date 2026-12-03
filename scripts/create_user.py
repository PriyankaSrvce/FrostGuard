"""Create a local account without placing its password in command arguments."""
import getpass
import sys
from pathlib import Path
from sqlalchemy import text
from werkzeug.security import generate_password_hash
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import engine
username = input('Username: ').strip()
password = getpass.getpass('Password (minimum 12 characters): ')
role = input('Role [viewer/admin/quality_manager/warehouse_officer]: ').strip()
if not username or len(password) < 12 or role not in ('viewer','admin','quality_manager','warehouse_officer'):
    raise SystemExit('Invalid account details')
with engine.begin() as conn:
    conn.execute(text('INSERT INTO app_users(username,password_hash,role) VALUES (:name,:password,:role)'),{'name':username,'password':generate_password_hash(password),'role':role})
print('Account created')
