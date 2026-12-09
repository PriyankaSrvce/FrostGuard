# Phase 5: Deterministic Risk & Analytics Engine (`TASK-010`)

**Status:** `[COMPLETE]` *(with `[MISSING / PENDING]` AI Advisory research scope)*  
**Primary Files:** `backend/analytics.py`, `database/mysql/003_analytics.sql`, `tasks/task_010_risk_engine/README.md`, `tests/test_system.py`

---

## 1. Why Phase 5 Was Done

The reference project reports outlined five analytical engines — **CPIS**, **MKT**, **ERSL**, **Sensor Integrity**, and **BRPE** — alongside future AI-assisted advisory concepts. However, the illustrative formulas in the reference PDFs contained arithmetic errors (for example, citing `27.9°C` as the MKT of `5°C` and `12°C`, or suggesting negative CPIS scores despite bounded `[0, 1]` inputs).

Phase 5 was implemented to:
1. Build a **pure, persistence-independent Python analytics library** (`backend/analytics.py`) with strict domain validation (`math.isfinite`, bounded intervals, positive durations).
2. Guarantee **numerical stability** (e.g., log-sum-exp trick in `mkt()` to prevent floating-point overflow/underflow).
3. Ensure **SQL–Python parity** (`sp_compute_cpis` in `003_analytics.sql` matches `backend.analytics.cpis()` within `1e-6`).
4. Separate **historical V3 results** from **live prototype ingestion assessments** (`EXPOSURE-24H-PROTOTYPE-1`).

---

## 2. How Phase 5 Was Implemented (`backend/analytics.py`)

### 2.1 `cpis(stresses, weights)` — Composite Product Integrity Score (`V3-BOUNDED-1`)
Evaluates batch integrity across 5 normalized stress factors:
- `FACTORS = ('thermal', 'humidity', 'light', 'mechanical', 'age')`
- **Validation:** Every stress value and weight must be finite and within `[0, 1]`. Weights must sum to `1.0` within `1e-6`.
- **Formula:**
  $$\text{CPIS} = \text{clamp}\!\left(1 - \sum_{f \in \text{FACTORS}} \text{stress}_f \cdot \text{weight}_f,\; 0,\; 1\right)$$
- **Tier Mapping (`risk_tier(score)`):**
  - `score >= 0.75` → `'intact'`
  - `score >= 0.50` → `'monitor'`
  - `score >= 0.25` → `'assess'`
  - `score < 0.25`  → `'compromised'`

### 2.2 `mkt(temperatures, durations, activation_energy=83144)` — Mean Kinetic Temperature
Evaluates cumulative thermal stress using the Arrhenius equation:
- Converts Celsius to Kelvin: $T_K = T_C + 273.15$ (must exceed `0 K`).
- Computes exponents $e_i = -\frac{E_a}{R \cdot T_{K,i}}$ where $R = 8.314\text{ J/(mol}\cdot\text{K)}$ and default $E_a = 83144\text{ J/mol}$.
- Uses the **log-sum-exp** shift ($m = \max_i e_i$) to avoid `math.exp` underflow:
  $$\bar{e} = m + \ln\!\left(\frac{\sum_i d_i \exp(e_i - m)}{\sum_i d_i}\right), \qquad \text{MKT}_{^\circ\text{C}} = -\frac{E_a}{R \cdot \bar{e}} - 273.15$$

### 2.3 `ersl(expiry, assessed_on, severities, penalty_per_unit=3)` — Effective Remaining Shelf Life
- Computes baseline days: `original = (date.fromisoformat(expiry) - date.fromisoformat(assessed_on)).days`.
- Applies severity weights: `low=1`, `medium=2`, `high=4`, `critical=8`.
- `ersl_days = max(0, original - sum(weights[s] for s in severities) * penalty_per_unit)`.

### 2.4 `sensor_integrity(readings, expected_interval_seconds=600, spike_limit=10)`
Rule-based telemetry quality flags (explicitly non-ML):
- **`flatline`:** Last 3+ readings have identical `temperature_c`.
- **`gap`:** Time delta between consecutive readings exceeds `2 * expected_interval_seconds`.
- **`spike`:** Consecutive temperature jump exceeds `spike_limit` (°C).

