"""Trip tables (D24) loaded from the generated dataset. Needs scripts/load_synthetic_trips.py to have been run."""
import json
from sqlalchemy import text
from backend.config import original_engine, ROOT

MANIFEST = json.loads((ROOT / 'data/generated/synthetic_trips_v1/manifest.json').read_text())

def scalar(sql):
    with original_engine.connect() as conn:
        return conn.execute(text(sql)).scalar()

def test_row_counts_match_manifest():
    assert scalar('SELECT COUNT(*) FROM Trip') == MANIFEST['trips']
    assert scalar('SELECT COUNT(*) FROM Trip_Route_Point') == MANIFEST['readings']
    assert scalar('SELECT COUNT(*) FROM Trip_Ground_Truth') == MANIFEST['readings']

def test_every_trip_is_tied_to_a_real_shipment_and_marked_synthetic():
    assert scalar('SELECT COUNT(*) FROM Trip t LEFT JOIN Shipment s ON s.shipment_id=t.shipment_id WHERE s.shipment_id IS NULL') == 0
    assert scalar("SELECT COUNT(*) FROM Trip WHERE data_source<>'SYNTHETIC_V1'") == 0

def test_observed_table_has_no_ground_truth_columns():
    cols = {r[0] for r in original_engine.connect().execute(text("SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='Trip_Route_Point'"))}
    assert not {c for c in cols if c.endswith('_true') or c in ('label', 'attack_active')}

def test_silence_gaps_are_stored_as_null_not_zero():
    assert scalar("SELECT COUNT(*) FROM Trip_Route_Point p JOIN Trip_Ground_Truth g USING (trip_id, step) WHERE g.label='signal_silence' AND p.temp_obs_c IS NOT NULL") == 0
