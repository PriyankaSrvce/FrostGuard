"""Every generator parameter, with its basis. status: sourced | fitted | assumption.
'assumption' means no citable value was found; it is bounded by data or spec where stated and its effect is
reported in experiment E2 (sensitivity). Do not change a value without updating basis and date."""

P = {}
def add(key, value, unit, status, basis, date='2026-12-15'):
    if status == 'assumption' and 'citable' not in basis:
        basis += ' ASSUMPTION: no citable source obtained; a modelling choice, so conclusions that depend on it are reported with sensitivity (E2).'
    P[key] = dict(value=value, unit=unit, status=status, basis=basis, date=date)

# --- sampling -----------------------------------------------------------------------------------------------
add('sample_interval_min', 10, 'min', 'sourced',
    'CDC: continuous digital data logger recording at least every 30 minutes (Pink Book ch.5; Vaccine Storage and Handling Toolkit). 10 min is within that cap and equals the existing app default (backend/app.py).')
# --- temperature control ------------------------------------------------------------------------------------
add('setpoint', 'midpoint of product range', '°C', 'fitted',
    'E1: normal V3 readings average 4.998 °C for 2-8 °C products and -17.509 °C for bOPV (-20 to -15), i.e. the range midpoints.')
add('normal_temp_sd', 0.58, '°C', 'fitted', 'E1: SD of normal V3 readings 0.578 (2-8 °C) and 0.595 (bOPV); band 4-6 °C.')
add('control_tau_min', 30, 'min', 'assumption',
    'Autocorrelation time of in-range temperature. Bound from E1: V3 lag-1 ACF at 3 h is -0.013 to 0.014, so tau cannot be much above ~40 min (exp(-180/40)=0.011). Lower bound: logger interval.')
add('ambient_mean_c', 30, 'degC', 'assumption', 'Indian plains, January-June trips; no citable source obtained. Varied 25-40 in E2 sensitivity.')
add('ambient_daily_amplitude_c', 6, 'degC', 'assumption', 'Day/night swing; no citable source obtained.')
add('box_tau_h', {'high': 106.0, 'medium': 35.0, 'low': 12.0}, 'h', 'assumption',
    'Newton warming time constant with cooling off. "high" is fitted to the WHO PQS E004/VC01 minimum for a short-range vaccine carrier (cold life 15 h at +43 °C, threshold +10 °C, start +5 °C: tau = 15/ln(38/33)); medium and low are one third and about one tenth of it. Ratios are assumptions. A van body with cooling off is not a passive carrier, so real warming may be faster.')
add('door_inflow_tau_h', 1.0, 'h', 'assumption', 'Extra heat exchange with ambient while the door is open.')
# --- other sensors ------------------------------------------------------------------------------------------
add('humidity_normal', {'low': 35.0, 'high': 52.0}, '%', 'fitted', 'E1: normal V3 humidity is uniform 35-52 %, lag-1 ACF -0.017.')
add('light_normal', {'low': 0.0, 'high': 20.0}, 'lux', 'fitted', 'E1: normal V3 light is uniform 0-20 lux.')
add('shock_normal', {'low': 0.02, 'high': 0.30}, 'g', 'fitted', 'E1: normal V3 shock is uniform 0.02-0.30 g.')
add('door_open_light_lux', {'low': 90.0, 'high': 300.0}, 'lux', 'fitted', 'E1: V3 excursion light 90-300 lux.')
add('road_shock_rate_per_h', 0.5, '1/h', 'assumption', 'Rare road bumps above background; heavy-tailed magnitude.')
add('road_shock_scale_g', 0.5, 'g', 'assumption', 'Pareto scale for bump magnitude (shape 2.5, capped at 4 g, V3 max 3.49 g).')
add('accident_shock_g', {'low': 2.0, 'high': 4.0}, 'g', 'fitted', 'E1: V3 excursion shocks reach 3.49 g.')
# --- movement -----------------------------------------------------------------------------------------------
add('road_speed_kmh_median', 35.0, 'km/h', 'fitted',
    'E1: V3 shipment durations are whole hours 4-36 and unrelated to distance (implied speed 6.6-171 km/h), so only the median (35.2 km/h on great-circle distance) is used; duration is derived from distance and speed.')
