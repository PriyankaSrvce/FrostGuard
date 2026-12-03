"""Enable the prepared demo reader only after explicit approval of its access."""
import ipaddress
import os
import secrets
import sys
from pathlib import Path
from sqlalchemy import create_engine, text
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.config import ROOT, original_engine


def enable():
    # Exact recipient, host and SELECT scope prepared for user review.
    account = "'frostguard_expanded_reader'@'172.19.0.1'"
    with original_engine.connect() as conn:
        address = conn.execute(text("SELECT SUBSTRING_INDEX(USER(),'@',-1)")).scalar_one()
    if str(ipaddress.ip_address(address)) != '172.19.0.1':
        raise ValueError('Local Docker address changed; review reader host before granting access')
    admin = create_engine(original_engine.url.set(username='root',password=os.environ['MYSQL_ROOT_PASSWORD'],database='frostguard_expanded_10x'))
    with admin.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM expansion_runs WHERE dataset_id='expanded_10x'")).scalar_one() == 1
    password = os.environ.get('MYSQL_EXPANDED_PASSWORD')
    if not password:
        password = secrets.token_urlsafe(32)
        with (ROOT/'.env').open('a') as file:
            file.write('\nMYSQL_EXPANDED_PASSWORD='+password+'\n')
        os.chmod(ROOT/'.env',0o600)
    with admin.begin() as conn:
        conn.execute(text('CREATE USER IF NOT EXISTS '+account+' IDENTIFIED BY :password'),{'password':password})
        conn.execute(text('GRANT SELECT ON frostguard_expanded_10x.* TO '+account))
    with create_engine(original_engine.url.set(username='frostguard_expanded_reader',password=password,database='frostguard_expanded_10x')).connect() as conn:
        assert conn.execute(text('SELECT COUNT(*) FROM Batch')).scalar_one() == 5000
        grants = list(conn.execute(text('SHOW GRANTS')))
        assert any('GRANT SELECT ON `frostguard_expanded_10x`.*' in row[0] for row in grants)
    print('Dedicated reader verified: SELECT only on expanded copy from exact local Docker host')


if __name__ == '__main__':
    enable()
