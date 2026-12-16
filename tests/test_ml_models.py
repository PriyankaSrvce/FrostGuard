"""Shipped learned models (E3-E5): card consistent with experiments, outputs sane, stored forecasts carry a reason. Needs scripts/train_models.py and run_early_warning.py to have run."""
import json
import numpy as np
import pytest
from sqlalchemy import text
from backend.config import original_engine
from ml import runtime, features as F
from ml.data import load_trips, split_ids, SEEDS

@pytest.fixture(scope='module')
def models():
    return runtime.Models()

@pytest.fixture(scope='module')
def trips():
    return load_trips(SEEDS[0])

def test_model_card_matches_experiment_results(models):
    card = models.card; root = runtime.MODELS.parent / 'docs/enhancement/results'
    assert card['seed'] == SEEDS[0] and 'SIMULATED' in card['data']
    e3 = json.load(open(root / 'E3_forecast.json'))['summary']['M1']['recall_seen']['mean']
    assert card['forecast']['expected_test']['recall_seen']['mean'] == pytest.approx(e3)
    assert 0 < card['forecast']['cutoff'] < 1 and card['anomaly']['cutoff'] > 0

def test_forecast_scores_are_probabilities_and_rise_before_a_breach(models, trips):
    t = next(x for x in trips.values() if x.scenario == 'cooling_failure' and x.first_breach and x.first_breach > 30)
    s = models.forecast_scores(t)
    assert s.shape == (t.n,) and ((s >= 0) & (s <= 1)).all()
    assert s[t.first_breach - 3:t.first_breach].max() > s[:10].max()

def test_forecast_features_use_no_ground_truth(trips):
    t = next(iter(trips.values())); X = F.forecast_features(t)
    t2 = type(t)(**{**t.__dict__, 'true_breach': ~t.true_breach, 'label': np.array(['x'] * t.n), 'scenario': 'zzz', 'onset': 0, 'first_breach': 0})
    assert np.allclose(X, F.forecast_features(t2), equal_nan=True)

def test_classifier_returns_known_class_and_beats_chance_on_held_out_trips(models, trips):
    _, _, te = split_ids(trips.keys(), SEEDS[0]); ids = sorted(te)[:120]; hit = 0
    for k in ids:
        kind, conf = models.classify(trips[k]); assert kind in models.card['threat']['classes'] and 0 < conf <= 1
        hit += kind == trips[k].scenario
    assert hit / len(ids) > 0.5

def test_stored_forecast_alerts_have_reason_and_model_label():
    with original_engine.connect() as conn:
        n = conn.execute(text("SELECT COUNT(*) FROM Threat_Event WHERE event_type='breach_forecast'")).scalar()
        bad = conn.execute(text("SELECT COUNT(*) FROM Threat_Event WHERE event_type='breach_forecast' AND (reason NOT LIKE '%120 minutes%' OR detector<>'model:E3:gb' OR score IS NULL)")).scalar()
        inc = conn.execute(text("SELECT COUNT(*) FROM Incident_Report WHERE summary LIKE '%Model estimate of the threat type%'")).scalar()
    assert n > 0 and bad == 0 and inc > 0
