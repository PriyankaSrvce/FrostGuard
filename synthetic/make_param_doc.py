"""Write docs/enhancement/06_generator_parameters.md from synthetic/params.py so docs cannot drift from code."""
import json
from pathlib import Path
from . import GENERATOR_VERSION
from .params import P
out = ['# Generator parameters', '', f'Generator version {GENERATOR_VERSION}. Generated from `synthetic/params.py` by `python -m synthetic.make_param_doc`; do not edit by hand.', '',
       'Status: **sourced** = taken from a cited document; **fitted** = estimated from the V3 data (experiment E1); **assumption** = no citable value found, chosen and tested for sensitivity (E2).', '',
       '| Parameter | Value | Unit | Status | Basis |', '|---|---|---|---|---|']
for k, p in P.items():
    out.append(f"| `{k}` | `{json.dumps(p['value'])}` | {p['unit']} | {p['status']} | {p['basis'].replace('|', '/')} |")
counts = {s: sum(1 for p in P.values() if p['status'] == s) for s in ('sourced', 'fitted', 'assumption')}
out += ['', f'Totals: {counts}.', '']
Path(__file__).resolve().parents[1].joinpath('docs/enhancement/06_generator_parameters.md').write_text('\n'.join(out))
print(counts)
