"""Device ids for simulated vehicles (plan item B13b). The source data registers 12 facility telemetry gateways and 183 facility
incident loggers but no device on any vehicle, so each vehicle is given one data logger: an ASSUMPTION, stated in
docs/enhancement/06_generator_parameters.md and the E15 pre-registration. database/mysql/008_devices.sql builds the same ids in SQL
(CONCAT('DEV-VLOG-', LPAD(vehicle_id, 3, '0'))); keep the two in step."""


def vehicle_logger_id(vehicle_id):
    v = str(vehicle_id)
    return f'DEV-VLOG-{int(v):03d}' if v.isdigit() else f'DEV-VLOG-{v}'


def rogue_device_id(seed, step):
    """Id shown by a substitute device that is not in any registry (variant U of E15). Deterministic for replays."""
    return f'DEV-X-{int(seed) % 100000:05d}-{int(step):03d}'
