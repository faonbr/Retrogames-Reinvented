# SLIPSTREAM — design and code notes

**English** · [Português](SLIPSTREAM.pt-BR.md)

SLIPSTREAM is an original isometric racing game. You drive one of ten cars around a circuit against nine rivals. The only controls are a steering wheel and a gas pedal. Letting go of the gas brakes the car, so every corner has to be entered at the right speed.

The teams and drivers are fictional. The circuits are simplified layouts inspired by real tracks, not survey-accurate maps.

## Race setup

- **Cars:** 10. Five teams of two cars each. You drive one car in your chosen team, and your teammate is an AI driver.
- **Teams:** Crimson Works (red), Azure Racing (blue), Verdant GP (green), Solaris Motorsport (yellow), Violet Dynamics (purple).
- **Circuits:** Interlagos (Brazil), Monza (Italy), Suzuka (Japan), Silverstone (United Kingdom).
- **Track width:** straights are 15 m wide, enough for five cars side by side. Tight corners narrow to 12 m, enough for four.
- **Cars:** each car is 5 m long and 2 m wide, drawn to the same scale as the track.
- **Tracks:** each lap is about 1.4 to 2.1 km long.
- **Race length:** 3, 5 or 10 laps.
- **Start:** a standing start from a grid, after a five-light countdown. The throttle is locked until the lights go out.
- **Finish:** when you complete the last lap, the other cars keep racing for up to 30 seconds, then the results table appears.

## Controls

| Action | Computer | Phone / tablet |
|--------|----------|----------------|
| Steer left / right | Left / Right or A / D | Steering wheel, bottom left: drag left or right |
| Gas | Up or W | GAS pedal, bottom right |
| Brake | Release gas | Lift off the GAS pedal |
| Back to menu | Esc | Tap the mini-map (browser version) |

The steering responds gradually, like a real wheel. Gas also ramps up and down: a light touch gives partial power and partial braking, so you can feather the throttle into a corner. Fully releasing the gas applies full braking.

## Physics

The car is a bicycle model with a friction circle.

- **Engine:** power-limited, 620 kW, with an acceleration cap of 1.1 g.
- **Brakes:** up to 3.0 g when the gas is released.
- **Drag and rolling resistance:** drag grows with the square of speed, so top speed is about 325 km/h.
- **Grip:** the tyres can provide a fixed total amount of force, 4.2 g on asphalt. Braking and turning share that budget. Braking hard uses up grip, so the car can't steer as sharply.
- **Corners:** the maximum corner speed depends on the corner's radius. A 60 m radius corner allows about 180 km/h, and a 15 m hairpin about 90 km/h.
- **Off the track:** gravel gives 2.6 g of grip and grass 1.8 g, with much more rolling resistance.
- **Sliding:** when a car asks for more turning force than the tyres can give, the velocity doesn't follow the nose, and the car slides wide.

## AI drivers

Each AI car looks ahead along the centreline with a pure-pursuit steering controller, using its own lateral offset to vary the line. Its target speed comes from the same corner-speed limits the player faces, with a small random skill factor (95% to 100%), so the AI brakes before corners in the same way the player must.

## Collisions

Cars push each other apart when they touch, and the faster car loses some speed. Collisions are simple: there is no damage or penalty.

## How the code works

Python (`games/slipstream/python/slipstream.py`):

- **Track:** control points are smoothed with a Catmull-Rom spline, then smoothed again over about 24 m and resampled every 2 metres. The AI's target speed also respects the steering limit, so it does not try corners tighter than the wheels allow. The file stores curvature and a speed profile for the AI.
- **Race:** a fixed 120 Hz physics step (two substeps per frame at 60 FPS). Lap counting uses the start line; the first crossing from the grid starts lap 1.
- **Drawing:** isometric projection with a camera that follows the player. The track is drawn as a ribbon of gravel, kerbs and asphalt. Cars are drawn in team colours, sorted back to front.
- **Mini-map:** the whole circuit is drawn once, and car dots are drawn each frame.

Browser (`games/slipstream/index.html`) is a direct port with the same constants and track data, using canvas 2D. It runs on a fixed 60 Hz clock, so the race speed doesn't depend on the screen's refresh rate.

## Tuning

The constants are at the top of each file:

- Physics: `POWER`, `ENG_MAX`, `BRAKE_MAX`, `KD`, `KGRIP`, `STEER_LOW`, `SURFACES`.
- Race: `LAP_CHOICES`, `TEAMS`, `AI_NAMES`.
- Circuits: `tracks_data.py` (Python) or `TRACK_DATA` in the HTML. Both use the same points. Add a track by adding an entry and rebuilding the HTML from the template.

## Known limits

- The circuits are stylised. They are recognisable in shape but not accurate in corner count and layout.
- No sound, no pit stops, no tyre wear and no damage.
- Keyboard only for now. The browser version also has touch controls.
- The AI is tuned for clean racing, and it does not defend or attack strategically.
