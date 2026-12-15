# SKY PATH — design and code notes

**English** · [Português](SKYPATH.pt-BR.md)

SKY PATH is an original River Raid style flight shooter in isometric view. You fly a jet along a diagonal path from bottom-left to top-right, switch between two floors, refuel over depots at the right floor, and fight your way to a landing.

## Planes

Choose one at the start:

| Plane | Hull | Fuel | Missiles | Detected at |
|-------|------|------|----------|-------------|
| F-14 Tomcat | 120 | 100 | 6 | 300 m |
| F-16 Fighting Falcon | 100 | 90 | 4 | 320 m |
| F-22 Raptor | 130 | 110 | 8 | 220 m |

"Detected at" is how close enemies must be before they open fire. The F-22 is stealthier, so it is harder to see.

## Controls

- **Up / Down:** switch to the high floor (42 m) or the low floor (12 m). The plane changes floors at 22 m/s.
- **Left / Right:** slide sideways across the path (55–70 m/s, depending on the plane).
- **Fire (cannon):** hold to fire along the path at the plane's floor. Shots hit enemies on the same floor.
- **Missile:** a homing missile that locks onto the nearest enemy ahead. Limited ammo.
- **Browser:** the on-screen pads in the bottom corners (floor and slide on the left, FIRE and MISSILE on the right) appear on touch screens.

The plane sits halfway between the bottom-left corner and the centre of the screen. The landscape scrolls past it.

## Flight and speed

- The plane takes off from the start runway and accelerates to 140 m/s (504 km/h).
- Speed is fixed in the air, with one exception: on the last 600 m of each level, the plane slows to 60 m/s. This is the landing approach.

## Survival

- **Hull:** hits from enemy fire, missiles, bombs and collisions reduce it. Zero hull crashes the plane.
- **Fuel:** drains at 1 unit per second in the air. Zero fuel crashes the plane.
- **Missiles:** limited ammo shown on the HUD.
- **Lives:** you start with three planes. A crash restarts the current level. The score carries over.

## Refuelling

Depots scroll toward you every 430 m, in the high or low lane. A cyan (high) or orange (low) line shows the floor each depot refuels at.

- Fly over a depot at the matching floor to refuel at 40 fuel per second while you pass.
- At the wrong floor the depot does nothing, and the plane takes no damage.
- Depots are harmless to fly over. Shots fired at the low floor (cannon, or a missile flying low) can destroy a depot, and a destroyed depot cannot refuel the plane. High-floor shots pass over depots.

## Ground buildings

On the desert and forest levels, buildings stand on the path about every 260 m, in random lanes across the path. They are 20 m tall. A plane on the low floor that flies into one crashes. A plane on the high floor passes over them. Buildings cannot be destroyed.

## Enemies

| Enemy | Behaviour |
|-------|-----------|
| MiG fighter | Flies toward you at 80 m/s, weaves across the path, and fires cannon bursts. One hit kills it. |
| Bomber | Slow, three hits to destroy. Drops bombs that fall to the ground. Bombs hurt only planes on the low floor. |
| Homing missile | Chases you at 230 m/s for up to 9 seconds. Can be shot down. |

Enemies are always spawned ahead of the plane and come toward it. Spawn rates fall as levels get harder, and the water level has the highest rate.

## Levels

1. **Desert:** runway start and finish, sand, cacti.
2. **Forest:** trees on every tile, a longer strip.
3. **Carrier:** the sea, with the aircraft carrier as the landing strip. Landing tolerance is tighter here.

Each level starts with the plane on the ground and ends with a landing.

## Landing

A landing counts only if all of these are true when the plane reaches the strip:

- The plane is on the low floor and level (not climbing or descending).
- The plane is slow enough (80 m/s or less). The plane slows down on its own over the last 600 m, so you land by timing your approach.
- The plane is within 8 m of the strip centreline (6 m on the carrier).

If the plane reaches the end of the strip without landing, it crashes.

## Scoring

- MiG: 150. Bomber: 400. Homing missile: 100. Depot: 50.
- Landing bonus: 500 + 2 × hull + 3 × fuel left.

## Code notes

- The Python version (`games/skypath/python/skypath.py`) uses pygame.
- The browser version (`games/skypath/index.html`) is a single-file canvas game with the same rules.
- Physics runs in two substeps per frame, at 120 steps per second.
- The isometric projection maps a path offset (du along the path, dv across it) and altitude z to the screen with `sx = VX + (du + dv) · CK` and `sy = VY + (dv − du) · CK − z · K`. `CK = 0.6325 · 3.2`.
- Tuning constants live at the top of each file (`CRUISE`, `ALT_RATE`, `LAND_LEN`, `REFUEL_RATE`, the `AIRCRAFT` table, and the `LEVELS` table).
