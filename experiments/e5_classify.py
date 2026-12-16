"""E5 - identify the threat type of a finished trip: fixed rule mapping vs Random Forest. Pre-registered in the experiment log. Writes results/E5_classify.json."""
import json, math, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, confusion_matrix
from experiments.common import RESULTS
from ml.data import load_trips, split_ids, SEEDS

from ml.threat import CLASSES, LIM, run_monitor, features, rule_class

res = {}
for seed in SEEDS:
    t0 = time.time(); T = load_trips(seed); tr_ids, va_ids, te_ids = split_ids(T.keys(), seed); data = {}
    for k, t in T.items():
        m, first = run_monitor(t); data[k] = (features(t, m, first), rule_class(first), t.scenario)
    tr = [data[k] for k in sorted(tr_ids)]; te = [data[k] for k in sorted(te_ids)]
    rf = RandomForestClassifier(n_estimators=300, class_weight='balanced', random_state=seed, n_jobs=1).fit([x[0] for x in tr], [x[2] for x in tr])
    y = [x[2] for x in te]; pr = rf.predict([x[0] for x in te]); pb = [x[1] for x in te]
    res[seed] = {'rf_macro_f1': float(f1_score(y, pr, average='macro', labels=CLASSES, zero_division=0)), 'rules_macro_f1': float(f1_score(y, pb, average='macro', labels=CLASSES, zero_division=0)),
                 'rf_f1': dict(zip(CLASSES, f1_score(y, pr, average=None, labels=CLASSES, zero_division=0).tolist())), 'rules_f1': dict(zip(CLASSES, f1_score(y, pb, average=None, labels=CLASSES, zero_division=0).tolist())),
                 'rf_confusion': confusion_matrix(y, pr, labels=CLASSES).tolist(), 'rules_confusion': confusion_matrix(y, pb, labels=CLASSES).tolist()}
    print(seed, round(res[seed]['rules_macro_f1'], 3), round(res[seed]['rf_macro_f1'], 3), f'{time.time() - t0:.0f}s', flush=True)

def agg(v):
    v = np.array(v, float); return {'mean': float(v.mean()), 'ci95': float(1.96 * v.std(ddof=1) / math.sqrt(len(v)))}
summary = {'rules_macro_f1': agg([res[s]['rules_macro_f1'] for s in SEEDS]), 'rf_macro_f1': agg([res[s]['rf_macro_f1'] for s in SEEDS]), 'paired_rf_minus_rules': agg([res[s]['rf_macro_f1'] - res[s]['rules_macro_f1'] for s in SEEDS]),
           'per_class_f1': {c: {'rules': agg([res[s]['rules_f1'][c] for s in SEEDS]), 'rf': agg([res[s]['rf_f1'][c] for s in SEEDS]), 'paired': agg([res[s]['rf_f1'][c] - res[s]['rules_f1'][c] for s in SEEDS])} for c in CLASSES},
           'summed_confusion_rules': np.sum([res[s]['rules_confusion'] for s in SEEDS], 0).tolist(), 'summed_confusion_rf': np.sum([res[s]['rf_confusion'] for s in SEEDS], 0).tolist(), 'classes': CLASSES}
json.dump({'seeds': SEEDS, 'summary': summary, 'per_seed': {str(s): res[s] for s in SEEDS}}, open(RESULTS / 'E5_classify.json', 'w'), indent=1)
f = lambda d: f"{d['mean']:.2f}±{d['ci95']:.2f}"
print('macro F1 rules', f(summary['rules_macro_f1']), 'RF', f(summary['rf_macro_f1']), 'diff', f(summary['paired_rf_minus_rules']))
for c in CLASSES: print(' ', c, 'rules', f(summary['per_class_f1'][c]['rules']), 'rf', f(summary['per_class_f1'][c]['rf']), 'diff', f(summary['per_class_f1'][c]['paired']))
