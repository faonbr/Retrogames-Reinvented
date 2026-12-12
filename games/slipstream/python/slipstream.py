"""SLIPSTREAM - an isometric racing game (Python / pygame).

Drive a car around a circuit against nine AI rivals. Steering and gas only:
Left/Right (or A/D) steer, Up (or W) is gas. Letting go of the gas brakes the car.
The physics uses a friction circle: the car can only use a fixed amount of grip,
shared between braking and turning, so corners must be taken at a speed that
matches their radius.
"""
import math
import random

import pygame

from tracks_data import TRACKS

# ---------------------------------------------------------------- settings ---
W, H = 1024, 640
FPS = 60
PHYS_STEPS = 2                 # physics substeps per frame (120 Hz physics)
DT = 1.0 / (FPS * PHYS_STEPS)

G = 9.81
M_CAR = 800.0                  # kg
WHEELBASE = 3.4                # m
POWER = 620_000.0              # W
ENG_MAX = 1.1 * G              # m/s^2, the most the engine can add
BRAKE_MAX = 3.0 * G            # m/s^2, braking when the gas is fully released
KD = 0.00106                   # aero drag: decel = KD * v^2
KGRIP = 18.0                   # how quickly tyres pull the car's velocity straight
STEER_LOW = 0.42               # rad, front-wheel angle at low speed
STEER_RATE = 3.0               # rad/s, how fast the wheel turns
THROTTLE_UP = 3.5              # per second
THROTTLE_DOWN = 6.0            # per second
AI_BRAKE = 2.6 * G             # AI's planned braking, a bit below the car's limit
AI_TOP = 92.0                  # m/s (about 330 km/h)

DS = 2.0                       # sample spacing along the track, metres
WIDE_HALF = 7.5                # straights: 15 m asphalt, room for 5 cars side by side
NARROW_HALF = 6.0              # tight corners: 12 m asphalt, room for 4 cars side by side
KERB_W = 1.5                   # metres of kerb beyond the asphalt
GRAVEL_W = 5.0                 # metres of gravel beyond the kerb
K = 8.0                        # isometric scale, pixels per metre
CAR_L_M, CAR_W_M = 5.0, 2.0    # car size in metres (F1-like)
CAR_RADIUS = 0.9               # collision circle radius; two circles per car
CAR_AXLE = 1.8                 # distance of each collision circle from the car centre

SURFACES = {
    "track": {"mu": 4.2, "roll": 0.10},
    "gravel": {"mu": 2.6, "roll": 1.2},
    "grass": {"mu": 1.8, "roll": 2.5},
}

TEAMS = [
    {"name": "Crimson Works", "color": (222, 52, 60)},
    {"name": "Azure Racing", "color": (48, 120, 235)},
    {"name": "Verdant GP", "color": (46, 182, 96)},
    {"name": "Solaris Motorsport", "color": (244, 200, 52)},
    {"name": "Violet Dynamics", "color": (168, 84, 226)},
]
AI_NAMES = ["Ruiz", "Moreau", "Tanaka", "Schneider", "Costa",
            "Novak", "Hale", "Okafor", "Lindqvist"]
LAP_CHOICES = [3, 5, 10]

BG = (16, 14, 22)
GRASS = (58, 132, 62)
GRAVEL = (182, 156, 116)
ASPHALT = (62, 64, 70)
KERB_RED = (214, 44, 48)
KERB_WHITE = (240, 240, 240)
TEXT = (238, 232, 220)
MUTED = (150, 142, 166)
GOLD = (240, 189, 90)

pygame.font.init()
FONT_S = pygame.font.Font(None, 22)
FONT_M = pygame.font.Font(None, 28)
FONT_L = pygame.font.Font(None, 40)
FONT_XL = pygame.font.Font(None, 56)
FONT_HUGE = pygame.font.Font(None, 96)


# ----------------------------------------------------------------- helpers ---
def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def catmull_closed(points, per_seg=14):
    n = len(points)
    out = []
    for i in range(n):
        p0, p1 = points[(i - 1) % n], points[i]
        p2, p3 = points[(i + 1) % n], points[(i + 2) % n]
        for k in range(per_seg):
            t = k / per_seg
            t2, t3 = t * t, t * t * t
            comp = []
            for c in (0, 1):
                comp.append(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * t
                                   + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * t2
                                   + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * t3))
            out.append((comp[0], comp[1]))
    return out