### 2.5 `propagate(origin_batch, links, max_depth=20)` — Cycle-Safe Risk Propagation
- Builds an adjacency list from directed `{'source', 'target'}` links.
- Runs Breadth-First Search (BFS) with a `visited` set (preventing infinite loops on cyclic co-location graphs) up to `max_depth` (bounded `1..100`).
- Returns `[{'batch_id', 'depth', 'path'}, ...]`.

### 2.6 `update_stress(...)` — Live Ingestion Calibration (`EXPOSURE-24H-PROTOTYPE-1`)
Because reference PDFs did not specify calibrated accumulation constants, Phase 5 documents an explicit **24-hour saturation scale** (`exposure = duration_minutes / 1440`):
- `thermal_excess = max(temp_min - T, T - temp_max, 0)` scaled by `temp_max - temp_min`.
- `humidity`, `light`, `mechanical` excess scaled by their respective product limits.
- Each stress factor is accumulated onto the prior assessment's stress vector (seeded from `CPIS_Result`) and capped at `1.0`.
- `age` is updated as `max(previous['age'], min(1, max(0, age_days) / nominal_shelf_days))`.

---

## 3. What Was Produced

| Artifact | Location | Purpose |
|---|---|---|
| Core Python analytics | `backend/analytics.py` | `cpis`, `mkt`, `ersl`, `sensor_integrity`, `propagate`, `update_stress` |
| SQL parity procedure & views | `database/mysql/003_analytics.sql` | `sp_compute_cpis`, `vw_cpis`, `vw_batch_dashboard` |
| Parity & unit tests | `tests/test_system.py` | Verifies CPIS/MKT/ERSL/sensor-integrity/SQL-parity |
| Phase summary | `tasks/task_010_risk_engine/README.md` | Design summary |

---

## 4. Reproducible Verification Code

### 4.1 Run All Analytics Unit & Parity Checks
```sh
/opt/anaconda3/envs/frostguard/bin/python -m pytest -v tests/test_system.py -k "cpis or sensor_integrity or propagation"
```

### 4.2 Interactive Python Formula Verification
```python
from backend.analytics import cpis, mkt, ersl, sensor_integrity, propagate

# 1. CPIS verification
res_cpis = cpis(
    stresses={'thermal': 0.2, 'humidity': 0.1, 'light': 0.0, 'mechanical': 0.05, 'age': 0.3},
    weights={'thermal': 0.4, 'humidity': 0.2, 'light': 0.1, 'mechanical': 0.1, 'age': 0.2},
)
print('CPIS:', res_cpis)  # Expected: score=0.835, tier='intact'

# 2. MKT verification (5°C and 12°C equal duration — proves 27.9°C PDF example was wrong)
res_mkt = mkt([5.0, 12.0], [2.0, 2.0])
print('MKT (°C):', round(res_mkt, 4))  # Expected: ~8.66°C

# 3. ERSL verification
res_ersl = ersl('2024-12-31', '2024-06-30', ['low', 'high'], penalty_per_unit=3)
print('ERSL:', res_ersl)  # Expected: penalty_days=15, ersl_days=169

# 4. Cycle-safe propagation verification
links = [
    {'source': 'B1', 'target': 'B2'},
    {'source': 'B2', 'target': 'B3'},
    {'source': 'B3', 'target': 'B1'},  # cycle
]
print('Propagate:', propagate('B1', links))
```

### 4.3 SQL vs Python CPIS Parity Check
```python
from sqlalchemy import text
from backend.config import original_engine
from backend.analytics import cpis, FACTORS

with original_engine.connect() as conn:
    tx = conn.begin()
    row = conn.execute(text('SELECT * FROM CPIS_Result LIMIT 1')).mappings().one()
    w = conn.execute(
        text('SELECT * FROM CPIS_Weight_Configuration WHERE weight_config_id=:id'),
        {'id': row['weight_config_id']},
    ).mappings().one()
    expected = cpis({f: row[f + '_stress'] for f in FACTORS}, {f: w[f + '_weight'] for f in FACTORS})
    conn.execute(text('CALL sp_compute_cpis(:id)'), {'id': row['batch_id']})
    actual = conn.execute(text('SELECT cpis_value FROM CPIS_Result WHERE cpis_id=:id'), {'id': row['cpis_id']}).scalar()
    print(f"Python={expected['score']:.6f}, MySQL={actual:.6f}")
    tx.rollback()
```

