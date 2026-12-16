"""E5b (post-hoc, labelled as such): does the Random Forest only exploit trip length? Short trips are always normal in the generator, so length could leak the label.
Compares the E5 features with versions that drop trip length, the first-alert fraction, and vehicle/product metadata. Writes results/E5b_ablation.json."""
import json, math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, confusion_matrix
from experiments.common import RESULTS
from ml.data import load_trips, split_ids, SEEDS

from ml.threat import CLASSES, LIM, run_monitor, features, rule_class
from backend.early_warning import RULES

VARIANTS = {'all_features': [], 'no_trip_length': [24 + 9 + 0, 24 + 9 + 0], 'no_length_no_fraction_no_metadata': []}
names = [f'{r}_{k}' for r in RULES + ('temperature_out_of_range',) for k in ('fired', 'first_frac', 'stat')] + ['n', 'nan_count', 'over_hi', 'under_lo', 'insulation_high', 'passive', 'range_width', 'rules_fired']
drop = {'all_features': [], 'no_trip_length': ['n'], 'no_length_no_fraction_no_metadata': ['n'] + [n for n in names if n.endswith('first_frac')] + ['insulation_high', 'passive', 'range_width']}
res = {k: [] for k in drop}
for seed in SEEDS:
    T = load_trips(seed); tr_ids, va_ids, te_ids = split_ids(T.keys(), seed); data = {}
    for k, t in T.items():
        m, first = run_monitor(t); data[k] = (features(t, m, first), t.scenario)
    for v, cols in drop.items():
        keep = [i for i, n in enumerate(names) if n not in cols]
        tr = [data[k] for k in sorted(tr_ids)]; te = [data[k] for k in sorted(te_ids)]
        rf = RandomForestClassifier(n_estimators=300, class_weight='balanced', random_state=seed, n_jobs=1).fit([np.array(x[0])[keep] for x in tr], [x[1] for x in tr])
        res[v].append(float(f1_score([x[1] for x in te], rf.predict([np.array(x[0])[keep] for x in te]), average='macro', labels=CLASSES, zero_division=0)))
    print(seed, {v: round(res[v][-1], 3) for v in res}, flush=True)
out = {v: {'mean': float(np.mean(x)), 'ci95': float(1.96 * np.std(x, ddof=1) / math.sqrt(len(x)))} for v, x in res.items()}
json.dump({'seeds': SEEDS, 'macro_f1': out}, open(RESULTS / 'E5b_ablation.json', 'w'), indent=1); print(out)