def resample_closed(pts, target_step):
    """Return points spaced evenly by arc length around a closed loop."""
    m = len(pts)
    segs = []
    total = 0.0
    for i in range(m):
        a, b = pts[i], pts[(i + 1) % m]
        ln = math.dist(a, b)
        segs.append((a, b, ln, total))
        total += ln
    n = max(16, round(total / target_step))
    out = []
    j = 0
    for k in range(n):
        s = k * total / n
        while j < len(segs) - 1 and segs[j][3] + segs[j][2] < s:
            j += 1
        a, b, ln, s0 = segs[j]
        t = (s - s0) / ln if ln > 0 else 0.0
        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out, total / n


def iso_point(x, y, cam):
    dx, dy = x - cam[0], y - cam[1]
    return (W / 2 + (dx - dy) * K, H / 2 + (dx + dy) * K * 0.5)


def iso_dir(fx, fy):
    """Screen-space angle of a world direction, for drawing cars."""
    sx, sy = (fx - fy) * K, (fx + fy) * K * 0.5
    return math.atan2(sy, sx)


# ------------------------------------------------------------------ track ----
class Track:
    def __init__(self, data):
        self.key = data["key"]
        self.name = data["name"]
        self.country = data["country"]
        dense = catmull_closed(data["points"])
        pts, self.ds = resample_closed(dense, DS)
        # Smooth the centreline over about 24 m so tight spline kinks (e.g. chicanes)
        # become corners the car can actually steer through.
        half = 6
        m = len(pts)
        pts = [
            (sum(pts[(i + k) % m][0] for k in range(-half, half + 1)) / (2 * half + 1),
             sum(pts[(i + k) % m][1] for k in range(-half, half + 1)) / (2 * half + 1))
            for i in range(m)
        ]
        self.n = len(pts)
        self.length = self.n * self.ds
        self.xs = [p[0] for p in pts]
        self.ys = [p[1] for p in pts]

        n = self.n
        self.nx, self.ny = [0.0] * n, [0.0] * n
        heads = [0.0] * n
        for i in range(n):
            ax, ay = self.xs[i - 1], self.ys[i - 1]
            bx, by = self.xs[(i + 1) % n], self.ys[(i + 1) % n]
            tx, ty = bx - ax, by - ay
            ln = math.hypot(tx, ty) or 1.0
            tx, ty = tx / ln, ty / ln
            self.nx[i], self.ny[i] = -ty, tx        # left-hand normal
            heads[i] = math.atan2(ty, tx)

        raw_k = []
        for i in range(n):
            d = heads[(i + 1) % n] - heads[i - 1]
            d = (d + math.pi) % (2 * math.pi) - math.pi
            raw_k.append(d / (2 * self.ds))
        self.kappa = []
        for i in range(n):
            window = [raw_k[(i + k) % n] for k in range(-2, 3)]
            self.kappa.append(sum(window) / len(window))

        # Track width: wide on straights, narrower through tight corners.
        raw = [WIDE_HALF if abs(k) < 0.02 else NARROW_HALF for k in self.kappa]
        self.hw = []
        for i in range(n):
            window = [raw[(i + k) % n] for k in range(-12, 13)]
            self.hw.append(sum(window) / len(window))

        # Speed each point can be taken at, given corner grip and braking.
        mu = SURFACES["track"]["mu"] * G
        vmax = [min(AI_TOP, math.sqrt(mu * 0.9 / max(abs(k), 1e-4))) for k in self.kappa]
        # The wheels can only turn so far at a given speed (steer_limit), so a corner
        # also caps the speed: the car's path curvature is tan(steer)/WHEELBASE at most.
        for i, k in enumerate(self.kappa):
            v_i = vmax[i]
            while v_i > 5.0 and abs(k) * WHEELBASE > 0.95 * math.tan(STEER_LOW / (1.0 + v_i / 35.0)):
                v_i -= 0.5
            vmax[i] = v_i
        v = vmax[:]
        for _ in range(3):
            for i in reversed(range(n)):
                j = (i + 1) % n
                v[i] = min(v[i], math.sqrt(v[j] * v[j] + 2 * AI_BRAKE * self.ds))
        self.profile = v

        self._build_minimap()

    def nearest(self, x, y, hint=None, win=30):
        n = self.n
        if hint is None:
            cands = range(n)
        else:
            cands = [(hint + k) % n for k in range(-win, win + 1)]
        best, bd = 0, float("inf")
        xs, ys = self.xs, self.ys
        for i in cands:
            d = (xs[i] - x) ** 2 + (ys[i] - y) ** 2
            if d < bd:
                bd, best = d, i
        lat = (x - xs[best]) * self.nx[best] + (y - ys[best]) * self.ny[best]
        return best, lat

    def _build_minimap(self):
        xs, ys = self.xs, self.ys
        self.minx, self.maxx = min(xs), max(xs)
        self.miny, self.maxy = min(ys), max(ys)
        self.mm_w, self.mm_h = 240, 170
        bw = self.maxx - self.minx
        bh = self.maxy - self.miny
        self.mm_scale = min((self.mm_w - 16) / bw, (self.mm_h - 16) / bh)
        self.mm_ox = (self.mm_w - bw * self.mm_scale) / 2
        self.mm_oy = (self.mm_h - bh * self.mm_scale) / 2
        self.mm_surface = pygame.Surface((self.mm_w, self.mm_h), pygame.SRCALPHA)
        self.mm_surface.fill((10, 9, 16, 190))
        pts = [self.minimap_xy(x, y) for x, y in zip(xs, ys)] + [self.minimap_xy(xs[0], ys[0])]
        pygame.draw.lines(self.mm_surface, (90, 90, 96), False, pts, 6)
        pygame.draw.lines(self.mm_surface, (235, 235, 240), False, pts, 2)
        sx, sy = pts[0]
        pygame.draw.line(self.mm_surface, (255, 255, 255), (sx - 5, sy + 2), (sx + 5, sy - 2), 3)

    def minimap_xy(self, x, y):
        return (self.mm_ox + (x - self.minx) * self.mm_scale,
                self.mm_oy + (self.maxy - y) * self.mm_scale)

    def grid_pose(self, slot):
        """Start position for grid slot 0 (front) upwards, behind the line."""
        back = 10.0 + slot * 8.0
        idx = (self.n - int(back / self.ds)) % self.n
        side = 2.4 if slot % 2 == 0 else -2.4
        x = self.xs[idx] + self.nx[idx] * side
        y = self.ys[idx] + self.ny[idx] * side
        heading = math.atan2(self.ys[(idx + 1) % self.n] - self.ys[idx],
                             self.xs[(idx + 1) % self.n] - self.xs[idx])
        return x, y, heading, idx


