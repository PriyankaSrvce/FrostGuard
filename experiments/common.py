"""Shared loaders for experiments. Reads the normalized export of the original dataset (read-only)."""
import json, math
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXPORTS = ROOT / 'data' / 'normalized' / 'exports'
RESULTS = ROOT / 'docs' / 'enhancement' / 'results'

def table(name):
    return pd.DataFrame(json.load(open(EXPORTS / f'{name}.json')))

def observations():
    """Telemetry joined to its product; temperature/humidity/light/shock are floats."""
    obs, batch, prod = table('Master_Telemetry_Observation'), table('Batch'), table('Product')
    obs['timestamp'] = pd.to_datetime(obs['timestamp'])
    df = obs.merge(batch[['batch_id', 'product_id']], on='batch_id').merge(prod, on='product_id')
    return df.sort_values(['batch_id', 'timestamp']).reset_index(drop=True)

def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0088
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))

def ks_statistic(a, b):
    """Two-sample Kolmogorov-Smirnov statistic (max distance between empirical CDFs)."""
    a, b = np.sort(np.asarray(a, float)), np.sort(np.asarray(b, float))
    grid = np.concatenate([a, b])
    return float(np.max(np.abs(np.searchsorted(a, grid, 'right') / len(a) - np.searchsorted(b, grid, 'right') / len(b))))

def lag1_autocorr_by_group(df, col, group):
    """Pooled lag-1 autocorrelation of within-group deviations from the group mean."""
    num = den = 0.0
    for _, g in df.groupby(group):
        x = g[col].to_numpy(float)
        if len(x) < 3:
            continue
        x = x - x.mean()
        num += float((x[1:] * x[:-1]).sum()); den += float((x * x).sum())
    return num / den if den else float('nan')
