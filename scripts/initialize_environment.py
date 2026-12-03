"""Create fresh local secrets if no environment file is present."""
from pathlib import Path
import secrets
root=Path(__file__).resolve().parents[1]
path=root/'.env'
if not path.exists():
    path.write_text('MYSQL_ROOT_PASSWORD='+secrets.token_hex(24)+'\nMYSQL_PASSWORD='+secrets.token_hex(24)+'\nAPP_SECRET='+secrets.token_hex(32)+'\n')
    path.chmod(0o600)
print('Local environment ready')