TRACK_OBJECTS = [Track(t) for t in TRACKS]


# -------------------------------------------------------------------- cars ---
class Car:
    def __init__(self, track, slot, team, name, is_player):
        self.team = team
        self.name = name
        self.is_player = is_player
        self.skill = 1.0 if is_player else random.uniform(0.95, 1.0)
        self.offset = 0.0 if is_player else random.uniform(-2.5, 2.5)
        x, y, h, idx = track.grid_pose(slot)
        self.x, self.y, self.h = x, y, h
        self.vx = self.vy = 0.0
        self.steer = self.steer_target = 0.0
        self.throttle = self.throttle_target = 0.0
        self.idx = idx
        self.lap = 0
        self.lap_start = 0.0
        self.lap_times = []
        self.best = None
        self.finished = False
        self.finish_time = None
        self.surface = "track"
        self.braking = False
        self.stuck_t = 0.0

    @property
    def color(self):
        return TEAMS[self.team]["color"]

    @property
    def speed(self):
        return math.hypot(self.vx, self.vy)

    def progress(self, track):
        return self.lap * track.length + self.idx * track.ds


def steer_limit(v):
    return STEER_LOW / (1.0 + v / 35.0)


def physics_step(car, track, race_started):
    # Steering wheel and gas pedal move towards their targets.
    d = car.steer_target - car.steer
    m = STEER_RATE * DT
    car.steer += clamp(d, -m, m)
    tgt = car.throttle_target if race_started else 0.0
    if tgt > car.throttle:
        car.throttle = min(tgt, car.throttle + THROTTLE_UP * DT)
    else:
        car.throttle = max(tgt, car.throttle - THROTTLE_DOWN * DT)

    idx, lat = track.nearest(car.x, car.y, car.idx)
    update_lap(car, track, idx)
    half = track.hw[idx]
    surface = "track" if abs(lat) <= half + KERB_W else (
        "gravel" if abs(lat) <= half + KERB_W + GRAVEL_W else "grass")
    car.surface = surface
    s = SURFACES[surface]
    mu = s["mu"] * G

    fx, fy = math.cos(car.h), math.sin(car.h)
    rx, ry = -fy, fx
    vL = car.vx * fx + car.vy * fy
    vT = car.vx * rx + car.vy * ry

    # Longitudinal forces: engine, brakes (when the gas is released), drag, rolling resistance.
    aL = car.throttle * min(ENG_MAX, POWER / (M_CAR * max(vL, 8.0)))
    car.braking = False
    if vL > 0.3:
        brake = (1.0 - car.throttle) * BRAKE_MAX
        if brake > 0.5:
            car.braking = True
        aL -= brake + s["roll"]
    aL -= KD * vL * abs(vL)
    aL = clamp(aL, -mu, mu)

    # Friction circle: what is left after braking/driving is available for turning.
    budget = math.sqrt(max(0.0, mu * mu - aL * aL))
    aT = clamp(-KGRIP * vT, -budget, budget)

    # The nose turns with the front wheels; tyre grip pulls the velocity after it.
    car.h += vL * math.tan(car.steer) / WHEELBASE * DT
    car.vx += (aL * fx + aT * rx) * DT
    car.vy += (aL * fy + aT * ry) * DT
    car.x += car.vx * DT
    car.y += car.vy * DT

    # Stop the car from sliding backwards when it has nearly stopped.
    fwd = car.vx * math.cos(car.h) + car.vy * math.sin(car.h)
    if fwd < 0 and math.hypot(car.vx, car.vy) < 1.0:
        car.vx = car.vy = 0.0


