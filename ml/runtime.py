"""Load the shipped models and score trips from observed device data. Models are produced by scripts/train_models.py (canonical seed) after
experiments E3-E5 chose them; see models/model_card.json. joblib files are Python pickles: load only files you trained yourself."""
import json
from pathlib import Path
import joblib, numpy as np
from ml.data import Trip
from ml.features import forecast_features, anomaly_features
from ml.threat import features as threat_features, run_monitor

MODELS = Path(__file__).resolve().parents[1] / 'models'
FORECAST_MESSAGE = 'The temperature model puts the chance of leaving the range within 120 minutes at {p:.0%} (alert level {c:.0%}).'

def build_trip(meta, pts):
    """meta: product limits, vehicle flags, origin/dest coordinates. pts: DataFrame of observed Trip_Route_Point rows (no ground truth)."""
    n = len(pts); z = np.zeros(n, bool)
    return Trip(meta['trip_id'], '', None, None, None, float(meta['temp_min_celsius']), float(meta['temp_max_celsius']), float(meta['light_max_lux']), float(meta['vibration_max_g']),
                float(meta['insulation_high']), float(meta['passive']), (float(meta['olat']), float(meta['olng'])), (float(meta['dlat']), float(meta['dlng'])), pts.recorded_at.iloc[0],
                pts.temp_obs_c.to_numpy(float), pts.humidity_obs_pct.to_numpy(float), pts.light_obs_lux.to_numpy(float), pts.shock_obs_g.to_numpy(float), pts.lat_obs.to_numpy(float),
                pts.lng_obs.to_numpy(float), pts.moving.to_numpy(bool), z, np.array([''] * n), (pts.recorded_at.dt.hour + pts.recorded_at.dt.minute / 60).to_numpy(float))

class Models:
    def __init__(self):
        self.card = json.loads((MODELS / 'model_card.json').read_text())
        self.forecast = joblib.load(MODELS / 'forecast_gb.joblib'); self.anomaly = joblib.load(MODELS / 'anomaly_if.joblib'); self.threat = joblib.load(MODELS / 'threat_rf.joblib')
    def forecast_scores(self, trip):
        return self.forecast.predict_proba(forecast_features(trip))[:, 1]
    def first_forecast_alert(self, trip, observed_breach_step=None):
        """First sample where the breach probability reaches the validated cut-off, before any observed breach; None if no alert."""
        c = self.card['forecast']['cutoff']; s = self.forecast_scores(trip); lim = trip.n if observed_breach_step is None else observed_breach_step
        idx = np.nonzero(s[:lim] >= c)[0]; return (int(idx[0]), float(s[idx[0]]), c) if len(idx) else None
    def data_quality_score(self, trip):
        return float((-self.anomaly.score_samples(anomaly_features(trip))).max() / self.card['anomaly']['cutoff'])
    def classify(self, trip):
        m, first = run_monitor(trip); x = np.array(threat_features(trip, m, first)).reshape(1, -1); p = self.threat.predict_proba(x)[0]; i = int(p.argmax())
        return self.threat.classes_[i], float(p[i])
