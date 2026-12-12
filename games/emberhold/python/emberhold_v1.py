#!/usr/bin/env python3
"""
EMBERHOLD - an original isometric dungeon crawler written in Python + pygame.

Inspired by the isometric action-adventure genre of 16-bit dungeon crawlers.
All art is generated in code and every name, enemy, and level is original.

Controls
  Arrow keys / WASD   move (screen-relative)
  Space / J           swing sword
  R                   start over after death
  Esc                 quit

Install:  pip install pygame
Run:      python emberhold.py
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
WALL_H = 46                      # height of wall blocks in pixels
MAP_W, MAP_H = 56, 56
VIEW_R = 20                      # tiles rendered around the camera
PLAYER_SPEED = 3.4               # tiles per second
MAX_HP = 8
SWING_TIME = 0.18
ATTACK_COOLDOWN = 0.38

FLOOR, WALL, STAIRS = 0, 1, 2
AMBIENT = (58, 52, 78)

ENEMY_TYPES = {
    "slime":    dict(hp=3, speed=1.3, dmg=1, radius=0.30, points=10,
                     color=(96, 206, 96)),
    "skeleton": dict(hp=5, speed=1.9, dmg=2, radius=0.32, points=25,
                     color=(222, 216, 198)),
    "wraith":   dict(hp=8, speed=1.5, dmg=3, radius=0.34, points=50,
                     color=(150, 112, 222)),
}


# ----------------------------------------------------------------------------
# Math helpers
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


# ----------------------------------------------------------------------------
# Pre-rendered tile art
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


def make_wall_tile(rng, base):
    w, h = TILE_W, TILE_H + WALL_H
    hw, th, wh = w / 2, TILE_H, WALL_H
    surf = pygame.Surface((w, h), pygame.SRCALPHA)

    left = [(0, th / 2), (hw, th), (hw, th + wh), (0, th / 2 + wh)]
    right = [(hw, th), (w, th / 2), (w, th / 2 + wh), (hw, th + wh)]
    top = [(hw, 0), (w, th / 2), (hw, th), (0, th / 2)]

    pygame.draw.polygon(surf, shade(base, 0.66), ipts(left))
    pygame.draw.polygon(surf, shade(base, 0.84), ipts(right))

    # Stone courses along both faces
    rows = 3
    for r in range(1, rows):
        yk = wh * r / rows
        pygame.draw.line(surf, shade(base, 0.45), P(0, th / 2 + yk), P(hw, th + yk))
        pygame.draw.line(surf, shade(base, 0.5), P(hw, th + yk), P(w, th / 2 + yk))

    # Staggered vertical joints
    for r in range(rows):
        y0 = wh * r / rows
        y1 = wh * (r + 1) / rows
        for _ in range(2):
            t = rng.uniform(0.15, 0.85)
            x = hw * t
            ytop = th / 2 + t * th / 2
            pygame.draw.line(surf, shade(base, 0.42), P(x, ytop + y0), P(x, ytop + y1))
            t2 = rng.uniform(0.15, 0.85)
            x2 = hw + hw * t2
            ytop2 = th - t2 * th / 2
            pygame.draw.line(surf, shade(base, 0.5), P(x2, ytop2 + y0), P(x2, ytop2 + y1))

    # Top face with a bevelled edge and a little grime
    pygame.draw.polygon(surf, base, ipts(top))
    pygame.draw.lines(surf, shade(base, 1.22), True, ipts(top), 1)
    for _ in range(6):
        px = rng.uniform(hw * 0.4, hw * 1.6)
        py = rng.uniform(th * 0.3, th * 0.7)
        pygame.draw.circle(surf, shade(base, rng.choice((0.8, 1.1))), P(px, py), 1)
    return surf


def make_glow(radius, color):
    """Grayscale-ish radial falloff used as an additive light source."""
    surf = pygame.Surface((radius * 2, radius * 2))
    surf.fill((0, 0, 0))
    for r in range(radius, 0, -1):
        f = (1 - r / radius) ** 1.5
        col = tuple(int(c * f) for c in color)
        pygame.draw.circle(surf, col, (radius, radius), r)
    return surf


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
    r = 0.3

    def __init__(self):
        self.x = self.y = 0.0
        self.hp = MAX_HP
        self.fx, self.fy = 0.0, 1.0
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
        for x in range(min(x1, x2), max(x1, x2) + 1):
            self.grid[y][x] = FLOOR

    def _vline(self, y1, y2, x):
        for y in range(min(y1, y2), max(y1, y2) + 1):
            self.grid[y][x] = FLOOR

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
        r = rng.random()
        if self.depth >= 3 and r < 0.25:
            return "wraith"
        if self.depth >= 2 and r < 0.55:
            return "skeleton"
        return "slime"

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
    def solid(self, tx, ty):
        if tx < 0 or ty < 0 or tx >= MAP_W or ty >= MAP_H:
            return True
        return self.grid[ty][tx] == WALL

    def blocked(self, x, y, r):
        for px, py in ((x - r, y - r), (x + r, y - r), (x - r, y + r), (x + r, y + r)):
            if self.solid(math.floor(px), math.floor(py)):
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
# Procedural sprites (drawn each frame)
# ----------------------------------------------------------------------------
def draw_shadow(surf, px, py, w=30, h=14):
    sh = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (0, 0, 0, 110), sh.get_rect())
    surf.blit(sh, (int(px - w / 2), int(py - h / 2)))


def draw_torch(surf, px, py, t, phase):
    """px,py = base of the bracket on the wall."""
    pygame.draw.line(surf, (96, 66, 40), P(px, py), P(px, py - 12), 3)
    flick = math.sin(t * 14 + phase) * 1.5 + math.sin(t * 23 + phase * 2) * 1.0
    tip_x = px + flick * 0.6
    tip_y = py - 22 - abs(flick) * 0.6
    pygame.draw.polygon(surf, (255, 120, 40),
                        ipts([(px - 5, py - 12), (px + 5, py - 12), (tip_x, tip_y)]))
    pygame.draw.polygon(surf, (255, 230, 120),
                        ipts([(px - 2.5, py - 12), (px + 2.5, py - 12), (tip_x, tip_y + 5)]))


def draw_heart(surf, x, y, size, color):
    r = max(1, int(size * 0.28))
    pygame.draw.circle(surf, color, P(x + size * 0.3, y + size * 0.32), r)
    pygame.draw.circle(surf, color, P(x + size * 0.7, y + size * 0.32), r)
    pygame.draw.polygon(surf, color, ipts([
        (x + size * 0.05, y + size * 0.42),
        (x + size * 0.95, y + size * 0.42),
        (x + size * 0.5, y + size * 0.95),
    ]))


def draw_player(surf, pl, px, py, t, base_dir):
    draw_shadow(surf, px, py)
    stride = math.sin(pl.walk) * 4 if pl.moving else 0.0
    bob = abs(math.sin(pl.walk)) * 1.5 if pl.moving else 0.0
    by = py - bob

    leg = (40, 36, 52)
    pygame.draw.line(surf, leg, P(px - 3, py - 7), P(px - 3 + stride, py), 4)
    pygame.draw.line(surf, leg, P(px + 3, py - 7), P(px + 3 - stride, py), 4)

    # cape peeking out behind the shoulders
    pygame.draw.polygon(surf, (120, 30, 40),
                        ipts([(px - 9, by - 30), (px + 9, by - 30), (px + 12, by - 6), (px - 12, by - 6)]))

    tunic = (48, 146, 156)
    pygame.draw.polygon(surf, tunic, ipts([(px - 8, by - 30), (px + 8, by - 30),
                                           (px + 7, by - 12), (px - 7, by - 12)]))
    pygame.draw.polygon(surf, shade(tunic, 1.25), ipts([(px - 8, by - 30), (px, by - 30),
                                                        (px, by - 12), (px - 7, by - 12)]))
    pygame.draw.line(surf, (60, 40, 30), P(px - 7, by - 14), P(px + 7, by - 14), 2)

    # head and hair
    pygame.draw.circle(surf, (236, 194, 156), P(px, by - 38), 7)
    pygame.draw.ellipse(surf, (96, 56, 34), pygame.Rect(int(px - 7), int(by - 46), 14, 9))
    ex, ey = base_dir[0] * 1.5, base_dir[1] * 0.8
    pygame.draw.circle(surf, (30, 25, 30), P(px - 2 + ex, by - 38 + ey), 1)
    pygame.draw.circle(surf, (30, 25, 30), P(px + 2 + ex, by - 38 + ey), 1)

    # sword: points along facing, sweeps while attacking
    dsx, dsy = iso(pl.fx, pl.fy)
    dsx, dsy = unit(dsx, dsy)
    base_ang = math.atan2(dsy, dsx)
    if pl.swing > 0:
        f = 1 - pl.swing / SWING_TIME
        ang = base_ang - 1.3 + 2.6 * f
    else:
        ang = base_ang
    hand = (px + math.cos(base_ang) * 8, by - 20 + math.sin(base_ang) * 4)
    tip = (hand[0] + math.cos(ang) * 22, hand[1] + math.sin(ang) * 13)
    pygame.draw.line(surf, (120, 80, 40), P(hand[0], hand[1]),
                     P(hand[0] - math.cos(ang) * 3, hand[1] - math.sin(ang) * 2), 3)
    pygame.draw.line(surf, (214, 220, 236), P(*hand), P(*tip), 3)


def draw_enemy(surf, e, px, py, look):
    col = e.color
    if e.hurt_t > 0:
        col = mix(col, (255, 255, 255), 0.7)
    draw_shadow(surf, px, py, 28 if e.kind != "wraith" else 22, 12)

    if e.kind == "slime":
        squish = math.sin(e.phase) * 2
        body = pygame.Rect(0, 0, int(26 + squish * 1.5), int(20 - squish))
        body.center = P(px, py - 9)
        pygame.draw.ellipse(surf, shade(col, 0.55), body.inflate(3, 3))
        pygame.draw.ellipse(surf, col, body)
        pygame.draw.circle(surf, shade(col, 1.45), P(px - 6, py - 15), 3)
        for ox in (-4, 4):
            pygame.draw.circle(surf, (245, 245, 235), P(px + ox, py - 12), 3)
            pygame.draw.circle(surf, (20, 30, 20), P(px + ox + look[0] * 1.2, py - 12 + look[1] * 1.0), 1)

    elif e.kind == "skeleton":
        stride = math.sin(e.phase) * 3
        dark = shade(col, 0.45)
        pygame.draw.line(surf, dark, P(px - 2, py - 6), P(px - 2 + stride, py), 3)
        pygame.draw.line(surf, dark, P(px + 2, py - 6), P(px + 2 - stride, py), 3)
        pygame.draw.line(surf, col, P(px, py - 6), P(px, py - 26), 3)
        for k in range(3):
            y = py - 22 + k * 4
            pygame.draw.line(surf, col, P(px - 6, y), P(px + 6, y), 2)
        pygame.draw.line(surf, col, P(px, py - 24), P(px - 7 + stride, py - 16), 2)
        pygame.draw.line(surf, col, P(px, py - 24), P(px + 7 - stride, py - 16), 2)
        pygame.draw.circle(surf, col, P(px, py - 33), 6)
        pygame.draw.circle(surf, (20, 18, 20), P(px - 2, py - 34), 1)
        pygame.draw.circle(surf, (20, 18, 20), P(px + 2, py - 34), 1)

    else:  # wraith
        hover = math.sin(e.phase) * 3
        cloak = pygame.Surface((40, 58), pygame.SRCALPHA)
        pts = [(20, 4), (34, 46), (26, 54), (20, 46), (14, 54), (6, 46)]
        pygame.draw.polygon(cloak, (col[0], col[1], col[2], 170), pts)
        pygame.draw.circle(cloak, (col[0], col[1], col[2], 210), (20, 16), 9)
        pygame.draw.circle(cloak, (255, 235, 120), (17 + int(look[0]), 16), 2)
        pygame.draw.circle(cloak, (255, 235, 120), (23 + int(look[0]), 16), 2)
        surf.blit(cloak, (int(px - 20), int(py - 50 + hover)))

    if e.hp < e.max_hp and e.hp > 0:
        w = 24
        frac = max(0.0, e.hp / e.max_hp)
        top = py - 54
        pygame.draw.rect(surf, (30, 20, 20), pygame.Rect(int(px - w / 2), int(top), w, 4))
        pygame.draw.rect(surf, (220, 60, 60), pygame.Rect(int(px - w / 2), int(top), int(w * frac), 4))


# ----------------------------------------------------------------------------
# Game
# ----------------------------------------------------------------------------
class Game:
    def __init__(self, screen):
        self.screen = screen
        self.world = pygame.Surface((SCREEN_W, SCREEN_H))
        self.light = pygame.Surface((SCREEN_W, SCREEN_H))
        self.flash_surf = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        self.rng = random.Random()
        self.font = pygame.font.Font(None, 26)
        self.big = pygame.font.Font(None, 84)
        self._make_art()
        self.new_game()

    def _make_art(self):
        r = self.rng
        self.floor_tiles = [make_floor_tile(r, c) for c in
                            ((70, 62, 78), (76, 68, 84), (64, 58, 72), (80, 72, 88))]
        self.wall_tiles = [make_wall_tile(r, c) for c in ((110, 100, 118), (96, 90, 108))]
        self.stairs_tile = make_stairs_tile(r)
        self.glow_player = make_glow(230, (255, 228, 185))
        self.glow_torch = make_glow(120, (255, 150, 70))
        self.glow_stairs = make_glow(110, (110, 160, 255))

    # -- game state ----------------------------------------------------------
    def new_game(self):
        self.depth = 1
        self.score = 0
        self.player = Player()
        self.dead = False
        self.flash = 0.0
        self.particles = []
        self.msg = ""
        self.msg_t = 0.0
        self._load_level()
        self.say("Find the glowing stairs.  Space swings your sword.", 3.5)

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
        self.player.hp = min(MAX_HP, self.player.hp + 2)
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
        pl.attack_t = ATTACK_COOLDOWN
        pl.swing = SWING_TIME
        hx, hy = pl.x + pl.fx * 0.75, pl.y + pl.fy * 0.75
        dmg = 1 + self.depth // 3
        for e in list(self.level.enemies):
            if math.hypot(e.x - hx, e.y - hy) < 0.9 + e.r:
                e.hp -= dmg
                e.hurt_t = 0.2
                kx, ky = unit(e.x - pl.x, e.y - pl.y)
                self.level.move(e, kx * 0.45, ky * 0.45)
                for _ in range(6):
                    self.particles.append(Particle(e.x, e.y, (255, 230, 140), self.rng,
                                                   speed=2.5, life=0.35, size=2, z=14))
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
            self.say("You fell in the dark.  Press R to try again.", 999)
        else:
            self.say("Ouch!", 0.8)

    def _collect_pickups(self):
        pl = self.player
        keep = []
        for x, y in self.level.pickups:
            if math.hypot(x - pl.x, y - pl.y) < 0.5:
                pl.hp = min(MAX_HP, pl.hp + 2)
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
            self.level.move(pl, mx * PLAYER_SPEED * dt, my * PLAYER_SPEED * dt)

        for e in self.level.enemies:
            e.update(dt, self.level, pl, self.rng, self)
        self._collect_pickups()

        if self.level.grid[int(pl.y)][int(pl.x)] == STAIRS:
            self._descend()

    # -- rendering -----------------------------------------------------------
    def draw(self):
        L = self.level
        pl = self.player
        t = pygame.time.get_ticks() / 1000.0
        w = self.world
        w.fill((8, 7, 12))

        cam_x, cam_y = iso(pl.x, pl.y)
        ox = SCREEN_W / 2 - cam_x
        oy = SCREEN_H / 2 - cam_y

        def to_s(x, y):
            ix, iy = iso(x, y)
            return ix + ox, iy + oy

        lights = []
        items = []

        tx0 = max(0, int(pl.x) - VIEW_R)
        tx1 = min(MAP_W, int(pl.x) + VIEW_R)
        ty0 = max(0, int(pl.y) - VIEW_R)
        ty1 = min(MAP_H, int(pl.y) + VIEW_R)

        # Ground first, then collect depth-sorted solids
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
                elif L.wall_mask[ty][tx]:
                    items.append((tx + ty + 1.0, 0, ("wall", tx, ty, sx, sy)))

        for tx, ty in L.torches:
            if tx0 <= tx < tx1 and ty0 <= ty < ty1:
                sx, sy = to_s(tx + 0.5, ty + 0.5)
                items.append((tx + ty + 1.05, 1, ("torch", tx, ty, sx, sy)))
                fx, fy = to_s(tx + 1.2, ty + 0.5)
                lights.append((fx, fy, self.glow_torch))

        for pk in L.pickups:
            items.append((pk[0] + pk[1], 2, ("heart", pk)))
        for e in L.enemies:
            if tx0 - 2 <= e.x <= tx1 + 2 and ty0 - 2 <= e.y <= ty1 + 2:
                items.append((e.x + e.y, 2, ("enemy", e)))
        items.append((pl.x + pl.y, 2, ("player", None)))

        items.sort(key=lambda it: (it[0], it[1]))

        for _, _, data in items:
            kind = data[0]
            if kind == "wall":
                _, tx, ty, sx, sy = data
                spr = self.wall_tiles[(tx * 7 + ty * 3) % 2]
                w.blit(spr, (int(sx - TILE_W / 2), int(sy - (WALL_H + TILE_H / 2))))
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
                draw_player(w, pl, SCREEN_W / 2, SCREEN_H / 2, t, unit(*iso(pl.fx, pl.fy)))

        for p in self.particles:
            px, py = to_s(p.x, p.y)
            r = max(1, int(p.size * p.life / p.max_life))
            pygame.draw.circle(w, p.color, P(px, py - p.z), r)

        # Lighting: ambient darkness, multiplied by additive light sources
        lights.append((SCREEN_W / 2, SCREEN_H / 2 - 18, self.glow_player))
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
        for i in range(MAX_HP):
            col = (210, 40, 50) if i < pl.hp else (60, 30, 36)
            draw_heart(s, 16 + i * 20, 14, 16, col)

        label = self.font.render(f"FLOOR {self.depth}   SCORE {self.score}", True, (230, 220, 200))
        s.blit(label, (16, 40))
        hint = self.font.render("Arrows/WASD move  |  Space attack  |  Esc quit", True, (140, 130, 150))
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
            sub = self.font.render(f"Score {self.score}   -   press R to descend again", True, (230, 220, 200))
            s.blit(sub, sub.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2 + 30)))


# ----------------------------------------------------------------------------
# Entry point
# ----------------------------------------------------------------------------
def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("EMBERHOLD")
    clock = pygame.time.Clock()
    game = Game(screen)

    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 1 / 30)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r and game.dead:
                    game.new_game()
                elif event.key in (pygame.K_SPACE, pygame.K_j):
                    game.player_attack()

        keys = pygame.key.get_pressed()
        game.update(dt, keys)
        game.draw()
        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