def update_lap(car, track, new_idx):
    n = track.n
    if car.idx > 0.75 * n and new_idx < 0.25 * n:
        car.lap += 1
        car.completed_lap = True
    elif car.idx < 0.25 * n and new_idx > 0.75 * n:
        car.lap = max(0, car.lap - 1)
    car.idx = new_idx


def ai_control(car, track, race_started):
    if car.finished or not race_started:
        car.throttle_target = 0.0
        car.steer_target = 0.0
        if car.finished:
            car.throttle_target = 0.0
        return
    v = car.speed
    target = track.profile[car.idx] * car.skill
    car.throttle_target = 1.0 if v < target else 0.0

    lookahead = max(6.0, 0.25 * v + 5.0)
    j = (car.idx + int(lookahead / track.ds)) % track.n
    px = track.xs[j] + track.nx[j] * car.offset
    py = track.ys[j] + track.ny[j] * car.offset
    dx, dy = px - car.x, py - car.y
    fx, fy = math.cos(car.h), math.sin(car.h)
    cross = fx * dy - fy * dx
    dot = fx * dx + fy * dy
    alpha = math.atan2(cross, dot)
    delta = math.atan2(2 * WHEELBASE * math.sin(alpha), lookahead)
    lim = steer_limit(v)
    car.steer_target = clamp(delta, -lim, lim)


def car_centres(car):
    fx, fy = math.cos(car.h), math.sin(car.h)
    return [(car.x + fx * sgn * CAR_AXLE, car.y + fy * sgn * CAR_AXLE) for sgn in (1, -1)]


def collide(cars):
    """Each car is two circles (front and rear), so cars side by side or nose to tail collide."""
    for i in range(len(cars)):
        a = cars[i]
        for j in range(i + 1, len(cars)):
            b = cars[j]
            for ax, ay in car_centres(a):
                for bx, by in car_centres(b):
                    dx, dy = ax - bx, ay - by
                    d = math.hypot(dx, dy)
                    if d >= 2 * CAR_RADIUS or d < 1e-3:
                        continue
                    nx, ny = dx / d, dy / d
                    overlap = 2 * CAR_RADIUS - d
                    a.x += nx * overlap / 2
                    a.y += ny * overlap / 2
                    b.x -= nx * overlap / 2
                    b.y -= ny * overlap / 2
                    rv = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny
                    if rv < 0:
                        a.vx -= nx * rv * 0.3
                        a.vy -= ny * rv * 0.3
                        b.vx += nx * rv * 0.3
                        b.vy += ny * rv * 0.3


