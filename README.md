# Retrogames Reinvented

**English** · [Português](README.pt-BR.md)

Recreations of classic retro games, rebuilt with modern graphics and playable in your browser, on Windows, or as a Python program.

The goal of the project is to take the feel and gameplay of old console and arcade games and rebuild them from scratch with better visuals. Every game in this repository is original code and art. No ROMs or copyrighted assets are included.

## Games

| Game | Play in browser | Play on Windows / Python | Docs |
|------|-----------------|--------------------------|------|
| **EMBERHOLD** — isometric dungeon crawler | [Play now](games/emberhold/) | [Python version](games/emberhold/python/README.md) | [Design notes](docs/EMBERHOLD.md) |
| **SLIPSTREAM** — isometric racing game | [Play now](games/slipstream/) | [Python version](games/slipstream/python/README.md) | [Design notes](docs/SLIPSTREAM.md) |
| **SKY PATH** — River Raid style flight shooter | [Play now](games/skypath/) | [Python version](games/skypath/python/README.md) | [Design notes](docs/SKYPATH.md) |
| **PITFALL REINVENTED** — jungle run with vines | [Play now](games/pitfall/) | [Python version](games/pitfall/python/README.md) | [Design notes](docs/PITFALL.md) |

More games will be added over time. See [Adding a game](docs/ADDING_GAMES.md) for the layout.

## Play in the browser

Open the link in any modern browser on a computer, phone or tablet. No install is needed.

- **Computer:** arrow keys or WASD to move, Space or J to swing, Esc to return to the hero menu.
- **Phone or tablet:** use the on-screen pad (bottom left) and SWING button (bottom right). Landscape works best.

If you are hosting your own copy, GitHub Pages serves the site at `https://<your-username>.github.io/Retrogames-Reinvented/`. See [Publishing on GitHub Pages](#publishing-on-github-pages).

## Play the Python version

Requirements: Windows 10 or later. Nothing else needs to be installed beforehand.

1. Download this repository (green **Code** button, then **Download ZIP**) and unzip it.
2. Open the folder `games/emberhold/python`.
3. Right-click `run-emberhold.ps1` and choose **Run with PowerShell**, or run this in PowerShell from that folder:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\run-emberhold.ps1
   ```

The first run creates a Python 3.12 environment, installs pygame, and asks which version to start. Later runs start faster.

To make a single Windows program (`EMBERHOLD.exe`) that runs without installing anything, see [games/emberhold/python/README.md](games/emberhold/python/README.md#build-a-single-exe).

## Repository layout

```
index.html                  Landing page listing all games (GitHub Pages home)
games/
  emberhold/
    index.html              EMBERHOLD for the web (no install, works offline)
    python/                 EMBERHOLD for Python / Windows
      emberhold_v1.py       First version
      emberhold_v2.py       Hero select, cartoon characters, see-through walls
      emberhold_v3.py       Turning bodies, more enemies, wider corridors
      run-emberhold.ps1     Setup and launcher (lets you pick a version)
      build-emberhold-exe.ps1  Builds a single EMBERHOLD.exe
      requirements.txt
      README.md
  slipstream/
    index.html              SLIPSTREAM for the web
    python/                 SLIPSTREAM for Python / Windows
      slipstream.py         The game
      tracks_data.py        Circuit layouts
      run-slipstream.ps1    Setup and launcher
      build-slipstream-exe.ps1  Builds a single SLIPSTREAM.exe
      requirements.txt
      README.md
  skypath/
    index.html              SKY PATH for the web
    python/                 SKY PATH for Python / Windows
      skypath.py            The game
      run-skypath.ps1       Setup and launcher
      requirements.txt
      README.md
  pitfall/
    index.html              PITFALL REINVENTED for the web
    python/                 PITFALL REINVENTED for Python / Windows
      pitfall.py            The game
      run-pitfall.ps1       Setup and launcher
      requirements.txt
      README.md
docs/
  EMBERHOLD.md              Game design and how the code works
  SLIPSTREAM.md             Racing game design and physics
  SKYPATH.md                Flight shooter design and rules
  PITFALL.md                Jungle run design and rules
  ADDING_GAMES.md           How to add a new game
```

## Publishing on GitHub Pages

The web versions are plain HTML, so GitHub can host them for free:

1. On GitHub, open the repository, then **Settings → Pages**.
2. Under **Build and deployment**, set **Source** to *Deploy from a branch*.
3. Choose branch `main` and folder `/ (root)`, then click **Save**.
4. After about a minute the site is live at `https://<your-username>.github.io/Retrogames-Reinvented/`.

GitHub Pages is free for public repositories. Keep the repository public if you want anyone to play it.

## Requirements

- Browser version: any modern browser (Chrome, Edge, Firefox, Safari), on a computer, phone or tablet.
- Python version: Windows 10 or later. The launcher installs Python 3.12 and pygame for you.

## License

No license has been chosen yet. Until one is added, all rights are reserved by the author.