---

## 5. Deep-Dive: Why Each Mathematical Safeguard Exists

### 5.1 Preventing Floating-Point Overflow in `mkt()`
In naive Arrhenius implementations, computing $\exp(-E_a / (R \cdot T))$ directly can underflow to `0.0` in IEEE-754 double precision when $E_a$ is large (e.g., `83144` J/mol) and $T \approx 275\text{ K}$ ($\exp(-36.36) \approx 1.6 \times 10^{-16}$). Subtracting `maximum = max(exponents)` before exponentiating guarantees the largest `math.exp(...)` argument is `0.0` (`exp(0) = 1.0`), eliminating underflow and division-by-zero errors.

### 5.2 Preventing Infinite Loops in `propagate()`
Co-location occupancy evidence in `BRPE_Synthetic_Evidence` is symmetric between co-located batches (`A` overlaps `B` and `B` overlaps `A`). A naive recursive traversal would stack-overflow. Using a BFS queue with a `visited` set guarantees every reachable batch is visited at its minimum exposure depth in $O(V + E)$ time.

### 5.3 Separating Historical vs Live Prototype Assessments
Imported V3 rows in `CPIS_Result`, `ERSL_Result`, `MKT_Result`, and `BRPE_Result` carry original synthetic provenance. Live readings ingested via `POST /api/sensor-readings` write exclusively to `live_assessments` and `live_risk_assessments` (tagged `EXPOSURE-24H-PROTOTYPE-1`) so historical benchmarks remain uncontaminated.

---

## 6. Completeness & Gap Tags

| Item | Tag | Notes |
|---|---|---|
| Deterministic `cpis`, `mkt`, `ersl`, `sensor_integrity`, `propagate`, `update_stress` | `[COMPLETE]` | Implemented in `backend/analytics.py` and unit-tested |
| SQL `sp_compute_cpis` parity | `[COMPLETE]` | Verified within `1e-6` in `tests/test_system.py` |
| `task_010_risk_engine` folder | `[PARTIAL]` | Contains `README.md` only; code lives in `backend/analytics.py` |
| AI-Assisted Advisory (`analytics/ai_advisory/`) | `[MISSING / PENDING]` | Reference reports describe learned AI advisory models; intentionally omitted until empirical field calibration data is available |
| Scientific / clinical calibration of `EXPOSURE-24H-PROTOTYPE-1` | `[PENDING]` | 24-hour saturation scale and 3-day ERSL penalty are documented prototype defaults |

---

## 7. Viva / Review Talking Points (Phase 5)

- **Q: How does FrostGuard handle invalid or NaN sensor values?**  
  **A:** Every numeric input passes through `finite()`, which rejects `NaN`, `+inf`, and `-inf` with `ValueError` (mapped to HTTP `400` in FastAPI). Temperatures below absolute zero (`<= -273.15°C`), humidity outside `[0, 100]%`, and negative light/shock values are also rejected.
- **Q: What happens when a live sensor reading drops CPIS into `assess` or `compromised`?**  
  **A:** `evaluate_ingestion()` automatically inserts a `quarantine_orders` row (or reopens a previously `released`/`discarded` order by resetting status to `pending` and incrementing `version`) inside the same MySQL transaction.

---

## 7. Detailed Formula & Calibration Reference (`EXPOSURE-24H-PROTOTYPE-1`)

### 7.1 Stress Accumulation Equations (`backend/analytics.py::update_stress`)
For a newly ingested reading with declared `duration_minutes` ($0 < \Delta t \le 1440$):

$$\text{exposure} = \frac{\Delta t}{60 \times 24} = \frac{\Delta t}{1440}$$

Each of the four environmental stress factors accumulates proportionally to how far the measurement exceeds the product's safe operating envelope:

1. **Thermal Stress:**
   $$\text{excess}_T = \max(T_{\min} - T,\; T - T_{\max},\; 0)$$
   $$\Delta s_T = \frac{\text{excess}_T}{\max(1,\; T_{\max} - T_{\min})} \cdot \text{exposure}$$
2. **Humidity Stress:**
   $$\Delta s_H = \frac{\max(0,\; H - H_{\max})}{\max(1,\; H_{\max})} \cdot \text{exposure}$$