# -------------------------------------------------------------------- race ---
class Race:
    COUNTDOWN_START = -4.0

    def __init__(self, track, laps, player_team):
        self.track = track
        self.laps = laps
        self.t = self.COUNTDOWN_START
        self.started = False
        self.cars = []
        self.finish_order = []
        self.player_done_at = None
        self.results_ready = False

        drivers = []
        for team in range(len(TEAMS)):
            if team == player_team:
                drivers.append((team, "You", True))
                drivers.append((team, AI_NAMES[0], False))
            else:
                drivers.append((team, None, False))
                drivers.append((team, None, False))
        names = iter(AI_NAMES[1:])
        for k, (team, name, is_player) in enumerate(drivers):
            if name is None:
                name = next(names)
            drivers[k] = (team, name, is_player)
        random.shuffle(drivers)
        for slot, (team, name, is_player) in enumerate(drivers):
            self.cars.append(Car(track, slot, team, name, is_player))
        self.player = next(c for c in self.cars if c.is_player)
        self.cam = [self.player.x, self.player.y]
        self.pending_results = None

    def update(self, frame_dt, steer_input, gas_input):
        # Input to the player's car
        p = self.player
        lim = steer_limit(p.speed)
        if steer_input < 0:
            p.steer_target = -lim
        elif steer_input > 0:
            p.steer_target = lim
        else:
            p.steer_target = 0.0
        p.throttle_target = 1.0 if gas_input else 0.0
        if p.finished:
            p.throttle_target = 0.0

        for _ in range(PHYS_STEPS):
            self.t += DT
            if not self.started and self.t >= 0.0:
                self.started = True
                for c in self.cars:
                    c.lap_start = 0.0
            for c in self.cars:
                if not c.is_player:
                    ai_control(c, self.track, self.started)
                physics_step(c, self.track, self.started)
                if c.finished:
                    c.steer_target = 0.0
                if not c.is_player:
                    self.unstick(c)
            collide(self.cars)
            for c in self.cars:
                self.check_lap(c)

        # Camera follows the player.
        self.cam[0] += (p.x - self.cam[0]) * min(1.0, frame_dt * 6)
        self.cam[1] += (p.y - self.cam[1]) * min(1.0, frame_dt * 6)

        if self.player_done_at is not None and not self.results_ready:
            everyone = all(c.finished for c in self.cars)
            if everyone or self.t - self.player_done_at > 30.0:
                self.results_ready = True

    def unstick(self, car):
        """An AI car jammed against others (flat out but not moving) goes back to the racing line."""
        if not self.started or car.finished:
            car.stuck_t = 0.0
            return
        if car.speed < 2.2 and car.throttle_target > 0.5:
            car.stuck_t += DT
        else:
            car.stuck_t = 0.0
        if car.stuck_t <= 3.0 or car.idx < 8:
            return
        t = self.track
        back = car.idx - int(8 / t.ds)
        j = (back + 1) % t.n
        car.x = t.xs[back] + t.nx[back] * car.offset
        car.y = t.ys[back] + t.ny[back] * car.offset
        car.h = math.atan2(t.ys[j] - t.ys[back], t.xs[j] - t.xs[back])
        car.vx = car.vy = 0.0
        car.steer = car.steer_target = 0.0
        car.throttle = car.throttle_target = 0.0
        car.idx = back
        car.stuck_t = 0.0

    def check_lap(self, car):
        # car.lap counts line crossings. The first crossing (from the grid, which sits
        # just behind the line) starts lap 1, so completed laps = car.lap - 1.
        if not getattr(car, "completed_lap", False):
            return
        car.completed_lap = False
        if car.lap == 1:
            car.lap_start = self.t
            return
        lap_time = self.t - car.lap_start
        car.lap_start = self.t
        car.lap_times.append(lap_time)
        if car.best is None or lap_time < car.best:
            car.best = lap_time
        if car.lap - 1 >= self.laps and not car.finished:
            car.finished = True
            car.finish_time = self.t
            self.finish_order.append(car)
            if car.is_player:
                self.player_done_at = self.t

    def standings(self):
        done = sorted(self.finish_order, key=lambda c: c.finish_time)
        rest = [c for c in self.cars if not c.finished]
        rest.sort(key=lambda c: -c.progress(self.track))
        return done + rest

    def position_of(self, car):
        return self.standings().index(car) + 1 if car.finished else self._live_rank(car)

    def _live_rank(self, car):
        ranked = sorted(self.cars, key=lambda c: -c.progress(self.track))
        return ranked.index(car) + 1


# ----------------------------------------------------------------- drawing ---
def draw_text(surf, text, font, color, pos, anchor="topleft"):
    img = font.render(text, True, color)
    rect = img.get_rect(**{anchor: pos})
    surf.blit(img, rect)
    return rect


