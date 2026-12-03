"""Create a private local administrator account once."""
import secrets
import sys
from pathlib import Path
from sqlalchemy import text
from werkzeug.security import generate_password_hash
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT, engine
with engine.begin() as conn:
    exists=conn.execute(text("SELECT COUNT(*) FROM app_users WHERE username='frostguard'")).scalar()
    if not exists:
        password=secrets.token_urlsafe(18)
        conn.execute(text("INSERT INTO app_users VALUES ('frostguard',:hash,'admin')"),{'hash':generate_password_hash(password)})
        path=ROOT/'work/local_access.txt'
        path.write_text('URL: http://127.0.0.1:5050\nUsername: frostguard\nPassword: '+password+'\n')
        path.chmod(0o600)
print('Local administrator ready. Private sign-in details are in work/local_access.txt.')
