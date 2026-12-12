# SLIPSTREAM — Python / Windows version

**English** · [Português](README.pt-BR.md)

An isometric racing game with ten cars, five teams and four circuits: Interlagos, Monza, Suzuka and Silverstone.

## Run it (Windows 10 or later)

1. Keep the files in this folder together.
2. Open PowerShell in this folder and run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run-slipstream.ps1
   ```

   Or right-click `run-slipstream.ps1` and choose **Run with PowerShell**.

The first run creates a `venv` folder and installs Python 3.12 and pygame. This can take a few minutes. Later runs start immediately.

### Run it yourself (any system with Python 3.10+)

```bash
python -m venv venv
venv/bin/pip install -r requirements.txt     # Windows: venv\Scripts\pip install -r requirements.txt
venv/bin/python slipstream.py                # Windows: venv\Scripts\python slipstream.py
```

## Build a single exe

1. Run `run-slipstream.ps1` once, so the `venv` folder exists.
2. Run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\build-slipstream-exe.ps1
   ```

3. Copy `dist\SLIPSTREAM.exe` anywhere and double-click it.

## Controls

| Action | Keys |
|--------|------|
| Steer | Left / Right, or A / D |
| Gas | Up, or W. Letting go of the gas brakes the car. |
| Menu (during a race) | Esc |
| Choose in the menu | Up / Down to move, Left / Right to change, Enter to start |
| After the race | Enter for the menu, R to race again |

## Files

- `slipstream.py`: the game (physics, AI, race logic, drawing, menus).
- `tracks_data.py`: circuit layouts. Edit these to change or add tracks.
- `run-slipstream.ps1`, `build-slipstream-exe.ps1`, `requirements.txt`: setup and packaging.

## Troubleshooting

- **"running scripts is disabled"**: start PowerShell with `-ExecutionPolicy Bypass`, as shown above.
- **The window opens and closes at once**: run `venv\Scripts\python slipstream.py` in PowerShell to see the error.