def draw_track(surf, track, cam, center_idx):
    span = 280
    n = track.n
    idxs = [(center_idx + k) % n for k in range(-span, span + 1)]

    def edge(i, r):
        x = track.xs[i] + track.nx[i] * r
        y = track.ys[i] + track.ny[i] * r
        return iso_point(x, y, cam)

    def half(i):
        return track.hw[i]

    # Grass, then gravel run-off, kerbs and asphalt, painted outside-in.
    pygame.draw.polygon(surf, GRASS, [(0, 0), (W, 0), (W, H), (0, H)])
    for k in range(len(idxs) - 1):
        i, j = idxs[k], idxs[k + 1]
        for sgn in (1, -1):
            r_i = half(i) + KERB_W + GRAVEL_W
            r_j = half(j) + KERB_W + GRAVEL_W
            quad = [edge(i, sgn * r_i), edge(j, sgn * r_j), edge(j, 0), edge(i, 0)]
            pygame.draw.polygon(surf, GRAVEL, quad)
    for k in range(len(idxs) - 1):
        i, j = idxs[k], idxs[k + 1]
        col = KERB_RED if (i // 5) % 2 == 0 else KERB_WHITE
        for sgn in (1, -1):
            quad = [edge(i, sgn * (half(i) + KERB_W)), edge(j, sgn * (half(j) + KERB_W)),
                    edge(j, sgn * half(j)), edge(i, sgn * half(i))]
            pygame.draw.polygon(surf, col, quad)
    for k in range(len(idxs) - 1):
        i, j = idxs[k], idxs[k + 1]
        quad = [edge(i, half(i)), edge(j, half(j)), edge(j, -half(j)), edge(i, -half(i))]
        pygame.draw.polygon(surf, ASPHALT, quad)

    # Start / finish line
    a, b = edge(0, half(0)), edge(0, -half(0))
    pygame.draw.line(surf, (250, 250, 250), a, b, 4)
    pygame.draw.line(surf, (30, 30, 30), a, b, 1)


def draw_car(surf, car, cam, is_player):
    sx, sy = iso_point(car.x, car.y, cam)
    if sx < -60 or sx > W + 60 or sy < -60 or sy > H + 60:
        return
    ang = iso_dir(math.cos(car.h), math.sin(car.h))
    ca, sa = math.cos(ang), math.sin(ang)

    def p(u, v):
        return (sx + u * ca - v * sa, sy + u * sa + v * ca)

    L, Wd = CAR_L_M * K / 2, CAR_W_M * K / 2
    sw, sh = int(CAR_L_M * K * 1.5), int(CAR_W_M * K * 2.6)
    shadow = pygame.Surface((sw, sh), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 90), shadow.get_rect())
    surf.blit(shadow, (sx - sw / 2, sy - sh / 2))

    if is_player:
        pygame.draw.circle(surf, (255, 255, 255), (int(sx), int(sy)), int(L + 4), 2)
        draw_text(surf, "YOU", FONT_S, (255, 255, 255), (sx, sy - 20), "midbottom")

    body = [p(L, 0), p(L * 0.4, Wd), p(-L * 0.5, Wd * 0.85),
            p(-L, Wd * 0.7), p(-L, -Wd * 0.7), p(-L * 0.5, -Wd * 0.85), p(L * 0.4, -Wd)]
    pygame.draw.polygon(surf, car.color, body)
    pygame.draw.polygon(surf, (20, 18, 24), body, 1)
    # wheels
    for u in (L * 0.55, -L * 0.6):
        for v in (Wd + 1, -Wd - 1):
            pygame.draw.line(surf, (20, 20, 20), p(u + 1.5, v), p(u - 1.5, v), 3)
    # cockpit
    pygame.draw.circle(surf, (24, 22, 30), (int(p(-1, 0)[0]), int(p(-1, 0)[1])), 2)
    # rear wing
    pygame.draw.line(surf, (30, 30, 34), p(-L - 1, Wd + 1), p(-L - 1, -Wd - 1), 2)
    # brake lights
    if car.braking:
        for v in (Wd * 0.6, -Wd * 0.6):
            x, y = p(-L - 0.5, v)
            pygame.draw.circle(surf, (255, 60, 50), (int(x), int(y)), 3)


def draw_minimap(surf, race):
    track = race.track
    ox, oy = W - track.mm_w - 14, 14
    surf.blit(track.mm_surface, (ox, oy))
    for c in race.cars:
        mx, my = track.minimap_xy(c.x, c.y)
        mx = clamp(mx, 5, track.mm_w - 5)
        my = clamp(my, 5, track.mm_h - 5)
        dot = (int(ox + mx), int(oy + my))
        if c.is_player:
            pygame.draw.circle(surf, (255, 255, 255), dot, 6)
            pygame.draw.circle(surf, c.color, dot, 4)
        else:
            pygame.draw.circle(surf, c.color, dot, 3)
            pygame.draw.circle(surf, (10, 10, 12), dot, 3, 1)


