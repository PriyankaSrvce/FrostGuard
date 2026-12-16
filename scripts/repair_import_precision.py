"""Restore values the first import rounded (see docs/implementation/raw_data_integrity_audit.md).

Widens three columns of the original database and refills them from the checksum-verified workbook.
Safe to run again. Back up the database first.
"""
import os
import sys
from datetime import datetime
from pathlib import Path

from sqlalchemy import create_engine, text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.config import original_engine
from scripts.expand_dataset import source_records

# table, key, column, new type, converter
REPAIRS = (
    ('Vehicle', 'vehicle_id', 'contact_phone', 'VARCHAR(32) NOT NULL', str),
    ('CPIS_Result', 'cpis_id', 'computed_at', 'DATETIME(6) NOT NULL', datetime.fromisoformat),
    ('BRPE_Result', 'assessment_id', 'assessed_at', 'DATETIME(6) NOT NULL', datetime.fromisoformat),
)


def repair():
    base, _ = source_records()
    admin = create_engine(original_engine.url.set(username='root', password=os.environ['MYSQL_ROOT_PASSWORD']))
    for table, key, column, column_type, convert in REPAIRS:
        expected = {row[key]: convert(str(row[column])) for row in base[table]}
        query = text(f'SELECT {key},{column} FROM {table}')
        with admin.begin() as conn:
            conn.execute(text(f'ALTER TABLE {table} MODIFY {column} {column_type}'))
            before = dict(conn.execute(query).all())
            assert set(before) == set(expected), f'{table}: key sets differ, nothing updated'
            changed = [{'id': item, 'value': value} for item, value in expected.items() if before[item] != value]
            if changed:
                conn.execute(text(f'UPDATE {table} SET {column}=:value WHERE {key}=:id'), changed)
            assert dict(conn.execute(query).all()) == expected, f'{table}: values still differ'
        print(f'{table}.{column}: {len(changed)} rows restored, {len(expected)} verified')


if __name__ == '__main__':
    repair()