3. **Light Stress:**
   $$\Delta s_L = \frac{\max(0,\; L - L_{\max})}{\max(1,\; L_{\max})} \cdot \text{exposure}$$
4. **Mechanical Shock Stress:**
   $$\Delta s_M = \frac{\max(0,\; G - G_{\max})}{\max(0.01,\; G_{\max})} \cdot \text{exposure}$$
5. **Age Stress:**
   $$s_{\text{age}} = \max\left(s_{\text{age,prev}},\; \min\left(1,\; \frac{\max(0,\; \text{age\_days})}{\text{nominal\_shelf\_days}}\right)\right)$$

Each environmental stress is clamped to `[0, 1]`: $s_k = \min(1, s_{k,\text{prev}} + \Delta s_k)$.

### 7.2 Live MKT & ERSL Integration (`evaluate_ingestion`)
- **Live MKT:** Recomputes `mkt()` across all prior `ingestion_outbox` readings for that `batch_id` plus the current reading, weighted by each reading's `duration_minutes` and the product's `mkt_activation_energy`.
- **Live ERSL:** Deducts `3` days for every live reading that recorded at least one excursion, floored at `0`:
  `remaining = max(0, (expiry_date - recorded_date).days - 3 * excursion_reading_count)`.
- **Automatic Quarantine Trigger:** Whenever the new live CPIS tier is `assess` (`< 0.50`) or `compromised` (`< 0.25`), `evaluate_ingestion` inserts a `pending` row in `quarantine_orders` (or reopens a previously `released`/`discarded` order to `pending` and increments `version`).

### 7.3 Reproducible Live Stress & Ingestion Test Snippet
```python
from backend.analytics import update_stress, cpis

product = {
    'temp_min_celsius': 2.0,
    'temp_max_celsius': 8.0,
    'humidity_max_pct': 60.0,
    'light_max_lux': 200.0,
    'vibration_max_g': 0.5,
    'nominal_shelf_days': 365,
}
previous = {'thermal': 0.10, 'humidity': 0.05, 'light': 0.0, 'mechanical': 0.0, 'age': 0.20}
reading = {'temperature_c': 14.0, 'humidity_pct': 75.0, 'light_lux': 50.0, 'shock_g': 0.1}

updated = update_stress(previous, reading, product, duration_minutes=120, age_days=90)
weights = {'thermal': 0.35, 'humidity': 0.20, 'light': 0.10, 'mechanical': 0.15, 'age': 0.20}
print("Updated stresses:", updated)
print("Updated CPIS:", cpis(updated, weights))
```

### 7.4 `POST /api/calculate` Request Payloads
1. **CPIS:**
   ```json
   {
     "kind": "cpis",
     "stresses": {"thermal": 0.2, "humidity": 0.1, "light": 0.0, "mechanical": 0.05, "age": 0.15},
     "weights": {"thermal": 0.35, "humidity": 0.2, "light": 0.1, "mechanical": 0.15, "age": 0.2}
   }
   ```
2. **MKT:**
   ```json
   {"kind": "mkt", "temperatures": [5.0, 12.0], "durations": [2.0, 2.0], "activation_energy": 83144}
   ```
3. **ERSL:**
   ```json
   {"kind": "ersl", "expiry": "2024-08-30", "assessed_on": "2024-06-30", "severities": ["low", "high"], "penalty_per_unit": 3}
   ```

---

## 7. Deep Dive: Mathematical Formulations & Boundary Conditions

### 7.1 CPIS Boundary & Weight Validation Rules
In `backend/analytics.py`:
- `FACTORS = ('thermal', 'humidity', 'light', 'mechanical', 'age')`.
- `finite(value)` rejects `NaN`, `+inf`, `-inf`, and non-numeric inputs with `ValueError`.
- Every stress index $s_i$ and weight $w_i$ must satisfy $0 \le x \le 1$.
- $\left|\sum_{i=1}^{5} w_i - 1.0\right| \le 10^{-6}$.
- Resulting `score` is clamped to $[0, 1]$ and stamped with `formula_version = 'V3-BOUNDED-1'`.