def draw_hud(surf, race):
    p = race.player
    track = race.track
    pos = race.position_of(p)

    draw_text(surf, f"{track.name}  -  {track.country}", FONT_M, TEXT, (16, 14))
    lap_show = min(max(p.lap, 1), race.laps)
    draw_text(surf, f"LAP {lap_show} / {race.laps}", FONT_L, GOLD, (16, 40))
    draw_text(surf, f"POSITION {pos} / {len(race.cars)}", FONT_L, TEXT, (16, 74))
    cur = race.t - p.lap_start if (race.started and p.lap >= 1) else 0.0
    draw_text(surf, f"Lap time  {fmt_time(cur)}", FONT_M, TEXT, (16, 112))
    best = fmt_time(p.best) if p.best is not None else "--:--.---"
    draw_text(surf, f"Best lap  {best}", FONT_M, MUTED, (16, 136))
    if p.lap_times:
        draw_text(surf, f"Last lap  {fmt_time(p.lap_times[-1])}", FONT_M, MUTED, (16, 160))

    # speed, gear and pedals
    kmh = int(p.speed * 3.6)
    gear = min(8, 1 + int(kmh / 42))
    num = draw_text(surf, f"{kmh}", FONT_HUGE, TEXT, (16, H - 22), "bottomleft")
    draw_text(surf, "km/h", FONT_S, MUTED, (num.right + 8, H - 24), "bottomleft")
    bx = 300
    draw_text(surf, "GAS", FONT_S, MUTED, (bx, H - 106), "bottomleft")
    pygame.draw.rect(surf, (40, 36, 52), (bx, H - 100, 120, 12), border_radius=4)
    pygame.draw.rect(surf, (80, 220, 110), (bx, H - 100, int(120 * p.throttle), 12), border_radius=4)
    draw_text(surf, "BRAKE", FONT_S, MUTED, (bx, H - 68), "bottomleft")
    pygame.draw.rect(surf, (40, 36, 52), (bx, H - 62, 120, 12), border_radius=4)
    if p.braking:
        pygame.draw.rect(surf, (235, 70, 60), (bx, H - 62, 120, 12), border_radius=4)
    draw_text(surf, f"GEAR {gear}", FONT_M, GOLD, (bx + 136, H - 60), "bottomleft")
    if p.surface != "track":
        draw_text(surf, p.surface.upper() + "!", FONT_M, (255, 120, 90), (bx, H - 120), "bottomleft")

    draw_minimap(surf, race)
    draw_text(surf, "Left/Right steer   Up gas   no gas = brake   Esc menu",
              FONT_S, MUTED, (W / 2, H - 14), "midbottom")


def fmt_time(t):
    if t is None or t < 0:
        return "--:--.---"
    m = int(t // 60)
    s = t - m * 60
    return f"{m}:{s:06.3f}"


def draw_lights(surf, race):
    if race.t > 0.6:
        return
    cx, top = W / 2, 60
    pygame.draw.rect(surf, (18, 16, 22), (cx - 110, top, 220, 56), border_radius=8)
    for i in range(5):
        lit = race.t >= -3.6 + i * 0.6 and race.t < 0.0
        col = (235, 40, 40) if lit else (60, 24, 26)
        pygame.draw.circle(surf, col, (int(cx - 80 + i * 40), top + 28), 13)
    if race.started and race.t > -0.0:
        draw_text(surf, "GO!", FONT_XL, (110, 240, 130), (cx, top + 100), "center")
    elif race.t > -0.4 and race.t <= 0.0:
        pass


def draw_results(surf, race):
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 175))
    surf.blit(overlay, (0, 0))
    draw_text(surf, "RACE RESULT", FONT_HUGE, GOLD, (W / 2, 60), "midtop")
    draw_text(surf, f"{race.track.name} - {race.laps} laps", FONT_M, MUTED, (W / 2, 150), "midtop")
    y = 190
    for k, c in enumerate(race.standings()):
        row = pygame.Rect(W / 2 - 360, y - 6, 720, 30)
        pygame.draw.rect(surf, (30, 26, 40) if not c.is_player else (60, 52, 30), row, border_radius=6)
        pygame.draw.rect(surf, c.color, (row.x, row.y, 8, row.h), border_radius=3)
        draw_text(surf, f"{k + 1:>2}", FONT_M, TEXT, (row.x + 22, y + 9), "center")
        draw_text(surf, c.name, FONT_M, TEXT if not c.is_player else GOLD, (row.x + 52, y + 9), "midleft")
        draw_text(surf, TEAMS[c.team]["name"], FONT_S, MUTED, (row.x + 260, y + 9), "midleft")
        if c.finished:
            draw_text(surf, fmt_time(c.finish_time), FONT_M, TEXT, (row.right - 110, y + 9), "midright")
        else:
            draw_text(surf, "DNF", FONT_M, MUTED, (row.right - 110, y + 9), "midright")
        best = fmt_time(c.best) if c.best is not None else "--:--.---"
        draw_text(surf, f"best {best}", FONT_S, MUTED, (row.right - 12, y + 9), "midright")
        y += 36
    draw_text(surf, "ENTER: menu     R: race again", FONT_M, TEXT, (W / 2, H - 50), "midbottom")


