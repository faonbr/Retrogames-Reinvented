# JUNGLE RUNNER — design and code notes

**English** · [Português](PITFALL.pt-BR.md)

JUNGLE RUNNER is an original jungle run in isometric view. The jungle man runs from bottom-left to top-right along a path, and hazards come at him from the far end. You dodge, jump, and swing on vines to reach the goal of each stage.

## Stages

Three stages, played in order:

| Stage | Length | Hazards |
|-------|--------|---------|
| 1: Forest edge | 900 m | Fewest obstacles |
| 2: Deep jungle | 1000 m | More obstacles and animals |
| 3: River temple | 1100 m | Most obstacles, animals and water |

Reaching the end of a stage awards a stage-clear bonus of 200 points plus your remaining health. Clearing stage 3 wins the game.

## Controls

- **Left / Right:** slide across the path (40 m/s). The jungle is about 180 m wide, and the path runs through the middle, 80 m wide.
- **Space (on the ground):** jump about 1.6 times the runner's height (about 20 m), 4 s in the air. The runner stretches out, raises his arms, and grows larger as he rises, as if he were closer to you.
- **Space (in the air, in reach of a vine):** grab the vine. The vine must be within reach horizontally and your hands must be near its height.
- **Space (on a vine):** let go. You keep your swing speed and drop from the vine.
- **Browser:** the on-screen pads in the bottom corners (left and right on the left, JUMP on the right) appear on touch screens.

The runner stays halfway between the bottom-left corner and the centre of the screen. The jungle scrolls past.

## Hazards

| Hazard | Effect |
|--------|--------|
| Rock | Low obstacle. Hit it on the ground: −25 health. |
| Tree | Tall obstacle. Hit it on the ground: −30 health. |
| Snake | Low creature. Hit it on the ground: −20 health. |
| Jaguar | Activates when you come within 70 m, then charges at 14 m/s. Contact: −35 health. |
| Bird | Flies overhead at 12 m/s. Hit it when you are in the air at its height: −15 health. |
| Lake / river | Land in the water and you lose a life. Jump over it or swing across it. |

Jumping over an obstacle works when you are high enough. Rocks, snakes and jaguars are low; trees are tall; birds fly at the height of a jump.

## Vines

- Vines hang above the path near some water.
- To grab a vine, press Space while in the air, close enough to it and at the right height.
- While you swing, the vine swings with you. Press Space to let go.
- Letting go **early**, before you are past the water, drops you in it.
- Letting go **late**, at the far end of the swing, carries you across.

## Health and lives

- **Health:** 100 points. Hits reduce it. Zero health costs a life.
- **Invulnerability:** after each hit you are safe for 1 second.
- **Lives:** you start with 3. Losing a life puts you back at the last checkpoint with full health.
- **Checkpoints:** one every 300 m of the stage. The first checkpoint is the start. A checkpoint is passed when you run beyond it.
- **Game over:** when all lives are gone.

## Score

- Distance covered: small points as you run.
- Vine grab: +25.
- Stage clear: 200 + remaining health.

## Code notes

- The game is one file (`pitfall.py` in Python, `index.html` in the browser). Both use the same rules and constants.
- The world is built from a seeded random generator, so each stage has the same layout every time.
- Vine swing is a simple pendulum: `omega += (-(g/L)·sin θ − damping·omega)·dt`. Grabbing starts the swing at a fixed speed.
- Hazards check the player's box against each object's footprint and height band.
