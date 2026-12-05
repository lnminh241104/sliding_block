import tkinter as tk
from tkinter import ttk, messagebox
import math
import numpy as np
from main import DEFAULTS, comparison_values, comparison_cases, format_value
from data_logger import save_run
from visualization import show_graphs, animate_motion

def show_summary(parent, cases):
    # Display the same results for one or two cases.
    names = ('Reference', 'Comparison')[:len(cases)]
    ttk.Label(parent, text='Simulation Summary', font=('TkDefaultFont', 14, 'bold')).pack(anchor='w', padx=12, pady=10)
    columns = ('parameter', *names)
    table = ttk.Treeview(parent, columns=columns, show='headings', height=20)
    for key in columns:
        table.heading(key, text=key.title())
        table.column(key, width=260 if key == 'parameter' else 150, anchor='w' if key == 'parameter' else 'center')
    body = table
    scroll = ttk.Scrollbar(parent, orient="vertical", command=body.yview)
    body.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    table.pack(fill='both', expand=True, padx=12, pady=5)
    rows = []
    for s, r, data in cases:
        t, x, v, ke, loss, residual = data
        error = float(np.max(np.abs(residual)))
        agreement = ('PASS' if math.isclose(r['d_stop'], r['d_energy'], abs_tol=1e-8) else 'FAIL') if math.isfinite(r['d_stop']) else 'N/A (no stop)'
        rows.append([
            f"{s['m']:g} kg", f"{s['v0']:g} m/s", f"{s['mu']:g}",
            f"{r['force']:.3f} N", format_value(r['t_stop'], 's'),
            format_value(r['d_stop'], 'm'), f"{loss[-1]:.3f} J",
            'PASS' if r['passed'] else 'FAIL', f"{r['v_max']:.3f} m/s",
            format_value(r['d_energy'], 'm'), agreement,
            f"{r['ke0']-ke[-1]:.3f} J", f"{loss[-1]:.3f} J",
            f"{error:.3e} J", 'PASS' if error < 1e-8 else 'FAIL'
        ])
    labels = ['Mass', 'Initial speed', 'Friction coefficient', 'Friction force (while sliding)',
              'Stopping time', 'Stopping distance (force method)', 'Dissipated energy / internal energy increase',
              'Track check', 'Maximum safe speed', 'Stopping distance (energy method)',
              'Distance method agreement', 'Kinetic energy decrease', 'Work against friction',
              'Maximum energy residual', 'Energy balance']
    table.tag_configure('section', background='#e5e5e5', foreground='#222222')
    for i, label in enumerate(labels):
        if i in (0,3,7,9,11):
            table.insert('', 'end', values=({0:'INPUTS',3:'MOTION RESULTS',7:'TRACK CHECKER',9:'DISTANCE VERIFICATION',11:'ENERGY VERIFICATION'}[i],), tags=('section',))
        table.insert('', 'end', values=(label, *(row[i] for row in rows)))
    ttk.Label(parent, text='Energy values are evaluated at the end of observation. No stop means no finite stopping distance.', wraplength=650).pack(anchor='w', padx=12, pady=8)


def launch():
    root = tk.Tk()
    root.title("Sliding Block Simulator")
    root.geometry("1150x800")
    panel = ttk.Frame(root, padding=12)
    panel.pack(side="left", fill="y")
    entries = create_inputs(panel)
    results = tk.StringVar(value="Enter parameters and click Apply.")
    notebook = ttk.Notebook(root)
    notebook.pack(side="right", fill="both", expand=True, padx=10, pady=10)
    tabs = []
    for name in ("Motion", "Position", "Velocity", "Energy", "Summary"):
        tab = ttk.Frame(notebook)
        notebook.add(tab, text=name)
        tabs.append(tab)
    comparison_form = ttk.LabelFrame(panel, text='Comparison Settings (Optional)', padding=6)
    comparison_form.pack(fill='x', pady=5)
    modes = {'Initial speed':'v0', 'Friction coefficient':'mu', 'Mass':'m'}
    mode = tk.StringVar(value='Initial speed')
    ttk.Combobox(comparison_form, textvariable=mode, values=list(modes), state='readonly').pack(fill='x')
    ttk.Label(comparison_form, text='Comparison value').pack(anchor='w')
    values_entry = ttk.Entry(comparison_form)
    values_entry.pack(fill='x')
    comparison_body = tabs[4]
    animation = None

    def clear_plots():
        nonlocal animation
        if animation is not None:
            animation[0].stop()
        animation = None
        for tab in tabs:
            for widget in tab.winfo_children():
                widget.destroy()

    def apply():
        nonlocal animation
        try:
            settings = {}
            for key, entry in entries.items():
                settings[key] = float(entry.get())
            variable = modes[mode.get()]
            values = comparison_values(settings, variable, values_entry.get())
            cases = comparison_cases(settings, variable, values)
            settings["end_time"] = float(cases[0][2][0][-1])
            out = save_run(settings, cases, variable)
            clear_plots()
            results.set("Simulation saved. See Summary for results.")
            show_graphs(tabs, cases, variable, out)
            animation = animate_motion(tabs[0], cases, variable, out)
            show_summary(comparison_body, cases)
            notebook.select(tabs[0])
        except (ValueError, OverflowError, OSError, ZeroDivisionError) as error:
            messagebox.showerror("Simulation error", str(error), parent=root)

    def reset():
        clear_plots()
        for key, entry in entries.items():
            entry.delete(0, tk.END)
            entry.insert(0, str(DEFAULTS[key]))
        values_entry.delete(0, tk.END)
        mode.set("Initial speed")
        notebook.select(tabs[0])
        results.set("Defaults restored. Click Apply to simulate.")

    def close():
        clear_plots()
        root.destroy()

    buttons = ttk.Frame(panel)
    buttons.pack(fill="x", pady=10)
    ttk.Button(buttons, text="Apply", command=apply).pack(side="left", expand=True, fill="x")
    ttk.Button(buttons, text="Reset", command=reset).pack(side="left", expand=True, fill="x")
    ttk.Label(panel, textvariable=results, justify="left").pack(anchor="w")
    root.protocol("WM_DELETE_WINDOW", close)
    root.mainloop()


def create_inputs(parent):
    # Create one labeled entry for each physical parameter.
    form = ttk.LabelFrame(parent, text="Input Parameters", padding=10)
    form.pack(fill="x")
    labels = ["Mass (kg)", "Initial speed (m/s)", "Friction coefficient", "Gravity (m/s²)", "Track length (m)", "Time interval (s)"]
    entries = {}
    for row, (key, label) in enumerate(zip(DEFAULTS, labels)):
        ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", pady=3)
        entry = ttk.Entry(form, width=16)
        entry.insert(0, str(DEFAULTS[key]))
        entry.grid(row=row, column=1, padx=10, pady=3)
        entries[key] = entry
    return entries