def draw_menu(surf, state):
    surf.fill(BG)
    draw_text(surf, "SLIPSTREAM", FONT_HUGE, GOLD, (W / 2, 70), "midtop")
    draw_text(surf, "An isometric grand prix. Ten cars, five teams, one wheel.",
              FONT_M, MUTED, (W / 2, 160), "midtop")

    rows = [
        ("Circuit", f"{TRACK_OBJECTS[state['track']].name} ({TRACK_OBJECTS[state['track']].country})"),
        ("Team", TEAMS[state["team"]]["name"]),
        ("Laps", str(LAP_CHOICES[state["laps"]])),
        ("Start race", ""),
    ]
    y = 230
    for k, (label, value) in enumerate(rows):
        selected = k == state["row"]
        rect = pygame.Rect(50, y - 22, 430, 52)
        pygame.draw.rect(surf, (48, 40, 62) if selected else (28, 24, 38), rect, border_radius=10)
        if selected:
            pygame.draw.rect(surf, GOLD, rect, 2, border_radius=10)
        draw_text(surf, label, FONT_M, MUTED, (rect.x + 18, rect.centery), "midleft")
        if value:
            draw_text(surf, "<  " + value + "  >", FONT_L, TEXT, (rect.right - 18, rect.centery), "midright")
        y += 70

    # team colour strip
    for i, team in enumerate(TEAMS):
        r = pygame.Rect(60 + i * 92, 540, 80, 18)
        pygame.draw.rect(surf, team["color"], r, border_radius=4)
        if i == state["team"]:
            pygame.draw.rect(surf, (255, 255, 255), r, 2, border_radius=4)

    track = TRACK_OBJECTS[state["track"]]
    prev = pygame.Surface((track.mm_w, track.mm_h), pygame.SRCALPHA)
    prev.blit(track.mm_surface, (0, 0))
    big = pygame.transform.smoothscale(prev, (track.mm_w * 2, track.mm_h * 2))
    px = 520
    surf.blit(big, (px, 220))
    draw_text(surf, f"Length about {track.length / 1000:.2f} km", FONT_S, MUTED,
              (px, 220 + big.get_height() + 10))
    draw_text(surf, "Up/Down choose   Left/Right change   Enter start",
              FONT_S, MUTED, (W / 2, H - 22), "midbottom")


# ----------------------------------------------------------------- main -----
class Game:
    def __init__(self, screen):
        self.screen = screen
        self.clock = pygame.time.Clock()
        self.menu = {"row": 0, "track": 0, "team": 0, "laps": 0}
        self.state = "menu"
        self.race = None

    def start_race(self):
        m = self.menu
        self.race = Race(TRACK_OBJECTS[m["track"]], LAP_CHOICES[m["laps"]], m["team"])
        self.state = "race"

    def handle_menu_key(self, key):
        m = self.menu
        if key == pygame.K_UP:
            m["row"] = (m["row"] - 1) % 4
        elif key == pygame.K_DOWN:
            m["row"] = (m["row"] + 1) % 4
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            d = -1 if key == pygame.K_LEFT else 1
            if m["row"] == 0:
                m["track"] = (m["track"] + d) % len(TRACK_OBJECTS)
            elif m["row"] == 1:
                m["team"] = (m["team"] + d) % len(TEAMS)
            elif m["row"] == 2:
                m["laps"] = (m["laps"] + d) % len(LAP_CHOICES)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.start_race()

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    running = False
                elif ev.type == pygame.KEYDOWN:
                    if self.state == "menu":
                        if ev.key == pygame.K_ESCAPE:
                            running = False
                        else:
                            self.handle_menu_key(ev.key)
                    elif self.state == "race":
                        if ev.key == pygame.K_ESCAPE:
                            self.state = "menu"
                    elif self.state == "results":
                        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                            self.state = "menu"
                        elif ev.key == pygame.K_r:
                            self.start_race()
                        elif ev.key == pygame.K_ESCAPE:
                            self.state = "menu"

            if self.state == "menu":
                draw_menu(self.screen, self.menu)
            elif self.state in ("race", "results"):
                keys = pygame.key.get_pressed()
                steer = (1 if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) else 0) \
                      - (1 if (keys[pygame.K_LEFT] or keys[pygame.K_a]) else 0)
                gas = keys[pygame.K_UP] or keys[pygame.K_w]
                if self.state == "race":
                    self.race.update(dt, steer, gas)
                    if self.race.results_ready:
                        self.state = "results"
                self.draw_race()
                if self.state == "results":
                    draw_results(self.screen, self.race)
            pygame.display.flip()
        pygame.quit()

    def draw_race(self):
        race = self.race
        track = race.track
        center_idx = race.player.idx
        self.screen.fill(BG)
        draw_track(self.screen, track, race.cam, center_idx)
        for car in sorted(race.cars, key=lambda c: iso_point(c.x, c.y, race.cam)[1]):
            draw_car(self.screen, car, race.cam, car.is_player)
        draw_lights(self.screen, race)
        draw_hud(self.screen, race)


def main():
    pygame.init()
    pygame.display.set_caption("SLIPSTREAM")
    screen = pygame.display.set_mode((W, H))
    Game(screen).run()


if __name__ == "__main__":
    main()
