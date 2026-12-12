# Adding a game

**English** · [Português](ADDING_GAMES.pt-BR.md)

Each game lives in its own folder under `games/`, with the web version at the top and any desktop versions in a subfolder.

```
games/
  your-game/
    index.html          The browser version: one self-contained file, no internet needed
    python/             Optional: desktop or Python version
      your_game.py
      requirements.txt
      run-your-game.ps1
      README.md
```

## Steps

1. **Create the folder** `games/your-game/` using lowercase words joined by hyphens.
2. **Build the browser version** as a single `index.html`. Keep scripts and styles inline so the file works offline and on GitHub Pages.
3. **Add the desktop version** (optional) in `games/your-game/python/`. Copy the launcher and build scripts from EMBERHOLD and change only the file names. Keep the launcher relative to its own folder so it works from any location.
4. **Add a README** for the game's folder, with controls and run steps.
5. **Add a design note** in `docs/`, named after the game (for example `docs/YOUR-GAME.md`).
6. **Add a card** to the root `index.html`. Copy an existing `<a class="card">` block and change the title, description and link. Remove the "Coming soon" card when a real game takes its place.
7. **Add a row** to the Games table in the root `README.md`.

## Rules

- Original code and art only. Do not add ROMs, copyrighted sprites, music or names from commercial games.
- Each game must work with no build step for the browser version.
- Keep the web version and the desktop version in sync when you change shared rules, or note the difference in the game's README.
