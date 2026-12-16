"""Features for the temperature-breach forecast (E3). Built only from observed device data and trip metadata; never from ground truth."""
import numpy as np

HORIZON_SAMPLES = 12      # 120 minutes at 10-minute sampling (assumption stated in the E3 pre-registration)
WINDOW = 24               # 4 hours for the LSTM
FEATURE_NAMES = ['margin_hi', 'margin_lo', 'slope3', 'slope6', 'slope12', 'std6', 'nan6', 'log_light', 'light_run', 'shock_max3', 'humidity', 'moving',
                 'hour_sin', 'hour_cos', 'insulation_high', 'passive', 'elapsed']
CHANNELS = ['margin_hi', 'margin_lo', 'd1', 'log_light', 'shock_ratio', 'nan', 'moving', 'insulation_high']

def ffill(x, fallback):
    x = x.copy(); last = fallback
    for i in range(len(x)):
        if np.isnan(x[i]): x[i] = last
        else: last = x[i]
    return x

def slope(T, k):
    """Least-squares slope (degrees per sample) over the last k samples; the first samples reuse the first value."""
    P = np.concatenate([np.full(k - 1, T[0]), T]); W = np.lib.stride_tricks.sliding_window_view(P, k)
    i = np.arange(k) - (k - 1) / 2
    return (W * i).sum(1) / (i * i).sum()

def trailing(x, k, fn):
    P = np.concatenate([np.full(k - 1, x[0]), x]); return fn(np.lib.stride_tricks.sliding_window_view(P, k), axis=1)

def run_above(x, limit):
    out = np.zeros(len(x)); r = 0
    for i, v in enumerate(x):
        r = r + 1 if (not np.isnan(v) and v > limit) else 0; out[i] = r
    return out

def base_series(trip):
    mid = (trip.lo + trip.hi) / 2; w = trip.hi - trip.lo
    T = ffill(trip.temp, mid)
    light = np.nan_to_num(trip.light, nan=0.0); shock = np.nan_to_num(trip.shock, nan=0.0); hum = ffill(trip.hum, 43.5)
    return T, w, light, shock, hum

def forecast_features(trip):
    T, w, light, shock, hum = base_series(trip); n = len(T)
    nan6 = trailing(np.isnan(trip.temp).astype(float), 6, np.sum)
    X = np.column_stack([(trip.hi - T) / w, (T - trip.lo) / w, slope(T, 3) / w, slope(T, 6) / w, slope(T, 12) / w, trailing(T, 6, np.std) / w, nan6,
                         np.log1p(light), run_above(trip.light, trip.light_limit), trailing(shock, 3, np.max), hum, trip.moving.astype(float),
                         np.sin(2 * np.pi * trip.hours / 24), np.cos(2 * np.pi * trip.hours / 24), np.full(n, trip.insulation_high), np.full(n, trip.passive), np.arange(n) / 60.0])
    return X

def forecast_sequences(trip):
    T, w, light, shock, hum = base_series(trip); n = len(T)
    d1 = np.diff(T, prepend=T[0]) / w
    C = np.column_stack([(trip.hi - T) / w, (T - trip.lo) / w, d1, np.log1p(light) / 6, shock / trip.shock_limit, np.isnan(trip.temp).astype(float), trip.moving.astype(float), np.full(n, trip.insulation_high)])
    P = np.vstack([np.repeat(C[:1], WINDOW - 1, 0), C])
    return np.lib.stride_tricks.sliding_window_view(P, WINDOW, axis=0).transpose(0, 2, 1)   # n x WINDOW x channels

def forecast_labels(trip, horizon=HORIZON_SAMPLES):
    """y[t] = a first true breach occurs within the next `horizon` samples; valid[t] = not already in breach."""
    n = trip.n; y = np.zeros(n, bool); valid = np.ones(n, bool); b = trip.first_breach
    if b is not None:
        valid[b:] = False; y[max(0, b - horizon):b] = True
    return y, valid


# ---- E4: anomaly features (no thresholds; unsupervised models learn what normal looks like) ----
AE_WINDOW = 18   # 3 hours
ANOMALY_NAMES = ['t_std6', 't_range6', 't_unique6', 't_dabs_max6', 'nan6', 'light3_ratio', 'shock3_ratio', 'hum_std6', 'speed_kmh', 'cross_km', 'moving', 'tuple_repeats', 'stop_run', 'nan_run', 'same_run']

def _km(lat, lng, o):
    k = 111.2; c = np.cos(np.radians(o[0])); return (lat - o[0]) * k, (lng - o[1]) * k * c

def anomaly_features(trip):
    T, w, light, shock, hum = base_series(trip); n = len(T); Tn = (T - trip.lo) / w
    lat = ffill(trip.lat, trip.origin[0]); lng = ffill(trip.lng, trip.origin[1])
    x, y = _km(lat, lng, trip.origin); dx, dy = _km(np.array(trip.dest[0]), np.array(trip.dest[1]), trip.origin); L = max(1e-6, float(np.hypot(dx, dy)))
    cross = np.abs(x * dy - y * dx) / L
    step = np.hypot(np.diff(x, prepend=x[0]), np.diff(y, prepend=y[0])); speed = step / (10 / 60)
    seen, rep, r = set(), np.zeros(n), 0
    for i in range(n):
        if not (np.isnan(trip.hum[i]) or np.isnan(trip.light[i]) or np.isnan(trip.shock[i])):
            key = (round(trip.hum[i], 4), round(trip.light[i], 4), round(trip.shock[i], 4)); r += key in seen; seen.add(key)
        rep[i] = r
    rnd = np.round(Tn * w, 1); P = np.concatenate([np.full(5, rnd[0]), rnd]); uniq = np.array([len(set(row)) for row in np.lib.stride_tricks.sliding_window_view(P, 6)])
    def run(mask):
        out = np.zeros(n); c = 0
        for i, m in enumerate(mask): c = c + 1 if m else 0; out[i] = c
        return out
    same = np.zeros(n); c = 1
    for i in range(n):
        c = c + 1 if (i > 0 and not np.isnan(trip.temp[i]) and trip.temp[i] == trip.temp[i - 1]) else 1; same[i] = c
    return np.column_stack([trailing(Tn, 6, np.std), trailing(Tn, 6, np.ptp), uniq, trailing(np.abs(np.diff(Tn, prepend=Tn[0])), 6, np.max), trailing(np.isnan(trip.temp).astype(float), 6, np.sum),
                            trailing(light, 3, np.max) / trip.light_limit, trailing(shock, 3, np.max) / trip.shock_limit, trailing(hum, 6, np.std), np.clip(speed, 0, 300), cross,
                            trip.moving.astype(float), rep, run(~trip.moving), run(np.isnan(trip.temp)), same])

def anomaly_sequences(trip, window=AE_WINDOW):
    T, w, light, shock, hum = base_series(trip); F = anomaly_features(trip)
    C = np.column_stack([(T - (trip.lo + trip.hi) / 2) / w, np.diff(T, prepend=T[0]) / w, np.log1p(light) / 6, shock / trip.shock_limit, np.isnan(trip.temp).astype(float), trip.moving.astype(float),
                         np.clip(F[:, 8], 0, 150) / 50, np.clip(F[:, 9], 0, 50) / 5, (hum - 43.5) / 5])
    P = np.vstack([np.repeat(C[:1], window - 1, 0), C]); return np.lib.stride_tricks.sliding_window_view(P, window, axis=0).transpose(0, 2, 1)
