"""Save one complete simulation per successful Apply."""
import csv
import json
import math
from datetime import datetime
from pathlib import Path


def write_csv(path, header, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def summary_values(settings, result, data):
    t, x, v, ke, loss, residual = data
    error = float(max(abs(residual)))
    stopped = math.isfinite(result['t_stop'])
    return {
        'Mass (kg)': settings['m'],
        'Initial speed (m/s)': settings['v0'],
        'Friction coefficient': settings['mu'],
        'Friction force (N)': result['force'],
        'Initial acceleration (m/s²)': result['acceleration'],
        'Stopping time (s)': result['t_stop'] if stopped else 'No stop',
        'Force-based distance (m)': result['d_stop'] if stopped else 'No stop',
        'Energy-based distance (m)': result['d_energy'] if stopped else 'No stop',
        'Distance agreement': ('PASS' if math.isclose(result['d_stop'], result['d_energy'], abs_tol=1e-8) else 'FAIL') if stopped else 'N/A',
        'Track check': 'PASS' if result['passed'] else 'FAIL',
        'Maximum safe speed (m/s)': result['v_max'],
        'Observation end (s)': float(t[-1]),
        'Initial kinetic energy (J)': result['ke0'],
        'Final kinetic energy (J)': float(ke[-1]),
        'Kinetic energy decrease (J)': float(result['ke0']-ke[-1]),
        'Work against friction (J)': float(loss[-1]),
        'Internal energy increase (J)': float(loss[-1]),
        'Maximum energy residual (J)': error,
        'Energy balance': 'PASS' if error < 1e-8 else 'FAIL',
    }


def save_run(settings, cases, variable, root='outputs'):
    # A unique timestamp preserves previous runs, even with identical inputs.
    stamp = datetime.now().astimezone()
    out = Path(root) / stamp.strftime('%Y-%m-%d_%H-%M-%S_%f')
    out.mkdir(parents=True, exist_ok=False)
    names = ['Reference', 'Comparison'][:len(cases)]
    saved = dict(settings, run_time=stamp.isoformat(),
                 observation_end=float(cases[0][2][0][-1]),
                 comparison={'parameter': variable, 'value': cases[1][0][variable]} if len(cases)==2 else None)
    (out/'settings.json').write_text(json.dumps(saved, indent=4, allow_nan=False), encoding='utf-8')
    summaries = [summary_values(s,r,d) for s,r,d in cases]
    write_csv(out/'summary.csv', ['Parameter', *names],
              ([key, *(s[key] for s in summaries)] for key in summaries[0]))
    # Store both histories in one CSV, with a case label on every row.
    write_csv(out/'simulation.csv', ['Case','Time (s)','Position (m)','Speed (m/s)',
              'Kinetic energy (J)','Dissipated energy (J)','Residual (J)'],
              ((name, *row) for name, (_,_,data) in zip(names,cases) for row in zip(*data)))
    return out
