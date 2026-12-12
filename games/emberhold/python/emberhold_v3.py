#!/usr/bin/env python3
"""
EMBERHOLD v3 - an original isometric dungeon crawler written in Python + pygame.

All art is generated in code. Every hero, enemy, level and name is original.

Controls
  Hero select:  Left/Right (or A/D) choose, Enter/Space start, Esc quit
  In game:      Arrows/WASD move, Space/J swing, Esc back to hero select
  After death:  R try again with the same hero

Install:  pip install pygame
Run:      python emberhold_v3.py
"""

import math
import random
import sys

import pygame

# ----------------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------------
SCREEN_W, SCREEN_H = 1024, 640
FPS = 60
TILE_W, TILE_H = 64, 32          # iso diamond footprint in pixels
WALL_H = 46                      # height of wall plates in pixels
WALL_T = 0.5                     # wall thickness, in tiles (half a tile)
CORRIDOR_W = 2                   # corridors are two tiles wide
MAP_W, MAP_H = 56, 56
VIEW_R = 18                      # tiles rendered around the camera
SWING_TIME = 0.18
GHOST_ALPHA = 95                 # how see-through walls become
LANTERN_LIGHT_PX = 250           # walls this close to the lantern can turn see-through
TURN_SPEED = 12                  # how quickly the body turns toward its heading

FLOOR, WALL, STAIRS = 0, 1, 2
AMBIENT = (58, 52, 78)
OUTLINE = (24, 18, 30)           # cartoon outline colour used everywhere
WALL_BASES = [(110, 100, 118), (96, 90, 108)]

# Body proportions (pixels at scale 1.0)
HIP_H = 22
TORSO_L = 15
HEAD_R = 7.5
NECK = 3
UP_LEG, LO_LEG = 10, 9
UP_ARM, LO_ARM = 8, 8

CLASS_ORDER = ["barbarian", "magician", "dwarf", "elf"]

CLASSES = {
    "barbarian": dict(
        name="Barbarian",
        desc=("Huge and brutal.", "Slow, tough, big axe."),
        hp=10, speed=3.0, dmg=2, reach=0.95, cooldown=0.5,
        scale=1.15, sw=8.0,
        skin=(226, 170, 132), hair=(120, 58, 30), main=(150, 44, 44),
        accent=(206, 170, 84), pants=(88, 62, 46), weapon="axe",
    ),
    "magician": dict(
        name="Magician",
        desc=("Arcane scholar.", "Long reach, blue sparks."),
        hp=6, speed=3.3, dmg=1, reach=1.35, cooldown=0.4,
        scale=1.0, sw=6.0,
        skin=(236, 198, 170), hair=(226, 226, 240), main=(86, 52, 170),
        accent=(120, 224, 255), pants=(60, 40, 90), weapon="staff",
    ),
    "dwarf": dict(
        name="Dwarf",
        desc=("Stout and stubborn.", "Slow, tough, heavy hammer."),
        hp=10, speed=2.6, dmg=2, reach=0.9, cooldown=0.45,
        scale=0.8, sw=8.0,
        skin=(232, 186, 150), hair=(196, 84, 40), main=(58, 112, 66),
        accent=(170, 172, 182), pants=(90, 70, 52), weapon="hammer",
    ),
    "elf": dict(
        name="Elf",
        desc=("Swift and graceful.", "Quick strikes, light armor."),
        hp=7, speed=3.8, dmg=1, reach=1.0, cooldown=0.28,
        scale=1.05, sw=6.0,
        skin=(242, 214, 190), hair=(232, 204, 96), main=(44, 126, 84),
        accent=(170, 236, 170), pants=(50, 60, 84), weapon="dagger",
    ),
}

ENEMY_TYPES = {
    "slime":    dict(hp=3, speed=1.3, dmg=1, radius=0.30, points=10,
                     color=(96, 206, 96)),
    "goblin":   dict(hp=3, speed=2.1, dmg=1, radius=0.26, points=15,
                     color=(118, 168, 62)),
    "skeleton": dict(hp=5, speed=1.9, dmg=2, radius=0.32, points=25,
                     color=(222, 216, 198)),
    "mummy":    dict(hp=6, speed=0.9, dmg=2, radius=0.32, points=30,
                     color=(222, 206, 168)),
    "orc":      dict(hp=9, speed=1.5, dmg=3, radius=0.38, points=40,
                     color=(86, 140, 74)),
    "wraith":   dict(hp=8, speed=1.5, dmg=3, radius=0.34, points=50,
                     color=(150, 112, 222)),
}


# ----------------------------------------------------------------------------
# Math and drawing helpers
# ----------------------------------------------------------------------------
def iso(x, y):
    """World tile coordinates -> pixel offset (before camera adjustment)."""
    return (x - y) * (TILE_W / 2), (x + y) * (TILE_H / 2)


def P(x, y):
    """Round a float point to an integer pixel tuple for pygame drawing."""
    return int(round(x)), int(round(y))


def ipts(points):
    return [P(x, y) for x, y in points]


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def unit(vx, vy):
    n = math.hypot(vx, vy)
    if n < 1e-6:
        return 0.0, 0.0
    return vx / n, vy / n


def off(p, v, k):
    """Point p moved k units along vector v."""
    return p[0] + v[0] * k, p[1] + v[1] * k


def dir_pt(start, angle, length):
    """Point reached from start along an angle measured from straight down."""
    return start[0] + math.sin(angle) * length, start[1] + math.cos(angle) * length


def cel(surf, col, pts, width=2):
    """Flat-coloured polygon with a cartoon outline."""
    pygame.draw.polygon(surf, col, ipts(pts))
    pygame.draw.polygon(surf, OUTLINE, ipts(pts), width)


def ell(surf, col, cx, cy, rx, ry, outline=True):
    rect = pygame.Rect(0, 0, max(2, int(rx * 2)), max(2, int(ry * 2)))
    rect.center = P(cx, cy)
    if outline:
        pygame.draw.ellipse(surf, OUTLINE, rect.inflate(4, 4))
    pygame.draw.ellipse(surf, col, rect)


def ball(surf, col, c, r):
    """Round body part (head, hand, joint) with an outline."""
    pygame.draw.circle(surf, OUTLINE, P(*c), max(1, int(r + 1.5)))
    pygame.draw.circle(surf, col, P(*c), max(1, int(r)))


