# SKY PATH — Python / Windows version

**English** · [Português](README.pt-BR.md)

A River Raid style flight shooter in isometric view. Fly the diagonal path, switch between two floors, refuel over depots at the matching floor, shoot down MiGs, missiles and bombers, and land on the strip or the carrier.

## Run it (Windows 10 or later)

1. Keep the files in this folder together.
2. Open PowerShell in this folder and run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run-skypath.ps1
   ```

   Or right-click `run-skypath.ps1` and choose **Run with PowerShell**.

The first run creates a `venv` folder and installs Python 3.12 and pygame. This can take a few minutes. Later runs start immediately.

### Run it yourself (any system with Python 3.10+)

```bash
python -m venv venv
venv/bin/pip install -r requirements.txt     # Windows: venv\Scripts\pip install -r requirements.txt
venv/bin/python skypath.py                   # Windows: venv\Scripts\python skypath.py
```

## Controls

| Key | Action |
|-----|--------|
| Left / Right | Choose a plane in the menu. In the game, slide left or right. |
| Up / Down | Switch to the high or low floor. |
| Space | Cannon (hold to fire). |
| X | Homing missile (limited ammo). |
| Enter | Start, or return from the game over and win screens. |
| Esc | Back to the menu. |

## Files

- `skypath.py`: the game.
- `run-skypath.ps1`: sets up Python and pygame and starts the game.
- `requirements.txt`: pygame.
