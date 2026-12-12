# EMBERHOLD — design and code notes

**English** · [Português](EMBERHOLD.pt-BR.md)

EMBERHOLD is an original isometric dungeon crawler. You pick a hero, go down through a series of procedurally generated floors, fight monsters, and look for the glowing stairs to the next floor. Your light comes from a lantern, and the walls around you hide what's behind them.

It is inspired by the dungeon-crawling genre of 1990s console action games. It shares no code, art, names or levels with any commercial game.

## Versions

| File | What it adds |
|------|--------------|
| `emberhold_v1.py` | First isometric version. One character, basic slimes and skeletons. |
| `emberhold_v2.py` | Hero select (four classes), jointed cartoon characters with idle, walk and attack animation, and walls that turn see-through when they hide a character. |
| `emberhold_v3.py` | Characters turn to face the way they walk. New enemies (goblin, mummy, orc), two-tile-wide corridors, and half-tile-thick walls. |
| `games/emberhold/index.html` | Browser port of v3, in one file, with no libraries. Same heroes, enemies, levels and lighting. Touch controls for phones and tablets. |

The browser version is a JavaScript rewrite of v3. The two should behave the same, but the browser version is a separate copy: a change to one does not change the other.

## Heroes

Each hero has a different balance of health, speed, damage and reach. Hero stats live in a table at the top of each version's code.

| Hero | Health | Speed | Power | Reach | Weapon |
|------|--------|-------|-------|-------|--------|
| Barbarian | 10 | Slow | High | Medium | Axe |
| Magician | 6 | Medium | Low | Long | Staff with blue sparks |
| Dwarf | 10 | Slow | High | Short | Hammer |
| Elf | 7 | Fast | Low | Medium | Dagger, quick attacks |

## Enemies

| Enemy | Appears | Health | Notes |
|-------|---------|--------|-------|
| Slime | Every floor | 3 | Slow, bounces when it moves |
| Goblin | Floor 2 and deeper | 3 | Fast, carries a small knife |
| Skeleton | Floor 3 and deeper | 5 | Rattling bones |
| Mummy | Floor 3 and deeper | 6 | Slow, bandaged, glowing eyes |
| Orc | Floor 4 and deeper | 9 | Heavy club, hits hard |
| Wraith | Floor 4 and deeper | 8 | Floats, hits hard |

Deeper floors add more enemies and make them tougher.

## Controls

| Action | Computer | Phone / tablet |
|--------|----------|----------------|
| Move | Arrow keys or WASD | On-screen pad (bottom left) |
| Attack | Space or J | SWING button (bottom right) |
| Back to hero menu | Esc | MENU (top right) |
| Choose hero | Left / Right or A / D | Tap a hero, tap it again to start |
| Start | Enter or Space | Tap the chosen hero again |
| Try again after death | R | Tap anywhere |

## Levels

Each floor is generated randomly:

1. Rooms of random size are placed where they don't overlap.
2. Each room is joined to the previous one by a corridor. Corridors are two tiles wide.
3. The last room holds the stairs. The first room is where you start.
4. Some room walls get a torch.
5. Enemies are placed in every room except the first.

## How the code works (Python version)

- **Rendering:** pygame. The world is drawn in isometric coordinates, converted to screen coordinates with `iso(x, y)`, and sorted back to front by depth (`x + y`).
- **Walls:** each wall tile is turned into thin slabs on the sides that face open floor. The same slabs are used for drawing and for collision, so what you see is what blocks you.
- **Lighting:** the scene is drawn in full, then multiplied by a light map. The light map is dark ambient colour plus additive glow sprites (lantern, torches, stairs).
- **See-through walls:** a wall that is in front of a character, and close to the lantern, is drawn at reduced opacity.
- **Character animation:** a procedural rig. Limbs are lines with an outline. Idle breathing, a walk cycle and a swing animation are driven by time and state. Bodies turn toward the walking direction smoothly.

## How the code works (browser version)

The browser version is one HTML file with no dependencies:

- **Drawing:** HTML canvas, 2D context. Lighting uses the `lighter` and `multiply` composite modes.
- **Loop:** `requestAnimationFrame`, with the time step capped so a slow frame doesn't teleport the player.
- **Input:** keyboard events, plus pointer events for the on-screen controls. Touch zones are defined near the input code at the bottom of the file.
- **Structure:** `Level`, `Player`, `Enemy`, `Particle` and `Game` classes, with drawing functions for characters and enemies.

## Tuning

Common values are constants near the top of each file:

- Python: `WALL_T` (wall thickness), `CORRIDOR_W` (corridor width), `TURN_SPEED`, `CLASSES`, `ENEMY_TYPES`.
- Browser: the matching constants at the top of the `<script>` block, plus `CLASSES` and `ENEMY_TYPES`.

## Known limits

- The browser version has been tested mainly on desktop. Phone layout and frame rate depend on the device.
- The Windows `.exe` build has not been tested on every Windows setup.
- There is no sound yet.
