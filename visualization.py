"""Shared comparison plots, replayable motion and optional MP4 export."""
import math
import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.patches import Rectangle
from matplotlib.animation import FFMpegWriter, writers
from main import motion, observation_time


def case_label(s, variable, i):
    unit = {'v0': 'm/s', 'mu': '', 'm': 'kg'}[variable]
    return f"{s[variable]:g} {unit}".strip() + (' (reference)' if i == 0 else ' (comparison)')


def embed_figure(parent, fig):
    canvas = FigureCanvasTkAgg(fig, master=parent)
    canvas.get_tk_widget().pack(fill='both', expand=True)
    canvas.draw()
    return canvas


def show_graphs(tabs, cases, variable, out):
    # All three tabs use the same cases, colors and time axis.
    for tab, index, ylabel, filename in [(tabs[1],1,'Position (m)','position'),
            (tabs[2],2,'Speed (m/s)','velocity'),(tabs[3],3,'Energy (J)','energy')]:
        fig = Figure(figsize=(7,5), layout='constrained')
        ax = fig.add_subplot()
        for i,(s,r,data) in enumerate(cases):
            label = case_label(s,variable,i) if len(cases)>1 else "Simulation"
            color = f'C{i%10}'
            style = '-' if i == 0 else ':'
            ax.plot(data[0],data[index],color=color,linestyle=style,
                    label=label + (' KE' if index==3 else ''))
            if index==3:
                ax.plot(data[0],data[4],color=color,linestyle='--' if i<10 else '-.',label=label+' dissipated')
        if index==1:
            ax.axhline(cases[0][0]['length'],color='red',linestyle='--',label='Track limit')
        ax.set(xlabel='Time (s)',ylabel=ylabel,title=ylabel+' vs Time')
        ax.grid(alpha=.3)
        ax.legend(fontsize=8,ncol=2 if len(cases)>5 else 1)
        fig.savefig(out/(filename+'.png'))
        embed_figure(tab,fig)


def motion_scene(cases, variable):
    # One common clock and distance scale for all lanes.
    duration = max(observation_time(r) for s,r,d in cases)
    playback = min(12,max(1,duration))
    clock = np.linspace(0,duration,max(2,round(playback*25)+1))
    histories = [motion(clock,s['m'],s['v0'],s['mu'],s['g'],r) for s,r,d in cases]
    length = cases[0][0]['length']
    extent = max(length,0.1,*(float(h[0][-1]) for h in histories))
    width = extent*.035
    fig = Figure(figsize=(9,max(4,1.2+len(cases)*.65)),layout='constrained')
    ax = fig.add_subplot()
    ax.set(xlim=(-width,extent+width),ylim=(-.65,len(cases)-.25),xlabel='Position (m)',yticks=[])
    ax.axvline(length,color='red',linestyle='--',label='Track limit')
    blocks = []
    labels = []
    for i,(s,r,d) in enumerate(cases):
        y=len(cases)-1-i
        color=f'C{i%10}'
        ax.plot([0,length],[y,y],color='gray',lw=3)
        ax.plot([length,extent],[y,y],color='gray',ls=':',lw=1)
        block=Rectangle((-width/2,y),width,.22,color=color)
        ax.add_patch(block)
        blocks.append(block)
        labels.append(ax.text(.01,y+.28,'',transform=ax.get_yaxis_transform(),fontsize=8,color=color))
    ax.legend(loc='lower right',fontsize=8)
    def update(i):
        for j,((s,r,d),h) in enumerate(zip(cases,histories)):
            x,v,ke,loss,_=h
            blocks[j].set_x(x[i]-width/2)
            status='Stopped' if clock[i]>=r['t_stop'] else 'Sliding'
            if x[i] > length:
                status += ' / beyond track'
            label = case_label(s,variable,j) if len(cases)>1 else 'Simulation'
            labels[j].set_text(f'{label} | x={x[i]:.2f} m | v={v[i]:.2f} m/s | {status}')
        ax.set_title(f'Motion — simulation time {clock[i]:.2f} s')
    update(0)
    return fig,clock,update


def export_video(cases, variable, out):
    if not writers.is_available('ffmpeg'):
        raise RuntimeError('MP4 export requires FFmpeg installed and available on PATH.')
    fig,clock,update=motion_scene(cases,variable)
    FigureCanvasAgg(fig)
    path=out/('motion_comparison.mp4' if len(cases)>1 else 'motion.mp4')
    writer=FFMpegWriter(fps=25,codec='h264',extra_args=['-pix_fmt','yuv420p'])
    with writer.saving(fig,str(path),dpi=90):
        for i in range(len(clock)):
            update(i)
            writer.grab_frame()
    return path


def animate_motion(parent,cases,variable,out):
    fig,clock,update=motion_scene(cases,variable)
    controls = ttk.Frame(parent)
    controls.pack(side='bottom', fill='x')
    canvas=embed_figure(parent,fig)
    timer=canvas.new_timer(interval=40)
    frame=0
    def advance():
        nonlocal frame
        frame += 1
        update(frame)
        canvas.draw()
        if frame >= len(clock) - 1:
            timer.stop()
    def replay():
        nonlocal frame
        timer.stop()
        frame = 0
        update(frame)
        canvas.draw()
        timer.start()
    def video():
        try:
            path=export_video(cases,variable,out)
            messagebox.showinfo('Video saved',str(path.resolve()),parent=parent)
        except (RuntimeError,OSError,ValueError) as error:
            messagebox.showerror('Video export',str(error),parent=parent)
    timer.add_callback(advance)
    ttk.Button(controls,text='Replay',command=replay).pack(side='left')
    ttk.Button(controls,text='Pause',command=timer.stop).pack(side='left')
    ttk.Button(controls,text='Export MP4',command=video).pack(side='left')
    ttk.Label(controls,text='Playback may be time-scaled').pack(side='right')
    replay()
    return timer,controls