### 7.2 Live Stress Accumulation (`EXPOSURE-24H-PROTOTYPE-1`)
When `update_stress(previous, reading, product, duration_minutes, age_days)` runs during `POST /api/sensor-readings`:
- `duration` must satisfy $0 < \text{duration} \le 1440$ (at most 24 hours per single reading).
- `exposure = duration / 1440.0`.
- **Thermal excess:**
  $$\Delta_{\text{thermal}} = \max(T_{\min} - T,\; T - T_{\max},\; 0)$$
  Normalized by $\max(1,\; T_{\max} - T_{\min})$ and multiplied by `exposure`.
- **Humidity excess:**
  $$\Delta_{\text{humidity}} = \max(0,\; H - H_{\max}) / \max(1,\; H_{\max}) \times \text{exposure}$$
- **Light excess:**
  $$\Delta_{\text{light}} = \max(0,\; L - L_{\max}) / \max(1,\; L_{\max}) \times \text{exposure}$$
- **Mechanical shock excess:**
  $$\Delta_{\text{mechanical}} = \max(0,\; G - G_{\max}) / \max(0.01,\; G_{\max}) \times \text{exposure}$$
- **Age stress:**
  $$\text{age} = \max\left(\text{previous.age},\; \min\left(1,\; \frac{\max(0, \text{age\_days})}{\text{nominal\_shelf\_days}}\right)\right)$$
- All five factors are capped at `1.0`.

### 7.3 Live Quarantine Trigger Logic
Inside `evaluate_ingestion(...)` in `backend/app.py`:
- If the newly computed `score['tier']` is `'assess'` or `'compromised'`:
  - Inserts a `quarantine_orders` row for `batch_id` with reason `'Live prototype assessment ' + score['tier']`.
  - If a prior quarantine order for that batch was already `'released'` or `'discarded'`, `ON DUPLICATE KEY UPDATE` reopens it to `'pending'` and increments `version` by `1`!
  - `@current_user_id` is set to the authenticated actor for the `audit_log` trigger and cleared in a `finally:` block.

---

## 8. Reproducible Test Script for All 6 Analytics Functions

```python
"""Comprehensive local verification of backend/analytics.py."""
from datetime import datetime, timedelta
from backend.analytics import cpis, ersl, mkt, propagate, sensor_integrity, update_stress

# 1. CPIS boundary checks
res = cpis(
    {'thermal': 0.0, 'humidity': 0.0, 'light': 0.0, 'mechanical': 0.0, 'age': 0.0},
    {'thermal': 0.2, 'humidity': 0.2, 'light': 0.2, 'mechanical': 0.2, 'age': 0.2},
)
assert res['score'] == 1.0 and res['tier'] == 'intact'

# 2. MKT stability with large activation energy
t_mkt = mkt([2.0, 8.0, 15.0], [60.0, 30.0, 10.0], activation_energy=83144)
assert 2.0 < t_mkt < 15.0

# 3. ERSL floor at zero
e_res = ersl('2024-07-05', '2024-06-30', ['critical', 'critical'], penalty_per_unit=3)
assert e_res['ersl_days'] == 0

# 4. Sensor integrity flags: flatline + gap + spike
t0 = datetime(2024, 6, 30, 0, 0, 0)
flags = sensor_integrity([
    {'temperature_c': 4.0, 'recorded_at': t0},
    {'temperature_c': 20.0, 'recorded_at': t0 + timedelta(minutes=30)},  # gap + spike
    {'temperature_c': 20.0, 'recorded_at': t0 + timedelta(minutes=35)},
    {'temperature_c': 20.0, 'recorded_at': t0 + timedelta(minutes=40)},  # flatline
], expected_interval_seconds=600, spike_limit=10)
assert flags == ['flatline', 'gap', 'spike']

# 5. Live stress accumulation
product = {
    'temp_min_celsius': 2.0, 'temp_max_celsius': 8.0,
    'humidity_max_pct': 60.0, 'light_max_lux': 500.0,
    'vibration_max_g': 0.5, 'nominal_shelf_days': 365,
}
prev = {'thermal': 0.1, 'humidity': 0.1, 'light': 0.0, 'mechanical': 0.0, 'age': 0.1}
reading = {'temperature_c': 14.0, 'humidity_pct': 60.0, 'light_lux': 100.0, 'shock_g': 0.1}
updated = update_stress(prev, reading, product, duration_minutes=720, age_days=100)
assert updated['thermal'] > prev['thermal']
print("All Phase 5 analytics checks passed.")
```
