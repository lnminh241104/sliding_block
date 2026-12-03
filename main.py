import math
import numpy as np

DEFAULTS = dict(m=.5, v0=4., mu=.2, g=9.8, length=5., dt=.1)

def calculate(m, v0, mu, g, length):
    # Validate the physical parameters before calculating.
    if not all(math.isfinite(x) for x in (m, v0, mu, g, length)):
        raise ValueError('Inputs must be finite.')
    for value, name, positive in [(m, 'Mass', True), (g, 'Gravity', True),
                                  (v0, 'Speed', False), (mu, 'Friction', False),
                                  (length, 'Track length', False)]:
        if value < 0 or (positive and value == 0):
            raise ValueError(name + (' must be positive.' if positive else ' cannot be negative.'))
    # Kinetic friction acts only while the block is moving.
    force = mu * m * g if v0 > 0 else 0.0
    ke0 = 0.5 * m * v0**2
    # Handle rest first to avoid division by zero.
    if v0 == 0:
        t_stop = d_stop = d_energy = 0.0
    elif mu == 0:
        t_stop = d_stop = d_energy = math.inf
    else:
        t_stop = v0 / (mu * g)
        d_stop = v0**2 / (2 * mu * g)
        d_energy = ke0 / force
    return dict(force=force, acceleration=-force/m,
                t_stop=t_stop, d_stop=d_stop, d_energy=d_energy,
                ke0=ke0, passed=d_stop <= length,
                v_max=math.sqrt(2 * mu * g * length))


def motion(t, m, v0, mu, g, result):
    # Freeze the motion at the stopping time; never allow reverse motion.
    moving_time = np.minimum(t, result['t_stop'])
    v = np.maximum(v0 - mu * g * moving_time, 0)
    v = np.where(t >= result['t_stop'], 0.0, v)
    x = v0 * moving_time - 0.5 * mu * g * moving_time**2
    # Friction converts kinetic energy into internal energy.
    ke = 0.5 * m * v**2
    loss = result['force'] * x
    residual = result['ke0'] - ke - loss
    return x, v, ke, loss, residual


def simulate(m, v0, mu, g, length, end_time, dt, result=None):
    # Reuse the calculated stopping time if it is already available.
    if result is None:
        result = calculate(m, v0, mu, g, length)
    if not all(math.isfinite(x) and x > 0 for x in (end_time, dt)):
        raise ValueError('Time and interval must be positive.')
    if end_time / dt > 1000000:
        raise ValueError('Too many time samples.')
    # Sample at the requested interval and include the final time.
    t = np.append(np.arange(0, end_time, dt), end_time)
    if 0 < result['t_stop'] < end_time:
        t = np.unique(np.append(t, result['t_stop']))
    x, v, ke, loss, residual = motion(t, m, v0, mu, g, result)
    return t, x, v, ke, loss, residual


def format_value(value, unit):
    return 'No stop' if math.isinf(value) else f'{value:.3f} {unit}'


def parse_list(text):
    values = [float(item.strip()) for item in text.split(',')]
    if len(values) > 20 or any(not math.isfinite(v) or v < 0 for v in values):
        raise ValueError('Use up to 20 finite, non-negative values per list.')
    return values


def compare_settings(m, speeds, frictions, g, length):
    rows = []
    for speed in speeds:
        for mu in frictions:
            r = calculate(m, speed, mu, g, length)
            rows.append((speed, mu, r['force'], r['t_stop'], r['d_stop'], r['ke0'],
                         r['ke0'] if mu > 0 else 0.0, 'PASS' if r['passed'] else 'FAIL'))
    return rows


def prepare_simulation(settings):
    # Calculate and validate before opening any plot windows.
    m, v0, mu, g, length, dt = (settings[k] for k in DEFAULTS)
    r = calculate(m, v0, mu, g, length)
    end_time = observation_time(r) + (1 if math.isfinite(r['t_stop']) else 0)
    settings['end_time'] = end_time
    data = simulate(m, v0, mu, g, length, end_time, dt, r)
    return r, data


def observation_time(result):
    # A frictionless moving block never stops; observe it for six seconds.
    return 6.0 if math.isinf(result['t_stop']) else result['t_stop']


def main():
    import sys
    sys.modules["main"] = sys.modules[__name__]
    from ui import launch
    launch()




def comparison_values(settings, variable, text):
    # Compare the reference with exactly one different value.
    if variable not in ('v0', 'mu', 'm'):
        raise ValueError('Unknown comparison parameter.')
    reference = settings[variable]
    try:
        if not text.strip():
            return []  # Blank input disables comparison.
        value = float(text.strip())
    except ValueError:
        raise ValueError('Enter exactly one numeric comparison value.') from None
    if not math.isfinite(value) or value < 0 or (variable == 'm' and value == 0):
        raise ValueError('Comparison value must be finite and non-negative; mass must be positive.')
    if value == reference:
        raise ValueError('Comparison value must differ from the reference. Enter a different value.')
    return [reference, value]


def comparison_cases(settings, variable, values):
    # Change one parameter at a time and share the observation clock.
    if variable not in ('v0', 'mu', 'm'):
        raise ValueError('Unknown comparison parameter.')
    if not values:
        # No comparison: return only the reference simulation.
        reference = {k: settings[k] for k in DEFAULTS}
        r, data = prepare_simulation(reference)
        return [(reference, r, data)]
    if len(values) != 2 or values[0] != settings[variable] or values[0] == values[1]:
        raise ValueError('Exactly two distinct cases are required, starting with the reference.')
    cases = []
    for value in values:
        s = {k: settings[k] for k in DEFAULTS}
        s[variable] = value
        r = calculate(*(s[k] for k in ('m','v0','mu','g','length')))
        cases.append((s, r))
    end = max(observation_time(r) for s,r in cases) + 1
    # Use the requested time interval for both histories.
    return [(s,r,simulate(s['m'],s['v0'],s['mu'],s['g'],s['length'],end,s['dt'],r)) for s,r in cases]

if __name__ == "__main__":
    main()