def limb(surf, a, b, width, col):
    """Thick rounded line between two joints, outlined."""
    w = max(2, int(round(width)))
    pygame.draw.line(surf, OUTLINE, P(*a), P(*b), w + 3)
    pygame.draw.circle(surf, OUTLINE, P(*b), (w + 3) // 2)
    pygame.draw.line(surf, col, P(*a), P(*b), w)
    pygame.draw.circle(surf, col, P(*b), max(1, w // 2))


def eye(surf, c, r, look_x, blink):
    if blink:
        pygame.draw.line(surf, OUTLINE, P(c[0] - r, c[1]), P(c[0] + r, c[1]), 2)
        return
    rr = max(2, int(r))
    pygame.draw.circle(surf, (250, 250, 250), P(*c), rr)
    pygame.draw.circle(surf, OUTLINE, P(*c), rr, 1)
    px = c[0] + look_x * r * 0.4
    pygame.draw.circle(surf, (30, 24, 36), P(px, c[1]), max(1, int(r * 0.55)))
    pygame.draw.circle(surf, (255, 255, 255), P(px - r * 0.2, c[1] - r * 0.3), max(1, int(r * 0.25)))


def draw_shadow(surf, px, py, w=30, h=14):
    sh = pygame.Surface((max(4, int(w)), max(4, int(h))), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (0, 0, 0, 110), sh.get_rect())
    surf.blit(sh, (int(px - w / 2), int(py - h / 2)))


def draw_box(surf, to_s3, x0, y0, x1, y1, base):
    """A wall plate: a world-aligned box with height WALL_H, shaded per face."""
    Z = WALL_H
    fy_face = [to_s3(x0, y1, Z), to_s3(x1, y1, Z), to_s3(x1, y1, 0), to_s3(x0, y1, 0)]
    fx_face = [to_s3(x1, y0, Z), to_s3(x1, y1, Z), to_s3(x1, y1, 0), to_s3(x1, y0, 0)]
    top = [to_s3(x0, y0, Z), to_s3(x1, y0, Z), to_s3(x1, y1, Z), to_s3(x0, y1, Z)]
    pygame.draw.polygon(surf, shade(base, 0.66), ipts(fy_face))
    pygame.draw.polygon(surf, shade(base, 0.84), ipts(fx_face))
    line_c = shade(base, 0.5)
    for k in (1, 2):
        zk = Z * k / 3
        pygame.draw.line(surf, line_c, P(*to_s3(x0, y1, zk)), P(*to_s3(x1, y1, zk)))
        pygame.draw.line(surf, line_c, P(*to_s3(x1, y0, zk)), P(*to_s3(x1, y1, zk)))
    pygame.draw.polygon(surf, base, ipts(top))
    pygame.draw.lines(surf, shade(base, 1.2), True, ipts(top), 1)


def box_screen_rect(to_s3, x0, y0, x1, y1):
    pts = [to_s3(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (0, WALL_H)]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return pygame.Rect(int(min(xs)), int(min(ys)), int(max(xs) - min(xs)) + 1, int(max(ys) - min(ys)) + 1)


# ----------------------------------------------------------------------------
# Pre-rendered floor art
# ----------------------------------------------------------------------------
def make_floor_tile(rng, base):
    w, h = TILE_W, TILE_H
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.polygon(surf, base, ipts([(w / 2, 0), (w, h / 2), (w / 2, h), (0, h / 2)]))
    seam = shade(base, 0.7)
    pygame.draw.line(surf, seam, P(w * 0.25, h * 0.25), P(w * 0.5, h * 0.5))
    pygame.draw.line(surf, seam, P(w * 0.5, h * 0.5), P(w * 0.75, h * 0.25))
    for _ in range(16):
        px = rng.uniform(w * 0.2, w * 0.8)
        py = rng.uniform(h * 0.25, h * 0.75)
        pygame.draw.circle(surf, shade(base, rng.choice((0.6, 0.85, 1.12))),
                           P(px, py), rng.randint(1, 2))
    pygame.draw.lines(surf, shade(base, 1.18), False, ipts([(0, h / 2), (w / 2, h)]))
    return surf


def make_stairs_tile(rng):
    surf = make_floor_tile(rng, (62, 74, 120))
    cx, cy = TILE_W // 2, TILE_H // 2
    pygame.draw.ellipse(surf, (150, 200, 255), pygame.Rect(cx - 14, cy - 7, 28, 14), 1)
    pygame.draw.ellipse(surf, (120, 170, 240), pygame.Rect(cx - 7, cy - 3, 14, 6), 1)
    return surf


def make_glow(radius, color):
    """Radial falloff used as an additive light source."""
    surf = pygame.Surface((radius * 2, radius * 2))
    surf.fill((0, 0, 0))
    for r in range(radius, 0, -1):
        f = (1 - r / radius) ** 1.5
        col = tuple(int(c * f) for c in color)
        pygame.draw.circle(surf, col, (radius, radius), r)
    return surf


# ----------------------------------------------------------------------------
# Heroes: jointed rig with idle, walk and attack poses; body turns to face
# ----------------------------------------------------------------------------
def draw_character(surf, key, px, py, t, moving=False, walk=0.0,
                   swing=None, face=(0.0, 1.0), scale=1.0):
    """
    Draw a hero with its feet at (px, py).
      moving  - True while walking; walk is the gait phase
      swing   - None when not attacking, otherwise 0..1 progress of the swing
      face    - screen-space unit vector the body is turned toward
                (x > 0 faces right, y > 0 faces the viewer, y < 0 faces away)
      scale   - extra scale (the hero select screen uses a larger one)
    """
    c = CLASSES[key]
    S = c["scale"] * scale
    fx, fy = face
    turn = abs(fx)                       # 0 = facing the viewer, 1 = in profile
    sw = c["sw"] * S * (1 - 0.25 * turn)  # shoulders narrow in profile
    sgn = 1.0 if fx >= 0 else -1.0
    blink = (t % 3.4) < 0.12
    front = fy > -0.25                   # show the face unless walking away

    # ---- pose: angles are measured from straight down ----
    if moving:
        s, co = math.sin(walk), math.cos(walk)
        bob = abs(s) * 1.4
        thL, thR = s * 0.65, -s * 0.65
        shL = 0.1 + 0.6 * max(0.0, co)
        shR = 0.1 + 0.6 * max(0.0, -co)
        armL, armR = -s * 0.5, s * 0.5
        bendL = bendR = 0.35
    else:
        breath = math.sin(t * 2.4)
        bob = breath * 0.7
        thL = 0.05 + math.sin(t * 1.6) * 0.02
        thR = -thL
        shL = shR = 0.04
        armL = 0.14 + breath * 0.05
        armR = -0.18 - breath * 0.04
        bendL = bendR = 0.3

    lean = 0.0
    if swing is not None:
        ease = swing * swing * (3 - 2 * swing)
        armR = sgn * (-2.5 + 3.5 * ease)     # wind up behind, then strike forward
        bendR = 0.25
        lean = math.sin(math.pi * swing) * 3.0

    hip_x = px
    hip_y = py - HIP_H * S - bob * S
    sh_x = hip_x + lean * S * fx
    sh_y = hip_y - TORSO_L * S
    hr = HEAD_R * S
    hx = sh_x + fx * hr * 0.2            # head leans slightly with the turn
    hy = sh_y - (hr * 0.9 + NECK * S)

    hipL = (hip_x - 3 * S, hip_y)
    hipR = (hip_x + 3 * S, hip_y)
    kneeL = dir_pt(hipL, thL, UP_LEG * S)
    footL = dir_pt(kneeL, thL - shL, LO_LEG * S)
    kneeR = dir_pt(hipR, thR, UP_LEG * S)
    footR = dir_pt(kneeR, thR - shR, LO_LEG * S)

    shL_pt = (sh_x - sw, sh_y + S)
    shR_pt = (sh_x + sw, sh_y + S)
    elbowL = dir_pt(shL_pt, armL, UP_ARM * S)
    handL = dir_pt(elbowL, armL + bendL, LO_ARM * S)
    elbowR = dir_pt(shR_pt, armR, UP_ARM * S)
    handR = dir_pt(elbowR, armR + bendR, LO_ARM * S)

    main, pants, skin, acc = c["main"], c["pants"], c["skin"], c["accent"]
    hair = c["hair"]
    boot = (52, 38, 34)

    draw_shadow(surf, px, py, 30 * S, 14 * S)

    # ---- legs and boots ----
    for hp_, kn, ft in ((hipL, kneeL, footL), (hipR, kneeR, footR)):
        limb(surf, hp_, kn, 5 * S, pants)
        limb(surf, kn, ft, 4.5 * S, pants)
        ell(surf, boot, ft[0] + 1 * S * fx, ft[1], 4 * S, 2.4 * S)

    # ---- back (left) arm ----
    limb(surf, shL_pt, elbowL, 4.2 * S, main)
    limb(surf, elbowL, handL, 3.8 * S, skin)

    # ---- torso or robe ----
    if key == "magician":
        sway = math.sin(walk) * 1.5 * S if moving else math.sin(t * 2) * 0.6 * S
        hem_y = py + 2 * S
        robe = [(sh_x - sw, sh_y), (sh_x + sw, sh_y),
                (hip_x + (sw + 3) * S + sway, hem_y),
                (hip_x - (sw + 3) * S + sway, hem_y)]
        cel(surf, main, robe)
        pygame.draw.line(surf, acc, P(hip_x - (sw + 3) * S + sway, hem_y - 2 * S),
                         P(hip_x + (sw + 3) * S + sway, hem_y - 2 * S), max(2, int(1.5 * S)))
    else:
        torso = [(sh_x - sw, sh_y), (sh_x + sw, sh_y),
                 (hip_x + (sw - 1) * S, hip_y + 2 * S),
                 (hip_x - (sw - 1) * S, hip_y + 2 * S)]
        pygame.draw.polygon(surf, main, ipts(torso))
        pygame.draw.polygon(surf, shade(main, 0.76), ipts([
            (sh_x, sh_y), (sh_x + sw, sh_y),
            (hip_x + (sw - 1) * S, hip_y + 2 * S), (hip_x, hip_y + 2 * S)]))
        pygame.draw.polygon(surf, OUTLINE, ipts(torso), 2)
        pygame.draw.line(surf, (60, 40, 30), P(hip_x - (sw - 1) * S, hip_y + 0.5 * S),
                         P(hip_x + (sw - 1) * S, hip_y + 0.5 * S), max(2, int(2 * S)))

    if key == "barbarian":
        ell(surf, (236, 226, 206), sh_x - sw + 1 * S, sh_y + 2 * S, 4 * S, 3.4 * S)
    elif key == "dwarf":
        ell(surf, (120, 84, 50), hip_x + sw * 0.9, hip_y, 3 * S, 3 * S)

    # ---- head ----
    ball(surf, skin, (hx, hy), hr)

    if key == "elf":   # pointed ears
        for side in (-1, 1):
            cel(surf, skin, [(hx + side * hr * 0.8, hy - hr * 0.1),
                             (hx + side * hr * 2.0, hy - hr * 0.6),
                             (hx + side * hr * 0.9, hy + hr * 0.35)])

    if key == "barbarian":   # spiky hair
        cel(surf, hair, [
            (hx - hr, hy - hr * 0.1), (hx - hr * 0.9, hy - hr * 1.1),
            (hx - hr * 0.3, hy - hr * 0.8), (hx, hy - hr * 1.4),
            (hx + hr * 0.3, hy - hr * 0.8), (hx + hr * 0.9, hy - hr * 1.1),
            (hx + hr, hy - hr * 0.1), (hx, hy - hr * 0.5)])
    elif key == "dwarf":     # helmet and braided beard
        cel(surf, acc, [(hx - hr * 1.05, hy - hr * 0.1), (hx, hy - hr * 1.35),
                        (hx + hr * 1.05, hy - hr * 0.1)])
        if front:
            cel(surf, hair, [(hx - hr * 0.9, hy + hr * 0.1), (hx + hr * 0.9, hy + hr * 0.1),
                             (hx + hr * 0.6, hy + hr * 1.4), (hx, hy + hr * 1.9),
                             (hx - hr * 0.6, hy + hr * 1.4)])
    elif key == "magician":  # pointed hat
        ell(surf, main, hx, hy - hr * 0.6, hr * 1.5, hr * 0.35)
        cel(surf, main, [(hx - hr * 0.9, hy - hr * 0.7), (hx + hr * 0.9, hy - hr * 0.7),
                         (hx + hr * 0.2 - fx * 2 * S, hy - hr * 2.6)])
        pygame.draw.circle(surf, acc, P(hx + hr * 0.1 - fx * 2 * S, hy - hr * 2.0), max(1, int(1.3 * S)))
    elif key == "elf":       # swept blonde hair
        cel(surf, hair, [(hx - hr, hy), (hx - hr * 0.9, hy - hr * 1.0),
                         (hx, hy - hr * 1.15), (hx + hr * 0.9, hy - hr * 1.0),
                         (hx + hr, hy)])

    # face: shows the eyes when turned toward the viewer, hair when walking away
    if front:
        eye_r = max(1.5, 1.8 * S)
        ex = fx * hr * 0.35
        if turn > 0.8:                       # pure profile: a single eye on the facing side
            eye(surf, (hx + fx * 2.2 * S, hy + 0.6 * S), eye_r, fx, blink)
        else:
            spread = 2.6 * S * (1 - 0.6 * turn)
            for side in (-1, 1):
                eye(surf, (hx + side * spread + ex, hy + 0.6 * S), eye_r, fx, blink)
        pygame.draw.line(surf, OUTLINE, P(hx + ex - 1.5 * S, hy + 3.2 * S),
                         P(hx + ex + 1.5 * S, hy + 3.2 * S), max(1, int(S)))
    else:
        ball(surf, hair, (hx, hy - hr * 0.1), hr * 0.95)

    # ---- front (weapon) arm ----
    limb(surf, shR_pt, elbowR, 4.2 * S, main)
    limb(surf, elbowR, handR, 3.8 * S, skin)
    ball(surf, skin, handR, 2.3 * S)

    # ---- weapon, held along the forearm ----
    fa = armR + bendR
    wd = (math.sin(fa), math.cos(fa))
    perp = (-wd[1], wd[0])
    wood = (110, 74, 44)
    steel = (196, 202, 214)
    weapon = c["weapon"]

    if weapon == "axe":
        tip = off(handR, wd, 17 * S)
        pygame.draw.line(surf, OUTLINE, P(*handR), P(*tip), max(3, int(3.5 * S)))
        pygame.draw.line(surf, wood, P(*handR), P(*tip), max(2, int(2 * S)))
        head = [off(off(tip, perp, 6 * S), wd, -4 * S), off(off(tip, perp, 6 * S), wd, 3 * S),
                off(tip, wd, 3 * S), off(tip, wd, -2 * S)]
        cel(surf, steel, head)
    elif weapon == "staff":
        tip = off(handR, wd, 26 * S)
        pygame.draw.line(surf, OUTLINE, P(*handR), P(*tip), max(3, int(3 * S)))
        pygame.draw.line(surf, wood, P(*handR), P(*tip), max(2, int(2 * S)))
        pulse = 4.2 * S + math.sin(t * 5) * 0.8 * S
        ball(surf, shade(acc, 0.6), tip, pulse + 2)
        pygame.draw.circle(surf, acc, P(*tip), max(1, int(pulse)))
        pygame.draw.circle(surf, (250, 252, 255), P(*tip), max(1, int(pulse * 0.4)))
    elif weapon == "hammer":
        tip = off(handR, wd, 14 * S)
        pygame.draw.line(surf, OUTLINE, P(*handR), P(*tip), max(3, int(3.5 * S)))
        pygame.draw.line(surf, wood, P(*handR), P(*tip), max(2, int(2 * S)))
        head = [off(off(tip, perp, -5 * S), wd, -3 * S), off(off(tip, perp, 5 * S), wd, -3 * S),
                off(off(tip, perp, 5 * S), wd, 3 * S), off(off(tip, perp, -5 * S), wd, 3 * S)]
        cel(surf, steel, head)
    else:  # dagger
        tip = off(handR, wd, 11 * S)
        pygame.draw.line(surf, OUTLINE, P(*handR), P(*tip), max(3, int(3.5 * S)))
        pygame.draw.line(surf, steel, P(*handR), P(*tip), max(1, int(2 * S)))
        guard = off(handR, wd, 1 * S)
        pygame.draw.line(surf, OUTLINE, P(*off(guard, perp, -3 * S)), P(*off(guard, perp, 3 * S)), 2)


# ----------------------------------------------------------------------------
# Particles
# ----------------------------------------------------------------------------
class Particle:
    def __init__(self, x, y, color, rng, speed=2.0, life=0.5, size=2, z=0.0):
        ang = rng.uniform(0, 2 * math.pi)
        s = rng.uniform(0.3, 1.0) * speed
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(ang) * s, math.sin(ang) * s
        self.z = z
        self.vz = rng.uniform(40, 120)
        self.life = life * rng.uniform(0.7, 1.2)
        self.max_life = self.life
        self.color = color
        self.size = size

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.z += self.vz * dt
        self.vz -= 260 * dt
        self.vx *= 1 - 3 * dt
        self.vy *= 1 - 3 * dt
        self.life -= dt
        return self.life > 0 and self.z > -2


# ----------------------------------------------------------------------------
# Entities
# ----------------------------------------------------------------------------
class Player:
    def __init__(self, key):
        c = CLASSES[key]
        self.key = key
        self.max_hp = c["hp"]
        self.speed = c["speed"]
        self.base_dmg = c["dmg"]
        self.reach = c["reach"]
        self.cooldown = c["cooldown"]
        self.r = 0.3
        self.x = self.y = 0.0
        self.hp = self.max_hp
        self.fx, self.fy = 0.0, 1.0      # heading in world tiles (target)
        self.dx, self.dy = 0.0, 1.0      # heading the body is currently turned to
        self.walk = 0.0
        self.moving = False
        self.attack_t = 0.0
        self.swing = 0.0
        self.inv = 0.0


class Enemy:
    def __init__(self, kind, x, y, rng):
        s = ENEMY_TYPES[kind]
        self.kind = kind
        self.x, self.y = x, y
        self.hp = self.max_hp = s["hp"]
        self.speed = s["speed"]
        self.dmg = s["dmg"]
        self.r = s["radius"]
        self.pts = s["points"]
        self.color = s["color"]
        self.phase = rng.uniform(0, 6.28)
        self.wander = rng.uniform(0, 6.28)
        self.wander_t = rng.uniform(0.5, 2.0)
        self.attack_t = 0.0
        self.hurt_t = 0.0

    def update(self, dt, level, player, rng, game):
        self.phase += dt * 5
        self.attack_t = max(0.0, self.attack_t - dt)
        self.hurt_t = max(0.0, self.hurt_t - dt)

        dx, dy = player.x - self.x, player.y - self.y
        dist = math.hypot(dx, dy)

        if dist < 6.5:
            mx, my = unit(dx, dy)
            if dist > 0.55:
                level.move(self, mx * self.speed * dt, my * self.speed * dt)
        else:
            self.wander_t -= dt
            if self.wander_t <= 0:
                self.wander = rng.uniform(0, 6.28)
                self.wander_t = rng.uniform(1.0, 3.0)
            wx = math.cos(self.wander) * self.speed * 0.35 * dt
            wy = math.sin(self.wander) * self.speed * 0.35 * dt
            level.move(self, wx, wy)

        if dist < 0.7 and self.attack_t <= 0:
            self.attack_t = 1.1
            game.player_hurt(self.dmg)


class Level:
    def __init__(self, depth, rng):
        self.depth = depth
        self.grid = [[WALL] * MAP_W for _ in range(MAP_H)]
        self.rooms = self._carve(rng)
        self.start = self.rooms[0].center
        self.stairs = self.rooms[-1].center
        self.grid[self.stairs[1]][self.stairs[0]] = STAIRS
        self.wall_mask = self._build_wall_mask()
        self.slabs = self._build_slabs()
        self.torches = self._place_torches(rng)
        self.enemies = []
        self.pickups = []
        self._spawn_enemies(rng)

    # -- generation ---------------------------------------------------------
    def _carve(self, rng):
        rooms = []
        target = 10 + min(self.depth, 4)
        for _ in range(400):
            if len(rooms) >= target:
                break
            w, h = rng.randint(5, 9), rng.randint(5, 9)
            x = rng.randint(2, MAP_W - w - 3)
            y = rng.randint(2, MAP_H - h - 3)
            r = pygame.Rect(x, y, w, h)
            if any(r.inflate(4, 4).colliderect(o) for o in rooms):
                continue
            for yy in range(y, y + h):
                for xx in range(x, x + w):
                    self.grid[yy][xx] = FLOOR
            if rooms:
                ax, ay = rooms[-1].center
                bx, by = r.center
                self._corridor(ax, ay, bx, by, rng)
            rooms.append(r)
        return rooms

    def _corridor(self, x1, y1, x2, y2, rng):
        if rng.random() < 0.5:
            self._hline(x1, x2, y1)
            self._vline(y1, y2, x2)
        else:
            self._vline(y1, y2, x1)
            self._hline(x1, x2, y2)

    def _hline(self, x1, x2, y):
        """Horizontal corridor, CORRIDOR_W tiles tall."""
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for k in range(CORRIDOR_W):
                if y + k < MAP_H:
                    self.grid[y + k][x] = FLOOR

    def _vline(self, y1, y2, x):
        """Vertical corridor, CORRIDOR_W tiles wide."""
        for y in range(min(y1, y2), max(y1, y2) + 1):
            for k in range(CORRIDOR_W):
                if x + k < MAP_W:
                    self.grid[y][x + k] = FLOOR

    def _build_wall_mask(self):
        """Walls touching open ground are the only ones worth drawing."""
        mask = [[False] * MAP_W for _ in range(MAP_H)]
        for y in range(MAP_H):
            for x in range(MAP_W):
                if self.grid[y][x] != WALL:
                    continue
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < MAP_W and 0 <= ny < MAP_H and self.grid[ny][nx] != WALL:
                            mask[y][x] = True
        return mask

    def _open(self, tx, ty):
        return 0 <= tx < MAP_W and 0 <= ty < MAP_H and self.grid[ty][tx] != WALL

    def _build_slabs(self):
        """
        Each wall cell becomes a half-tile-thick plate on the side that faces
        open floor. The same plates are used for drawing and for collision.
        A wall touching only diagonally keeps its full block so it stays solid.
        """
        slabs = [[None] * MAP_W for _ in range(MAP_H)]
        for y in range(MAP_H):
            for x in range(MAP_W):
                if self.grid[y][x] != WALL or not self.wall_mask[y][x]:
                    continue
                rects = []
                if self._open(x + 1, y):
                    rects.append((x + 1 - WALL_T, y, x + 1, y + 1))
                if self._open(x - 1, y):
                    rects.append((x, y, x + WALL_T, y + 1))
                if self._open(x, y + 1):
                    rects.append((x, y + 1 - WALL_T, x + 1, y + 1))
                if self._open(x, y - 1):
                    rects.append((x, y, x + 1, y + WALL_T))
                if not rects:
                    rects.append((x, y, x + 1, y + 1))
                slabs[y][x] = rects
        return slabs

    def _place_torches(self, rng):
        torches = []
        for room in self.rooms:
            if rng.random() < 0.6:
                tx = room.left - 1
                ty = rng.randrange(room.top, room.bottom)
                if tx > 0 and self.grid[ty][tx] == WALL:
                    torches.append((tx, ty))
        return torches

    def _pick_kind(self, rng):
        pool = [("slime", 3)]
        if self.depth >= 1:
            pool.append(("goblin", 3))
        if self.depth >= 2:
            pool += [("skeleton", 3), ("mummy", 2)]
        if self.depth >= 3:
            pool += [("orc", 2), ("wraith", 2)]
        kinds, weights = zip(*pool)
        return rng.choices(kinds, weights)[0]

    def _spawn_enemies(self, rng):
        for room in self.rooms[1:]:
            for _ in range(rng.randint(0, 2 + self.depth // 2)):
                x = rng.randrange(room.left, room.right) + 0.5
                y = rng.randrange(room.top, room.bottom) + 0.5
                e = Enemy(self._pick_kind(rng), x, y, rng)
                e.hp += (self.depth - 1) // 3
                e.max_hp = e.hp
                self.enemies.append(e)

    # -- collision ----------------------------------------------------------
    def point_solid(self, px, py):
        tx, ty = math.floor(px), math.floor(py)
        if tx < 0 or ty < 0 or tx >= MAP_W or ty >= MAP_H:
            return True
        if self.grid[ty][tx] != WALL:
            return False
        for x0, y0, x1, y1 in self.slabs[ty][tx]:
            if x0 <= px < x1 and y0 <= py < y1:
                return True
        return False

    def blocked(self, x, y, r):
        for px, py in ((x - r, y - r), (x + r, y - r), (x - r, y + r), (x + r, y + r)):
            if self.point_solid(px, py):
                return True
        return False

    def move(self, ent, dx, dy):
        """Axis-separated movement so the entity slides along walls."""
        nx = ent.x + dx
        if not self.blocked(nx, ent.y, ent.r):
            ent.x = nx
        ny = ent.y + dy
        if not self.blocked(ent.x, ny, ent.r):
            ent.y = ny


# ----------------------------------------------------------------------------
# Enemy drawing (cartoon style)
# ----------------------------------------------------------------------------
def draw_slime(surf, e, px, py, look, col):
    draw_shadow(surf, px, py, 28, 12)
    squish = math.sin(e.phase) * 1.5
    ell(surf, col, px, py - 9, 13 + squish, 10 - squish)
    ell(surf, shade(col, 1.35), px - 4, py - 14, 3.5, 2.2, outline=False)
    for ox in (-4, 4):
        eye(surf, (px + ox, py - 11), 2.8, look[0], False)


def draw_skeleton(surf, e, px, py, look, col):
    draw_shadow(surf, px, py, 28, 12)
    stride = math.sin(e.phase) * 3
    limb(surf, (px - 2, py - 6), (px - 2 + stride, py), 3.5, col)
    limb(surf, (px + 2, py - 6), (px + 2 - stride, py), 3.5, col)
    limb(surf, (px, py - 6), (px, py - 26), 3.5, col)
    for k in range(3):
        y = py - 22 + k * 4
        limb(surf, (px - 5, y), (px + 5, y), 2, col)
    limb(surf, (px, py - 24), (px - 7 + stride, py - 16), 3, col)
    limb(surf, (px, py - 24), (px + 7 - stride, py - 16), 3, col)
    ball(surf, col, (px, py - 33), 6.5)
    pygame.draw.circle(surf, (20, 18, 20), P(px - 2.2 + look[0], py - 34), 1.6)
    pygame.draw.circle(surf, (20, 18, 20), P(px + 2.2 + look[0], py - 34), 1.6)


def draw_goblin(surf, e, px, py, look, col):
    draw_shadow(surf, px, py, 22, 10)
    cloth = (120, 78, 40)
    steel = (196, 202, 214)
    stride = math.sin(e.phase) * 3
    bob = abs(math.sin(e.phase)) * 1.2
    limb(surf, (px - 2, py - 6), (px - 2 + stride, py), 3.5, cloth)
    limb(surf, (px + 2, py - 6), (px + 2 - stride, py), 3.5, cloth)
    cel(surf, cloth, [(px - 5, py - 16 - bob), (px + 5, py - 16 - bob),
                      (px + 4, py - 7), (px - 4, py - 7)], 1)
    limb(surf, (px - 4, py - 15 - bob), (px - 8 + stride * 0.6, py - 8), 2.8, col)
    hand = (px + 8 - stride * 0.6, py - 9)
    limb(surf, (px + 4, py - 15 - bob), hand, 2.8, col)
    pygame.draw.line(surf, OUTLINE, P(*hand), P(hand[0] + 2, hand[1] - 6), 3)
    pygame.draw.line(surf, steel, P(*hand), P(hand[0] + 2, hand[1] - 6), 1)
    hy = py - 24 - bob
    for side in (-1, 1):
        cel(surf, col, [(px + side * 5, hy), (px + side * 11, hy - 3), (px + side * 5, hy + 3)], 1)
    ball(surf, col, (px, hy), 6.5)
    eye(surf, (px - 2.4, hy - 1), 2.0, look[0], False)
    eye(surf, (px + 2.4, hy - 1), 2.0, look[0], False)
    pygame.draw.line(surf, OUTLINE, P(px - 2.5, hy + 3), P(px + 2.5, hy + 3), 1)


def draw_mummy(surf, e, px, py, look, col):
    draw_shadow(surf, px, py, 26, 11)
    shuffle = math.sin(e.phase) * 1.5
    bob = abs(math.sin(e.phase)) * 0.8
    limb(surf, (px - 3, py - 8), (px - 3 + shuffle, py), 4.5, col)
    limb(surf, (px + 3, py - 8), (px + 3 - shuffle, py), 4.5, col)
    cel(surf, col, [(px - 7, py - 30 - bob), (px + 7, py - 30 - bob),
                    (px + 6, py - 8), (px - 6, py - 8)], 1)
    for k in range(4):
        y = py - 27 + k * 5 - bob
        pygame.draw.line(surf, shade(col, 0.7), P(px - 6, y), P(px + 6, y - 1), 1)
    limb(surf, (px - 6, py - 26 - bob), (px - 13, py - 20), 3.5, col)
    limb(surf, (px + 6, py - 26 - bob), (px + 13, py - 20), 3.5, col)
    ball(surf, col, (px, py - 36 - bob), 6.5)
    pygame.draw.line(surf, (255, 220, 90), P(px - 3 + look[0], py - 37 - bob),
                     P(px - 1 + look[0], py - 37 - bob), 2)
    pygame.draw.line(surf, (255, 220, 90), P(px + 1 + look[0], py - 37 - bob),
                     P(px + 3 + look[0], py - 37 - bob), 2)


def draw_orc(surf, e, px, py, look, col):
    draw_shadow(surf, px, py, 34, 14)
    stride = math.sin(e.phase) * 3.5
    bob = abs(math.sin(e.phase)) * 1.2
    pants = (78, 52, 40)
    leather = (110, 70, 40)
    club_wood = (110, 74, 44)
    limb(surf, (px - 4, py - 8), (px - 4 + stride, py), 6, pants)
    limb(surf, (px + 4, py - 8), (px + 4 - stride, py), 6, pants)
    cel(surf, col, [(px - 11, py - 34 - bob), (px + 11, py - 34 - bob),
                    (px + 9, py - 8), (px - 9, py - 8)])
    cel(surf, leather, [(px - 8, py - 28 - bob), (px + 8, py - 28 - bob),
                        (px + 7, py - 12), (px - 7, py - 12)], 1)
    limb(surf, (px - 10, py - 31 - bob), (px - 14 - stride * 0.5, py - 18), 5, col)
    hand = (px + 14, py - 19 + stride * 0.4)
    limb(surf, (px + 10, py - 31 - bob), hand, 5, col)
    tip = (hand[0] + 5, hand[1] - 16)
    limb(surf, hand, tip, 3.5, club_wood)
    cel(surf, (90, 60, 36), [(tip[0] - 4, tip[1] - 6), (tip[0] + 4, tip[1] - 6),
                             (tip[0] + 5, tip[1] + 4), (tip[0] - 5, tip[1] + 4)], 1)
    hy = py - 42 - bob
    ball(surf, col, (px, hy), 8)
    pygame.draw.line(surf, shade(col, 0.6), P(px - 6, hy - 3), P(px + 6, hy - 3), 2)
    pygame.draw.circle(surf, (255, 70, 50), P(px - 3 + look[0], hy - 1), 2)
    pygame.draw.circle(surf, (255, 70, 50), P(px + 3 + look[0], hy - 1), 2)
    for side in (-1, 1):
        cel(surf, (245, 240, 220), [(px + side * 4, hy + 3), (px + side * 2, hy + 3),
                                    (px + side * 3, hy + 8)], 1)


def draw_wraith(surf, e, px, py, look, col):
    draw_shadow(surf, px, py, 22, 10)
    hover = math.sin(e.phase) * 3
    cy = py - 28 + hover
    cloak = [(px, cy - 24), (px + 12, cy + 8), (px + 8, cy + 22),
             (px, cy + 16), (px - 8, cy + 22), (px - 12, cy + 8)]
    cel(surf, col, cloak)
    ball(surf, shade(col, 0.85), (px, cy - 14), 8)
    pygame.draw.circle(surf, (255, 235, 120), P(px - 3 + look[0], cy - 14), 2)
    pygame.draw.circle(surf, (255, 235, 120), P(px + 3 + look[0], cy - 14), 2)


ENEMY_DRAWERS = {
    "slime": draw_slime,
    "goblin": draw_goblin,
    "skeleton": draw_skeleton,
    "mummy": draw_mummy,
    "orc": draw_orc,
    "wraith": draw_wraith,
}


def draw_enemy(surf, e, px, py, look):
    col = e.color
    if e.hurt_t > 0:
        col = mix(col, (255, 255, 255), 0.7)
    ENEMY_DRAWERS[e.kind](surf, e, px, py, look, col)

    if 0 < e.hp < e.max_hp:
        w = 24
        frac = max(0.0, e.hp / e.max_hp)
        top = py - 60
        pygame.draw.rect(surf, OUTLINE, pygame.Rect(int(px - w / 2) - 1, int(top) - 1, w + 2, 6))
        pygame.draw.rect(surf, (30, 20, 20), pygame.Rect(int(px - w / 2), int(top), w, 4))
        pygame.draw.rect(surf, (220, 60, 60), pygame.Rect(int(px - w / 2), int(top), int(w * frac), 4))


def draw_heart(surf, x, y, size, color):
    r = max(1, int(size * 0.28))
    pygame.draw.circle(surf, OUTLINE, P(x + size * 0.3, y + size * 0.32), r + 1)
    pygame.draw.circle(surf, OUTLINE, P(x + size * 0.7, y + size * 0.32), r + 1)
    pygame.draw.polygon(surf, OUTLINE, ipts([
        (x + size * 0.0, y + size * 0.42), (x + size * 1.0, y + size * 0.42),
        (x + size * 0.5, y + size * 1.0)]))
    pygame.draw.circle(surf, color, P(x + size * 0.3, y + size * 0.32), r)
    pygame.draw.circle(surf, color, P(x + size * 0.7, y + size * 0.32), r)
    pygame.draw.polygon(surf, color, ipts([
        (x + size * 0.05, y + size * 0.42), (x + size * 0.95, y + size * 0.42),
        (x + size * 0.5, y + size * 0.95)]))


def draw_torch(surf, px, py, t, phase):
    """px,py = base of the bracket on the wall."""
    pygame.draw.line(surf, OUTLINE, P(px, py), P(px, py - 12), 4)
    pygame.draw.line(surf, (96, 66, 40), P(px, py), P(px, py - 12), 2)
    flick = math.sin(t * 14 + phase) * 1.5 + math.sin(t * 23 + phase * 2) * 1.0
    tip_x = px + flick * 0.6
    tip_y = py - 22 - abs(flick) * 0.6
    cel(surf, (255, 120, 40), [(px - 5, py - 12), (px + 5, py - 12), (tip_x, tip_y)], 1)
    pygame.draw.polygon(surf, (255, 230, 120),
                        ipts([(px - 2.5, py - 12), (px + 2.5, py - 12), (tip_x, tip_y + 5)]))


# ----------------------------------------------------------------------------
# Game
# ----------------------------------------------------------------------------
class Game:
    def __init__(self, screen):
        self.screen = screen
        self.world = pygame.Surface((SCREEN_W, SCREEN_H))
        self.light = pygame.Surface((SCREEN_W, SCREEN_H))
        self.ghost_layer = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        self.flash_surf = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        self.rng = random.Random()
        self.font = pygame.font.Font(None, 26)
        self.small = pygame.font.Font(None, 21)
        self.big = pygame.font.Font(None, 84)
        self._make_art()

        self.state = "select"        # "select" or "play"
        self.select_idx = 0
        self.class_key = CLASS_ORDER[0]
        self.player = None
        self.depth = 1
        self.score = 0
        self.dead = False
        self.flash = 0.0
        self.particles = []
        self.msg = ""
        self.msg_t = 0.0
        self.level = None

    def _make_art(self):
        r = self.rng
        self.floor_tiles = [make_floor_tile(r, c) for c in
                            ((70, 62, 78), (76, 68, 84), (64, 58, 72), (80, 72, 88))]
        self.stairs_tile = make_stairs_tile(r)
        self.glow_player = make_glow(230, (255, 228, 185))
        self.glow_torch = make_glow(120, (255, 150, 70))
        self.glow_stairs = make_glow(110, (110, 160, 255))

    # -- game state ----------------------------------------------------------
    def start(self, key):
        self.class_key = key
        self.new_game()
        self.state = "play"

    def new_game(self):
        self.depth = 1
        self.score = 0
        self.player = Player(self.class_key)
        self.dead = False
        self.flash = 0.0
        self.particles = []
        self.msg = ""
        self.msg_t = 0.0
        self._load_level()
        self.say("Find the glowing stairs.  Space swings your weapon.", 3.5)

    def _load_level(self):
        self.level = Level(self.depth, self.rng)
        sx, sy = self.level.start
        self.player.x, self.player.y = sx + 0.5, sy + 0.5
        self.particles = []

    def say(self, text, t):
        self.msg = text
        self.msg_t = t

    def _descend(self):
        self.depth += 1
        self.score += 100
        self.player.hp = min(self.player.max_hp, self.player.hp + 2)
        self._load_level()
        self.say(f"Floor {self.depth}", 2.0)

    def _kill(self, e):
        if e in self.level.enemies:
            self.level.enemies.remove(e)
        self.score += e.pts
        for _ in range(12):
            self.particles.append(Particle(e.x, e.y, e.color, self.rng, speed=2.2, life=0.6, size=3, z=12))
        if self.rng.random() < 0.3:
            self.level.pickups.append([e.x, e.y])

    # -- input and combat ----------------------------------------------------
    @staticmethod
    def _read_input(keys):
        mx = my = 0.0
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            mx -= 1
            my -= 1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            mx += 1
            my += 1
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            mx -= 1
            my += 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            mx += 1
            my -= 1
        return mx, my

    def player_attack(self):
        pl = self.player
        if self.dead or pl.attack_t > 0:
            return
        pl.attack_t = pl.cooldown
        pl.swing = SWING_TIME
        cx = pl.x + pl.fx * pl.reach * 0.8
        cy = pl.y + pl.fy * pl.reach * 0.8
        dmg = pl.base_dmg + self.depth // 3
        for e in list(self.level.enemies):
            if math.hypot(e.x - cx, e.y - cy) < 0.85 + e.r:
                e.hp -= dmg
                e.hurt_t = 0.2
                kx, ky = unit(e.x - pl.x, e.y - pl.y)
                self.level.move(e, kx * 0.45, ky * 0.45)
                for _ in range(6):
                    self.particles.append(Particle(e.x, e.y, (255, 230, 140), self.rng,
                                                   speed=2.5, life=0.35, size=2, z=14))
        if pl.key == "magician":
            for _ in range(8):
                self.particles.append(Particle(cx, cy, CLASSES["magician"]["accent"], self.rng,
                                               speed=2.5, life=0.4, size=2, z=18))
        for e in [e for e in self.level.enemies if e.hp <= 0]:
            self._kill(e)

    def player_hurt(self, dmg):
        pl = self.player
        if self.dead or pl.inv > 0:
            return
        pl.hp -= dmg
        pl.inv = 0.8
        self.flash = 1.0
        for _ in range(10):
            self.particles.append(Particle(pl.x, pl.y, (200, 40, 50), self.rng, speed=2.0, life=0.5, size=2, z=20))
        if pl.hp <= 0:
            pl.hp = 0
            self.dead = True
            self.say("You fell in the dark.", 999)
        else:
            self.say("Ouch!", 0.8)

    def _collect_pickups(self):
        pl = self.player
        keep = []
        for x, y in self.level.pickups:
            if math.hypot(x - pl.x, y - pl.y) < 0.5:
                pl.hp = min(pl.max_hp, pl.hp + 2)
                self.say("+2 life", 1.2)
                for _ in range(8):
                    self.particles.append(Particle(x, y, (255, 80, 90), self.rng, speed=1.6, life=0.5, size=2, z=10))
            else:
                keep.append([x, y])
        self.level.pickups = keep

    # -- update --------------------------------------------------------------
    def update(self, dt, keys):
        self.msg_t = max(0.0, self.msg_t - dt)
        self.flash = max(0.0, self.flash - dt * 2)
        self.particles = [p for p in self.particles if p.update(dt)]
        if self.dead:
            return

        pl = self.player
        pl.attack_t = max(0.0, pl.attack_t - dt)
        pl.swing = max(0.0, pl.swing - dt)
        pl.inv = max(0.0, pl.inv - dt)

        mx, my = self._read_input(keys)
        pl.moving = mx != 0 or my != 0
        if pl.moving:
            mx, my = unit(mx, my)
            pl.fx, pl.fy = mx, my
            pl.walk += dt * 11
            self.level.move(pl, mx * pl.speed * dt, my * pl.speed * dt)

        # The body turns gradually toward its heading
        k = min(1.0, dt * TURN_SPEED)
        pl.dx += (pl.fx - pl.dx) * k
        pl.dy += (pl.fy - pl.dy) * k
        ndx, ndy = unit(pl.dx, pl.dy)
        if ndx or ndy:
            pl.dx, pl.dy = ndx, ndy

        for e in self.level.enemies:
            e.update(dt, self.level, pl, self.rng, self)
        self._collect_pickups()

        if self.level.grid[int(pl.y)][int(pl.x)] == STAIRS:
            self._descend()

    # -- rendering: hero select ---------------------------------------------
    def draw_select(self):
        s = self.screen
        t = pygame.time.get_ticks() / 1000.0
        s.fill((10, 8, 14))

        title = self.big.render("EMBERHOLD", True, (240, 190, 90))
        s.blit(title, title.get_rect(center=(SCREEN_W // 2, 56)))
        sub = self.font.render("Choose your champion", True, (200, 190, 210))
        s.blit(sub, sub.get_rect(center=(SCREEN_W // 2, 92)))

        card_w, card_h, gap, y0 = 200, 470, 24, 110
        total = len(CLASS_ORDER) * card_w + (len(CLASS_ORDER) - 1) * gap
        x0 = (SCREEN_W - total) // 2

        for i, key in enumerate(CLASS_ORDER):
            c = CLASSES[key]
            selected = i == self.select_idx
            x = x0 + i * (card_w + gap)
            rect = pygame.Rect(x, y0, card_w, card_h)
            pygame.draw.rect(s, (48, 40, 62) if selected else (30, 25, 40), rect, border_radius=14)
            pygame.draw.rect(s, (255, 200, 90) if selected else (80, 70, 100), rect, 3, border_radius=14)

            feet_y = y0 + 290
            pygame.draw.ellipse(s, (34, 28, 46), pygame.Rect(x + 34, feet_y - 10, card_w - 68, 20))

            swing = None
            if selected:
                ph = t % 2.4
                if ph < 0.4:
                    swing = ph / 0.4
            draw_character(s, key, x + card_w / 2, feet_y, t, swing=swing, scale=1.9)

            name = self.font.render(c["name"].upper(), True, (240, 230, 210))
            s.blit(name, name.get_rect(center=(x + card_w // 2, y0 + 340)))
            for j, line in enumerate(c["desc"]):
                d = self.small.render(line, True, (170, 160, 185))
                s.blit(d, d.get_rect(center=(x + card_w // 2, y0 + 362 + j * 18)))

            stats = [("HP", c["hp"] / 10), ("SPD", c["speed"] / 3.8), ("PWR", c["dmg"] / 2)]
            for j, (label, frac) in enumerate(stats):
                yy = y0 + 402 + j * 24
                lab = self.small.render(label, True, (200, 190, 210))
                s.blit(lab, (x + 14, yy - 7))
                bar = pygame.Rect(x + 58, yy - 5, card_w - 72, 10)
                pygame.draw.rect(s, (20, 16, 26), bar, border_radius=5)
                fill = pygame.Rect(bar.x, bar.y, int(bar.w * min(1.0, frac)), bar.h)
                pygame.draw.rect(s, (230, 120, 60) if selected else (140, 110, 90), fill, border_radius=5)

        hint = self.font.render("LEFT/RIGHT choose   ENTER start   ESC quit", True, (140, 130, 150))
        s.blit(hint, hint.get_rect(center=(SCREEN_W // 2, SCREEN_H - 22)))

    # -- rendering: gameplay -------------------------------------------------
    def draw_play(self):
        L = self.level
        pl = self.player
        t = pygame.time.get_ticks() / 1000.0
        w = self.world
        w.fill((8, 7, 12))

        cam_x, cam_y = iso(pl.x, pl.y)
        ox = SCREEN_W / 2 - cam_x
        oy = SCREEN_H / 2 - cam_y

        def to_s3(x, y, z=0.0):
            ix, iy = iso(x, y)
            return ix + ox, iy + oy - z

        def to_s(x, y):
            return to_s3(x, y, 0.0)

        lantern = (SCREEN_W / 2, SCREEN_H / 2 - 18)
        lights = []
        items = []

        tx0 = max(0, int(pl.x) - VIEW_R)
        tx1 = min(MAP_W, int(pl.x) + VIEW_R)
        ty0 = max(0, int(pl.y) - VIEW_R)
        ty1 = min(MAP_H, int(pl.y) + VIEW_R)

        # Ground first, collecting depth-sorted wall plates
        for ty in range(ty0, ty1):
            row = L.grid[ty]
            for tx in range(tx0, tx1):
                tile = row[tx]
                sx, sy = to_s(tx + 0.5, ty + 0.5)
                if tile == FLOOR:
                    w.blit(self.floor_tiles[(tx * 31 + ty * 17) % 4],
                           (int(sx - TILE_W / 2), int(sy - TILE_H / 2)))
                elif tile == STAIRS:
                    w.blit(self.stairs_tile, (int(sx - TILE_W / 2), int(sy - TILE_H / 2)))
                    lights.append((sx, sy, self.glow_stairs))
                elif L.slabs[ty][tx]:
                    base = WALL_BASES[(tx * 7 + ty * 3) % 2]
                    for x0, y0, x1, y1 in L.slabs[ty][tx]:
                        depth = (x0 + x1 + y0 + y1) / 2
                        items.append((depth, 0, ("wall", x0, y0, x1, y1, base)))

        for tx, ty in L.torches:
            if tx0 <= tx < tx1 and ty0 <= ty < ty1:
                sx, sy = to_s(tx + 0.5, ty + 0.5)
                items.append((tx + ty + 1.05, 1, ("torch", tx, ty, sx, sy)))
                fx_, fy_ = to_s(tx + 1.2, ty + 0.5)
                lights.append((fx_, fy_, self.glow_torch))

        for pk in L.pickups:
            items.append((pk[0] + pk[1], 2, ("heart", pk)))
        enemies_in_view = []
        for e in L.enemies:
            if tx0 - 2 <= e.x <= tx1 + 2 and ty0 - 2 <= e.y <= ty1 + 2:
                items.append((e.x + e.y, 2, ("enemy", e)))
                enemies_in_view.append(e)
        items.append((pl.x + pl.y, 2, ("player", None)))
        items.sort(key=lambda it: (it[0], it[1]))

        # Boxes of characters that wall plates could hide: (depth, screen rect)
        blockers = [(pl.x + pl.y, pygame.Rect(int(SCREEN_W / 2 - 24), int(SCREEN_H / 2 - 66), 48, 72))]
        for e in enemies_in_view:
            ex, ey = to_s(e.x, e.y)
            blockers.append((e.x + e.y, pygame.Rect(int(ex - 22), int(ey - 66), 44, 72)))

        deferred = []
        for depth, _, data in items:
            kind = data[0]
            if kind == "wall":
                _, x0, y0, x1, y1, base = data
                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                sx, sy = to_s(cx, cy)
                near = math.hypot(sx - lantern[0], sy - lantern[1]) < LANTERN_LIGHT_PX
                if near:
                    rect = box_screen_rect(to_s3, x0, y0, x1, y1)
                    if any(d < depth and rect.colliderect(r) for d, r in blockers):
                        deferred.append(data)   # drawn see-through after characters
                        continue
                draw_box(w, to_s3, x0, y0, x1, y1, base)
            elif kind == "torch":
                _, tx, ty, sx, sy = data
                draw_torch(w, sx + 10, sy - WALL_H * 0.5, t, tx * 1.7 + ty)
            elif kind == "heart":
                x, y = data[1]
                px, py = to_s(x, y)
                bob = math.sin(t * 5 + x) * 2
                draw_heart(w, px - 5, py - 16 + bob, 10, (230, 60, 70))
            elif kind == "enemy":
                e = data[1]
                px, py = to_s(e.x, e.y)
                dx, dy = unit(*iso(pl.x - e.x, pl.y - e.y))
                draw_enemy(w, e, px, py, (dx, dy))
            elif kind == "player":
                swing = None
                if pl.swing > 0:
                    swing = 1 - pl.swing / SWING_TIME
                face = unit(*iso(pl.dx, pl.dy))     # the turned body direction
                draw_character(w, pl.key, SCREEN_W / 2, SCREEN_H / 2, t,
                               moving=pl.moving, walk=pl.walk, swing=swing, face=face)

        for p in self.particles:
            px, py = to_s(p.x, p.y)
            r = max(1, int(p.size * p.life / p.max_life))
            pygame.draw.circle(w, p.color, P(px, py - p.z), r)

        # Walls in front of characters, inside the lantern light, drawn translucent
        if deferred:
            layer = self.ghost_layer
            layer.fill((0, 0, 0, 0))
            for _, x0, y0, x1, y1, base in deferred:
                draw_box(layer, to_s3, x0, y0, x1, y1, base)
            layer.set_alpha(GHOST_ALPHA)
            w.blit(layer, (0, 0))

        # Lighting: ambient darkness multiplied by additive light sources
        lights.append((lantern[0], lantern[1], self.glow_player))
        self.light.fill(AMBIENT)
        for lx, ly, glow in lights:
            self.light.blit(glow, (int(lx - glow.get_width() / 2), int(ly - glow.get_height() / 2)),
                            special_flags=pygame.BLEND_ADD)
        w.blit(self.light, (0, 0), special_flags=pygame.BLEND_MULT)

        self.screen.blit(w, (0, 0))
        self._draw_hud()

    def _draw_hud(self):
        s = self.screen
        pl = self.player
        for i in range(pl.max_hp):
            col = (210, 40, 50) if i < pl.hp else (60, 30, 36)
            draw_heart(s, 16 + i * 20, 14, 16, col)

        name = CLASSES[pl.key]["name"].upper()
        label = self.font.render(f"{name}   FLOOR {self.depth}   SCORE {self.score}", True, (230, 220, 200))
        s.blit(label, (16, 40))
        hint = self.font.render("Arrows/WASD move  |  Space attack  |  Esc hero select", True, (140, 130, 150))
        s.blit(hint, (16, SCREEN_H - 26))

        if self.msg and self.msg_t > 0:
            m = self.font.render(self.msg, True, (255, 236, 180))
            s.blit(m, m.get_rect(center=(SCREEN_W // 2, SCREEN_H - 60)))

        if self.flash > 0:
            self.flash_surf.fill((200, 20, 30, int(110 * self.flash)))
            s.blit(self.flash_surf, (0, 0))

        if self.dead:
            veil = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            veil.fill((0, 0, 0, 150))
            s.blit(veil, (0, 0))
            title = self.big.render("YOU FELL", True, (230, 70, 70))
            s.blit(title, title.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2 - 30)))
            sub = self.font.render(f"Score {self.score}   -   R try again   |   Esc hero select",
                                   True, (230, 220, 200))
            s.blit(sub, sub.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2 + 30)))

    def draw(self):
        if self.state == "select":
            self.draw_select()
        else:
            self.draw_play()


# ----------------------------------------------------------------------------
# Entry point
# ----------------------------------------------------------------------------
def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("EMBERHOLD v3")
    clock = pygame.time.Clock()
    game = Game(screen)

    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 1 / 30)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if game.state == "select":
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key in (pygame.K_LEFT, pygame.K_a):
                        game.select_idx = (game.select_idx - 1) % len(CLASS_ORDER)
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        game.select_idx = (game.select_idx + 1) % len(CLASS_ORDER)
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                        game.start(CLASS_ORDER[game.select_idx])
                else:
                    if event.key == pygame.K_ESCAPE:
                        game.state = "select"
                    elif event.key == pygame.K_r and game.dead:
                        game.new_game()
                    elif event.key in (pygame.K_SPACE, pygame.K_j):
                        game.player_attack()

        if game.state == "play":
            game.update(dt, pygame.key.get_pressed())
        game.draw()
        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
