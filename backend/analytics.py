"""Deterministic prototype calculations, independent of persistence."""
import math
from datetime import date

FACTORS = ('thermal','humidity','light','mechanical','age')

def finite(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError('Values must be finite')
    return number

def risk_tier(score):
    """Map a normalized [0, 1] CPIS score to one of the four operational integrity tiers."""
    score = finite(score)
    if not 0 <= score <= 1:
        raise ValueError('CPIS must be between zero and one')
    if score >= .75:
        return 'intact'
    if score >= .5:
        return 'monitor'
    if score >= .25:
        return 'assess'
    return 'compromised'

def cpis(stresses, weights):
    """Compute Composite Product Integrity Score: 1 - sum(stress_i * weight_i), bounded to [0, 1]."""
    values = [finite(stresses[factor]) for factor in FACTORS]
    coefficients = [finite(weights[factor]) for factor in FACTORS]
    if any(value < 0 or value > 1 for value in values + coefficients):
        raise ValueError('Stress indices and weights must be between zero and one')
    if not math.isclose(sum(coefficients),1,abs_tol=1e-6):
        raise ValueError('Weights must sum to one')
    score = max(0,min(1,1-sum(value*weight for value,weight in zip(values,coefficients))))
    return {'score':score,'tier':risk_tier(score),'formula_version':'V3-BOUNDED-1'}

def mkt(temperatures, durations, activation_energy=83144):
    """Compute Mean Kinetic Temperature (°C) using a log-sum-exp stabilized Arrhenius weighting."""
    energy = finite(activation_energy)
    if not temperatures or len(temperatures) != len(durations) or energy <= 0:
        raise ValueError('MKT needs matching readings, positive durations and activation energy')
    kelvin = [finite(value)+273.15 for value in temperatures]
    duration = [finite(value) for value in durations]
    if min(kelvin) <= 0 or min(duration) <= 0:
        raise ValueError('Temperature must exceed absolute zero and durations must be positive')
    exponents = [-energy/(8.314*temperature) for temperature in kelvin]
    maximum = max(exponents)
    log_mean = maximum + math.log(sum(weight*math.exp(value-maximum) for weight,value in zip(duration,exponents))/sum(duration))
    return -energy/(8.314*log_mean)-273.15

def ersl(expiry, assessed_on, severities, penalty_per_unit=3):
    """Compute Effective Remaining Shelf Life (days), deducting severity-weighted excursion penalties."""
    penalty = finite(penalty_per_unit)
    if penalty < 0:
        raise ValueError('Penalty must be nonnegative')
    weights = {'low':1,'medium':2,'high':4,'critical':8}
    if any(severity not in weights for severity in severities):
        raise ValueError('Unknown severity')
    original = (date.fromisoformat(expiry)-date.fromisoformat(assessed_on)).days
    reduction = sum(weights[severity] for severity in severities)*penalty
    return {'original_remaining_days':original,'penalty_days':reduction,'ersl_days':max(0,original-reduction)}

def sensor_integrity(readings, expected_interval_seconds=600, spike_limit=10):
    """Rule-based review signals, without claiming learned confidence scores."""
    flags = []
    if len(readings) >= 3 and len({reading['temperature_c'] for reading in readings[-3:]}) == 1:
        flags.append('flatline')
    for previous,current in zip(readings,readings[1:]):
        if (current['recorded_at']-previous['recorded_at']).total_seconds() > expected_interval_seconds*2:
            flags.append('gap')
        if abs(current['temperature_c']-previous['temperature_c']) > spike_limit:
            flags.append('spike')
    return sorted(set(flags))

def propagate(origin_batch, links, max_depth=20):
    """Traverse evidence-backed directed exposure links, with cycle protection."""
    if not 1 <= max_depth <= 100:
        raise ValueError('Depth must be between 1 and 100')
    adjacency = {}
    for link in links:
        adjacency.setdefault(link['source'],[]).append(link)
    visited = {origin_batch}
    pending = [(origin_batch,0,[origin_batch])]
    result = []
    for batch_id,depth,path in pending:
        result.append({'batch_id':batch_id,'depth':depth,'path':path})
        if depth == max_depth:
            continue
        for link in adjacency.get(batch_id,[]):
            target = link['target']
            if target not in visited:
                visited.add(target)
                pending.append((target,depth+1,path+[target]))
    return result


def update_stress(previous, reading, product, duration_minutes, age_days):
    """Prototype v1 accumulation with an explicit 24-hour saturation scale."""
    duration = finite(duration_minutes)
    if not 0 < duration <= 1440:
        raise ValueError('Duration must be between zero and 1440 minutes')
    exposure = duration / (60 * 24)
    thermal_excess = max(product['temp_min_celsius'] - reading['temperature_c'], reading['temperature_c'] - product['temp_max_celsius'], 0)
    additions = {
        'thermal': thermal_excess / max(1, product['temp_max_celsius']-product['temp_min_celsius']) * exposure,
        'humidity': max(0,reading['humidity_pct']-product['humidity_max_pct']) / max(1,product['humidity_max_pct']) * exposure,
        'light': max(0,reading['light_lux']-product['light_max_lux']) / max(1,product['light_max_lux']) * exposure,
        'mechanical': max(0,reading['shock_g']-product['vibration_max_g']) / max(.01,product['vibration_max_g']) * exposure,
    }
    result = {factor:min(1,finite(previous[factor])+additions[factor]) for factor in additions}
    result['age'] = max(previous['age'],min(1,max(0,age_days)/product['nominal_shelf_days']))
    return result
