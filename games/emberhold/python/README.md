# EMBERHOLD — Python / Windows version

**English** · [Português](README.pt-BR.md)

Three versions of the game are included. Each is a single Python file, and the launcher lets you choose one.

| File | Version |
|------|---------|
| `emberhold_v1.py` | First version |
| `emberhold_v2.py` | Hero select, cartoon characters, see-through walls |
| `emberhold_v3.py` | Turning bodies, goblins, mummies, orcs, wider corridors (latest) |

## Run it (Windows 10 or later)

1. Keep this folder together (all files in `python/`).
2. Open PowerShell in this folder and run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run-emberhold.ps1
   ```

   Or right-click `run-emberhold.ps1` and choose **Run with PowerShell**.

3. Type the number of the version you want and press Enter.

The first run creates a `venv` folder and installs Python 3.12 and pygame. This can take a few minutes. Later runs start immediately.

### Run it yourself (any system with Python 3.12)

```bash
python -m venv venv
venv/bin/pip install -r requirements.txt     # on Windows: venv\Scripts\pip install -r requirements.txt
venv/bin/python emberhold_v3.py              # on Windows: venv\Scripts\python emberhold_v3.py
```

Use Python 3.10 or later. The launcher uses 3.12 because pygame has prebuilt packages for it.

## Build a single exe

This creates `dist\EMBERHOLD.exe`. The file includes Python and pygame, so it runs on Windows 10 or later (64-bit) without installing anything.

1. Run `run-emberhold.ps1` once, so the `venv` folder exists.
2. Run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\build-emberhold-exe.ps1
   ```

3. Copy `dist\EMBERHOLD.exe` anywhere and double-click it.

The build script packages `emberhold_v3.py`. To package another version, change the file name at the top of `build-emberhold-exe.ps1`.

## Controls

| Action | Keys |
|--------|------|
| Move | Arrow keys or WASD |
| Attack | Space or J |
| Hero menu | Esc |
| Choose hero | Left / Right (or A / D), Enter or Space to start |
| Try again after death | R |

## Troubleshooting

- **"running scripts is disabled"**: start PowerShell with `-ExecutionPolicy Bypass`, as shown above.
- **Dependency install fails**: make sure you have an internet connection. The launcher installs only prebuilt packages, so a failure usually means the network blocked the download.
- **Window opens and closes immediately**: run `venv\Scripts\python emberhold_v3.py` in PowerShell to see the error message.
