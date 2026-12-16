import hashlib, tempfile
from pathlib import Path
import numpy as np, pandas as pd
from synthetic import generator as G
from synthetic.params import P

def run(seed, limit=120):
    d = tempfile.mkdtemp()
    return G.generate(seed, d, limit)

def test_every_parameter_has_status_and_basis():
    for key, p in P.items():
        assert p['status'] in ('sourced', 'fitted', 'assumption'), key
        assert len(p['basis']) > 20, key

def test_same_seed_same_data_and_different_seed_differs():
    a = run(1)[0]; b = run(1)[0]; c = run(2)[0]
    assert a.equals(b)
    assert not a.temp_true_c.equals(c.temp_true_c)

def test_scenario_shares_and_short_trips_are_normal():
    _, trips, _ = run(3, 300)
    assert set(trips.scenario) <= set(G.SCENARIOS)
    attacked = trips[trips.scenario != 'normal']
    assert (attacked.samples * G.DT_H >= G.MIN_ATTACK_TRIP_H).all()
    assert (attacked.onset_step < attacked.samples).all()

def test_labels_match_windows_and_silence_removes_observations():
    r, t, _ = run(4, 300)
    for _, trip in t[t.scenario != 'normal'].iterrows():
        g = r[r.trip_id == trip.trip_id]
        active = g[g.attack_active]
        assert len(active) > 0 and (active.label == trip.scenario).all()
        assert (g[~g.attack_active].label == 'normal').all()
        if trip.scenario == 'signal_silence':
            assert active.temp_obs_c.isna().all() and active.lat_obs.isna().all()
        if trip.scenario == 'location_spoof':
            jump = np.hypot(active.lat_obs - active.lat_true, active.lng_obs - active.lng_true).min() * 111
            assert jump > 40
        if trip.scenario == 'frozen_sensor':
            assert active.temp_obs_c.nunique() == 1

def test_normal_trips_rarely_leave_the_range_and_all_values_finite_where_observed():
    r, t, _ = run(5, 400)
    normal = t[t.scenario == 'normal']
    assert normal.first_true_breach_step.notna().mean() < 0.02
    assert np.isfinite(r.temp_true_c).all() and np.isfinite(r[['lat_true', 'lng_true']]).all().all()

def test_manifest_records_seed_version_and_hashes():
    _, _, m = run(6, 30)
    assert m['seed'] == 6 and m['generator_version'] and len(m['files_sha256']['readings.csv']) == 64
