# PITFALL REINVENTED — Python / Windows version

**English** · [Português](README.pt-BR.md)

A jungle run in isometric view. Run to the goal of each of the three stages, dodge rocks, trees, snakes, jaguars and birds, jump over lakes and rivers, and swing across the water on vines.

## Run it (Windows 10 or later)

1. Keep the files in this folder together.
2. Open PowerShell in this folder and run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run-pitfall.ps1
   ```

   Or right-click `run-pitfall.ps1` and choose **Run with PowerShell**.

The first run creates a `venv` folder and installs Python 3.12 and pygame. This can take a few minutes. Later runs start immediately.

### Run it yourself (any system with Python 3.10+)

```bash
python -m venv venv
venv/bin/pip install -r requirements.txt     # Windows: venv\Scripts\pip install -r requirements.txt
venv/bin/python pitfall.py                   # Windows: venv\Scripts\python pitfall.py
```

## Controls

| Key | Action |
|-----|--------|
| Left / Right | Slide across the jungle path. |
| Space | Jump. Press again in the air, in reach of a vine, to grab it. Press Space again on the vine to let go. |
| Enter | Start, or return from the game over and win screens. |
| Esc | Back to the menu. |

## Files

- `pitfall.py`: the game.
- `run-pitfall.ps1`: sets up Python and pygame and starts the game.
- `requirements.txt`: pygame.
