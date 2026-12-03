# Sliding Block Simulator

Install: `python -m pip install -r requirements.txt` <br>
Run: `python main.py` <br>
Tests: `python -m unittest -v` <br>
Build exe: `pyinstaller --onefile --windowed --name SlidingBlock main.py` <br>

Enter the physical parameters and choose a comparison variable (speed, friction or mass). Enter one comparison value different from the reference, or leave blank to disable comparison. Apply runs the main simulation and, if requested, comparison. Reset restores defaults. Replay restarts only the animation.

Both comparison histories use the entered time interval and a common observation end time; exact stopping times are included. A moving frictionless block has no finite stopping time or distance; its animation observes six seconds. Predictions beyond the track limit assume the same surface continues. Energy plots show kinetic and dissipated energy only; residual verifies balance.

Each successful Apply creates a unique timestamped folder with exactly six files: settings.json, summary.csv, simulation.csv, position.png, velocity.png and energy.png. Both cases share the CSV files. Export MP4 adds a video only on request. Reset, Replay and tab changes do not create runs. Existing output folders are not deleted.

Suggested ownership: Member 1 main.py; Member 2 data_logger.py; Member 3 test_main.py; AI-assisted ui.py and visualization.py. Record actual contributions honestly.

## Integrated comparison
Position, Velocity and Energy tabs overlay all cases, including the main input case. Comparison contains only the numerical summary. Motion shows parallel lanes with Replay, Pause and Export MP4. Install FFmpeg and add it to PATH for MP4 export; ordinary animation does not require it. Export runs synchronously and can take time. Playback is scaled to approximately 1–12 seconds. Dotted track extensions represent theoretical motion beyond the available track. One case is shown when comparison is blank; otherwise exactly two distinct cases are supported. Energy curves exclude Total; residual verification is retained.

Unit tests cover physics formulas and required physical edge cases only.