add('road_speed_sigma', 0.2, 'log-sd', 'assumption', 'Trip-to-trip variation of average speed.')
add('road_circuity', 1.3, 'ratio', 'assumption', 'Road length / great-circle distance; typical 1.2-1.4, no citable source obtained.')
add('planned_stop_every_h', 4.0, 'h', 'assumption', 'Driver rest stop.')
add('planned_stop_min', 20.0, 'min', 'assumption', 'Driver rest stop length.')
add('unplanned_stop_rate_per_h', 0.05, '1/h', 'assumption', 'Poisson; traffic and checkpoints. E6 re-derives limits from the resulting distribution.')
add('unplanned_stop_median_min', 10.0, 'min', 'assumption', 'Lognormal, sigma 0.6.')
add('door_open_rate_per_h_transit', 0.02, '1/h', 'assumption', 'Poisson; doors are normally closed in transit.')
add('door_open_min', 2.0, 'min', 'assumption', 'Length of a routine opening.')
add('gps_noise_m', 4.0, 'm', 'assumption', 'Per-axis receiver error; consumer GPS is typically a few metres in open sky.')
add('lateral_wander_km', {'sd': 0.15, 'tau_h': 1.0}, 'km', 'assumption', 'Road does not follow the straight line between facilities; this is a simplification, route geometry is simulated.')
# --- scenarios ----------------------------------------------------------------------------------------------
add('scenario_mix', {'normal': 0.40, 'cooling_failure': 0.10, 'door_tamper': 0.10, 'route_deviation': 0.10, 'signal_silence': 0.08,
                      'frozen_sensor': 0.08, 'replay': 0.06, 'location_spoof': 0.04, 'accident': 0.04}, 'share', 'assumption',
    'Chosen to give enough examples of each class for training and testing; it is not a claim about real-world frequency.')
add('attack_onset_fraction', {'low': 0.2, 'high': 0.7}, 'of trip', 'assumption', 'Onset uniformly inside the trip so each attack has normal data before it.')
add('attack_duration_min', {'low': 40.0, 'high': 180.0}, 'min', 'assumption', 'Uniform; unseen variants are held out in experiments (E3-E5).')
add('deviation_offset_km', {'low': 8.0, 'high': 40.0}, 'km', 'assumption', 'Detour distance, uniform.')

def value(key):
    return P[key]['value']

add('cooling_failure_duration_min', {'low': 120.0, 'high': 480.0}, 'min', 'assumption', 'Uniform; long enough for medium-insulation vehicles to cross the product limit (the vehicle table has no low rating).')
add('door_tamper_duration_min', {'low': 15.0, 'high': 60.0}, 'min', 'assumption', 'Door held open at an unplanned stop.')
add('accident_stop_min', {'low': 20.0, 'high': 60.0}, 'min', 'assumption', 'Stop after an accident shock.')
add('location_spoof_offset_km', {'low': 50.0, 'high': 200.0}, 'km', 'assumption', 'Reported position jumps by an impossible distance.')
add('replay_lag_steps', 36, 'samples', 'assumption', 'Replayed readings come from 6 hours earlier in the same trip.')
add('min_attack_trip_h', 4.0, 'h', 'assumption', 'Trips estimated shorter than this are always normal, so an attack can unfold inside the trip.')
add('logger_resolution_c', 0.1, 'degC', 'assumption', 'Observed temperature is rounded to this step, as a digital logger would report it, so unchanged readings occur naturally. Typical logger display resolution; no citable source obtained.')
add('dropout_rate_per_h', 0.1, '1/h', 'assumption', 'Benign short signal losses (tunnels, coverage), Poisson. Added in 1.1.0 so silence detection has realistic false alarms.')
add('dropout_mean_samples', 1.5, 'samples', 'assumption', 'Benign dropout length, 1 + geometric; mean in samples.')
# --- live simulation only (Phase 6, synthetic/live.py); not used by the batch generator, so stored trips are unchanged ---
add('long_delay_min', {'low': 180.0, 'high': 360.0}, 'min', 'assumption',
    'Forced stop with cooling working (traffic jam, checkpoint, breakdown). Chosen so the stop is well past the E6 long-stop limit (40-50 min) and visible in a demo; no citable source obtained.', '2026-12-16')
add('power_cut_min', {'low': 60.0, 'high': 240.0}, 'min', 'assumption',
    'Vehicle power lost: the refrigeration unit and the telematics gateway (GPS, mobile link) stop; the data logger keeps recording on its own battery, as standalone loggers do, and its readings are sent when power returns. Duration: no citable source obtained.', '2026-12-16')
