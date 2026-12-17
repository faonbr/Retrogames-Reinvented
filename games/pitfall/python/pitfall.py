#!/usr/bin/env python3
"""Jungle Runner: a jungle run in isometric view.

Run to the goal of each stage. Left/Right slide across the path. Space jumps.
Press Space again while in reach of a vine to grab it, and Space again to let go.
Lakes and rivers drown you if you land in them. Animals and obstacles cost health.
"""
import math
import random
import sys

import pygame

W, H = 1024, 640
FPS = 60
SUB = 2
DT = 1.0 / (FPS * SUB)
K = 3.2                       # pixels per metre
C = 0.6325
CK = C * K
VX, VY = W * 0.25, H * 0.75   # the runner stays halfway between the bottom-left corner and the centre

RUN = 108.0                   # m/s along the path
SLIDE = 60.0                  # m/s sideways
CORR = 90.0                   # half-width of the jungle (m)
GRAV = 9.8
CHAR_H = 12.5                 # the runner's height in metres (his sprite is 40 px tall)
JUMP_VZ = 15.65               # peak 1 x CHAR_H (12.5 m), about 3.2 s in the air
LAUNCH_VZ = 2.0               # small hop when letting go of a vine
GRAB_OMEGA = 1.5              # swing speed when the vine is grabbed (rad/s)
VINE_L = 4.0                  # vine length (m)
VINE_Z = 8.0                  # height the vine hangs from
HAND = 1.8                    # hands are this far above the feet
GRAB_RANGE = 3.0              # horizontal reach for grabbing a vine (m)
PLAYER_HALF = 0.8
INVULN = 1.0                  # seconds of invulnerability after a hit
MAX_HEALTH = 100
CHECK_GAP = 300.0             # a checkpoint every 300 m
JAG_SPEED = 14.0
BIRD_SPEED = 12.0

STAGES = [
    dict(name="Stage 1: Forest edge", len=900.0, density=0.8, seed=11, sky=(150, 205, 185)),
    dict(name="Stage 2: Deep jungle", len=1000.0, density=1.0, seed=22, sky=(120, 190, 160)),
    dict(name="Stage 3: River temple", len=1100.0, density=1.2, seed=33, sky=(140, 200, 200)),
]

TEXT = (240, 245, 240)
MUTED = (170, 200, 170)
GOLD = (255, 205, 90)
RED = (235, 80, 70)
GREEN = (100, 220, 120)
INK = (20, 26, 20)

# Hazard kinds: (zlo, zhi, damage, radius). A hit needs zlo <= z < zhi.
KINDS = {
    "rock":  (0.0, 2.6, 25, 1.6),
    "tree":  (0.0, 5.0, 30, 1.2),
    "snake": (0.0, 1.2, 20, 1.2),
    "jaguar": (0.0, 2.0, 35, 1.6),
    "bird":  (4.0, 10.0, 15, 1.6),
}


def clamp(x, a, b):
    return a if x < a else b if x > b else x


def project(du, dv, z):
    """Path offset (metres) and height to screen pixels."""
    return (VX + (du + dv) * CK, VY + (dv - du) * CK - z * K)


def hash01(i, j, salt=0):
    h = (i * 374761393 + j * 668265263 + salt * 982451653) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def on_screen(points, margin=40):
    return any(-margin < x < W + margin and -margin < y < H + margin for x, y in points)


def build_stage(idx):
    """Deterministic layout for one stage: water with vines, solid obstacles and animals."""
    cfg = STAGES[idx]
    rng = random.Random(cfg["seed"])
    L = cfg["len"]
    water, vines, solids, animals = [], [], [], []

    # lakes and rivers, each with a vine hanging over it
    u = 180.0
    while u < L - 170:
        if rng.random() < 0.5:
            ln = rng.uniform(8, 13)
            c = rng.uniform(-18, 18)
            w = dict(kind="lake", u0=u, u1=u + ln, v0=c - 7, v1=c + 7)
            vine_v = c
        else:
            ln = rng.uniform(6, 9)
            w = dict(kind="river", u0=u, u1=u + ln, v0=-CORR - 6, v1=CORR + 6)
            vine_v = rng.uniform(-10, 10)
        water.append(w)
        vines.append(dict(u=u + ln / 2, v=vine_v, alive=True))
        u += ln + rng.uniform(140, 200) / cfg["density"]

    def near_water(x):
        return any(w["u0"] - 8 <= x <= w["u1"] + 8 for w in water)

    # obstacles and animals, spaced along the path
    u = 60.0
    while u < L - 60:
        u += rng.uniform(28, 48) / cfg["density"]
        if u > L - 60 or near_water(u):
            continue
        r = rng.random()
        v = rng.uniform(-30, 30)
        if r < 0.3:
            solids.append(dict(kind="rock", u=u, v=v, home=u))
        elif r < 0.55:
            solids.append(dict(kind="tree", u=u, v=v, home=u))
        elif r < 0.75:
            animals.append(dict(kind="snake", u=u, v=rng.uniform(-20, 20), home=u, alive=True))
        elif r < 0.9:
            animals.append(dict(kind="jaguar", u=u, v=v, home=u, alive=True, active=False))
        else:
            animals.append(dict(kind="bird", u=u + 30, v=v, home=u + 30, alive=True))
    for s in solids:
        s["alive"] = True
    return dict(name=cfg["name"], len=L, sky=cfg["sky"], water=water, vines=vines,
                solids=solids, animals=animals)


class Game:
    def __init__(self, surf, seed=None):
        self.surf = surf
        self.rng = random.Random(seed)
        self.font = pygame.font.Font(None, 26)
        self.font_big = pygame.font.Font(None, 40)
        self.font_huge = pygame.font.Font(None, 84)
        self.shadow = pygame.Surface((50, 24), pygame.SRCALPHA)
        pygame.draw.ellipse(self.shadow, (0, 0, 0, 90), self.shadow.get_rect())
        self.state = "menu"
        self.stage_index = 0
        self.stage = build_stage(0)
        self.lives = 3
        self.bonus = 0
        self.score = 0.0
        self.msg = ""
        self.msg_t = 0.0
        self.timer = 0.0
        self.t = 0.0
        self.dir_s = 0
        self.fx = []
        self.begin_stage(0, fresh=True)
        self.state = "menu"

    def say(self, text, seconds):
        self.msg = text
        self.msg_t = seconds

    # ------------------------------------------------------------ setup ----
    def begin_stage(self, index, fresh=False):
        self.stage_index = index
        self.stage = build_stage(index)
        self.D = 0.0
        self.s = 0.0
        self.z = 0.0
        self.vz = 0.0
        self.vine = None
        self.theta = 0.0
        self.omega = 0.0
        self.vu = RUN
        self.health = MAX_HEALTH
        self.invuln = 0.0
        self.cp_u = 0.0
        self.cp_next = CHECK_GAP
        self.level_t = 0.0
        self.fx = []
        self.state = "play"
        if not fresh:
            self.say(self.stage["name"], 2.5)

    def start(self):
        self.lives = 3
        self.bonus = 0
        self.score = 0.0
        self.begin_stage(0)

    def respawn(self):
        """Back to the last checkpoint with full health, after losing a life."""
        self.D = self.cp_u
        self.s = 0.0
        self.z = 0.0
        self.vz = 0.0
        self.vine = None
        self.vu = RUN
        self.health = MAX_HEALTH
        self.invuln = INVULN
        for a in self.stage["animals"]:
            a["alive"] = True
            a["u"] = a["home"]
            a["active"] = False
        for w in self.stage["vines"]:
            w["alive"] = True
        self.state = "play"
        self.say("CHECKPOINT", 1.5)

    # ------------------------------------------------------------ input ----
    def update(self, frame_dt, held, pressed):
        self.t += frame_dt
        self.msg_t = max(0.0, self.msg_t - frame_dt)
        for f in self.fx:
            f["t"] += frame_dt
        self.fx = [f for f in self.fx if f["t"] < f["max"]]

        if self.state == "menu":
            if "enter" in pressed or "jump" in pressed:
                self.start()
            return
        if self.state == "play" and "esc" in pressed:
            self.state = "menu"
            return
        if self.state in ("dead", "clear"):
            self.timer -= frame_dt
            if self.timer <= 0:
                if self.state == "clear":
                    if self.stage_index + 1 < len(STAGES):
                        self.begin_stage(self.stage_index + 1)
                    else:
                        self.state = "win"
                elif self.lives > 0:
                    self.respawn()
                else:
                    self.state = "over"
            return
        if self.state in ("over", "win"):
            if "enter" in pressed or "jump" in pressed:
                self.state = "menu"
            return

        dt = frame_dt / SUB
        for k in range(SUB):
            self.sim(dt, held, pressed if k == 0 else set())
            if self.state != "play":
                break

    # ------------------------------------------------------------ physics ----
    def sim(self, dt, held, pressed):
        self.level_t += dt
        if self.invuln > 0:
            self.invuln -= dt
        self.dir_s = ("right" in held) - ("left" in held)
        self.s += self.dir_s * SLIDE * dt
        self.s = clamp(self.s, -CORR, CORR)

        if self.vine is not None:
            # swinging: a pendulum from the vine, until the player lets go with Space
            self.omega += (-(GRAV / VINE_L) * math.sin(self.theta) - 0.05 * self.omega) * dt
            self.theta = clamp(self.theta + self.omega * dt, -1.2, 1.2)
            self.D = self.vine["u"] + VINE_L * math.sin(self.theta)
            self.z = VINE_Z - VINE_L * math.cos(self.theta) - HAND
            self.vz = 0.0
            if "jump" in pressed:
                # letting go keeps the swing's forward speed: release early or on the way back and you fall short
                self.vu = clamp(VINE_L * self.omega * math.cos(self.theta), 0.0, RUN + 4.0)
                self.vine = None
                self.vz = LAUNCH_VZ
            return

        self.D += self.vu * dt
        self.score += self.vu * dt / 10.0
        if self.z > 0 or self.vz != 0:
            if "jump" in pressed and self.try_grab():
                return
            self.vz -= GRAV * dt
            self.z += self.vz * dt
            if self.z <= 0:
                self.z = 0.0
                self.vz = 0.0
                self.vu = RUN
        elif "jump" in pressed:
            # lift off within this step, so the water check sees the runner in the air
            self.vz = JUMP_VZ
            self.z += self.vz * dt

        self.check_hazards()
        if self.state != "play":
            return
        self.update_animals(dt)

        if self.D >= self.cp_next:
            self.cp_u = self.D
            self.cp_next += CHECK_GAP
            self.say("CHECKPOINT", 1.5)
        if self.D >= self.stage["len"]:
            self.clear_stage()

    def try_grab(self):
        hand = self.z + HAND
        if not (VINE_Z - VINE_L - 1.0 <= hand <= VINE_Z + 1.0):
            return False
        for w in self.stage["vines"]:
            if w["alive"] and abs(w["u"] - self.D) < GRAB_RANGE and abs(w["v"] - self.s) < GRAB_RANGE:
                self.vine = w
                self.theta = math.asin(clamp((self.D - w["u"]) / VINE_L, -0.9, 0.9))
                self.omega = GRAB_OMEGA
                self.score += 25
                return True
        return False

    def check_hazards(self):
        D, s = self.D, self.s
        if self.z <= 0.05:
            for w in self.stage["water"]:
                if w["u0"] <= D <= w["u1"] and w["v0"] <= s <= w["v1"]:
                    self.lose_life("fell in the water")
                    return
        for obj in self.stage["solids"] + self.stage["animals"]:
            if not obj["alive"]:
                continue
            zlo, zhi, dmg, r = KINDS[obj["kind"]]
            if abs(obj["u"] - D) < r + PLAYER_HALF and abs(obj["v"] - s) < r + PLAYER_HALF and zlo <= self.z < zhi:
                self.damage(dmg, obj["kind"])
                return

    def update_animals(self, dt):
        for a in self.stage["animals"]:
            if not a["alive"]:
                continue
            rel = a["u"] - self.D
            if a["kind"] == "jaguar":
                if not a["active"] and 0 < rel < 70:
                    a["active"] = True
                if a["active"]:
                    a["u"] -= JAG_SPEED * dt
                    if rel < -25:
                        a["alive"] = False
            elif a["kind"] == "bird":
                a["u"] -= BIRD_SPEED * dt
                if rel < -40:
                    a["alive"] = False

    def damage(self, amount, why):
        if self.invuln > 0 or self.state != "play":
            return
        self.health -= amount
        self.invuln = INVULN
        self.fx.append(dict(du=0.0, dv=0.0, z=self.z, t=0.0, max=0.4, big=False))
        self.say(f"HIT: {why.upper()}", 1.0)
        if self.health <= 0:
            self.health = 0
            self.lose_life("worn out")

    def lose_life(self, reason):
        if self.state != "play":
            return
        self.vine = None
        self.fx.append(dict(du=0.0, dv=0.0, z=self.z, t=0.0, max=0.9, big=True))
        self.lives -= 1
        self.state = "dead"
        self.timer = 1.8
        self.say(f"{reason.upper()}", 1.8)

    def clear_stage(self):
        self.bonus += 200 + int(self.health)
        self.state = "clear"
        self.timer = 2.6
        self.say(f"STAGE CLEAR  +{200 + int(self.health)}", 2.6)

    # ------------------------------------------------------------ drawing ----
    def draw(self):
        if self.state == "menu":
            self.draw_menu()
        else:
            self.draw_world()
            self.draw_hud()
            if self.state == "over":
                self.draw_center("GAME OVER", f"score {self.total_score()}    Enter for menu")
            elif self.state == "win":
                self.draw_center("JUNGLE CONQUERED", f"score {self.total_score()}    Enter for menu")
        pygame.display.flip()

    def total_score(self):
        return int(self.score) + self.bonus

    def draw_center(self, title, sub):
        panel = pygame.Surface((W, 150), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 160))
        self.surf.blit(panel, (0, H // 2 - 75))
        t = self.font_huge.render(title, True, GOLD)
        self.surf.blit(t, t.get_rect(center=(W // 2, H // 2 - 20)))
        s = self.font_big.render(sub, True, TEXT)
        self.surf.blit(s, s.get_rect(center=(W // 2, H // 2 + 30)))

    def text(self, s, x, y, color=TEXT, font=None, center=False):
        f = font or self.font
        surf = f.render(s, True, color)
        shade = f.render(s, True, (8, 12, 8))
        rect = surf.get_rect(center=(x, y)) if center else surf.get_rect(topleft=(x, y))
        self.surf.blit(shade, (rect.x + 2, rect.y + 2))
        self.surf.blit(surf, rect)

    def draw_world(self):
        surf = self.surf
        st = self.stage
        surf.fill(st["sky"])
        D, s = self.D, self.s
        u0 = int((D - 160) // 16)
        u1 = int((D + 360) // 16)
        v0 = int((s - 280) // 16)
        v1 = int((s + 280) // 16)
        items = []
        for i in range(u0, u1 + 1):
            for j in range(v0, v1 + 1):
                u = i * 16.0
                v = j * 16.0
                corners = [project(u - D, v - s, 0), project(u + 16 - D, v - s, 0),
                           project(u + 16 - D, v + 16 - s, 0), project(u - D, v + 16 - s, 0)]
                if not on_screen(corners):
                    continue
                on_path = abs(v + 8) < 40
                if on_path:
                    col = (150, 110, 60) if (i + j) % 2 == 0 else (136, 98, 52)
                else:
                    col = (62, 122, 52) if (i + j) % 2 == 0 else (54, 110, 46)
                pygame.draw.polygon(surf, col, corners)
                h = hash01(i, j, 1)
                du_c, dv_c = u + 8 - D, v + 8 - s
                if not on_path and h > 0.7:
                    items.append((dv_c - du_c, "palm", du_c, dv_c, None))

        # water: lakes and rivers, drawn flat over the ground
        for w in st["water"]:
            pts = [project(w["u0"] - D, w["v0"] - s, 0), project(w["u1"] - D, w["v0"] - s, 0),
                   project(w["u1"] - D, w["v1"] - s, 0), project(w["u0"] - D, w["v1"] - s, 0)]
            if on_screen(pts):
                pygame.draw.polygon(surf, (40, 120, 190), pts)
                pygame.draw.polygon(surf, (25, 85, 150), pts, 3)
                cu = (w["u0"] + w["u1"]) / 2 - D
                for k in range(3):
                    dv = w["v0"] + (w["v1"] - w["v0"]) * (k + 1) / 4 - s
                    a = project(cu - 2, dv, 0)
                    b = project(cu + 2, dv, 0)
                    pygame.draw.line(surf, (150, 210, 240), a, b, 1)

        # shadows
        for obj in st["solids"]:
            if obj["alive"]:
                self.blit_shadow(obj["u"] - D, obj["v"] - s)
        for a in st["animals"]:
            if a["alive"]:
                self.blit_shadow(a["u"] - D, a["v"] - s)
        if self.state != "dead":
            self.blit_shadow(0, 0)

        for obj in st["solids"]:
            if obj["alive"]:
                items.append((obj["v"] - s - (obj["u"] - D), obj["kind"], obj["u"] - D, obj["v"] - s, None))
        for a in st["animals"]:
            if a["alive"]:
                items.append((a["v"] - s - (a["u"] - D), a["kind"], a["u"] - D, a["v"] - s, None))
        for w in st["vines"]:
            if w["alive"]:
                items.append((w["v"] - s - (w["u"] - D), "vine", w["u"] - D, w["v"] - s, w))
        # the goal gate
        gd = st["len"] - D
        items.append((-(gd), "gate", gd, 0.0, None))
        items.append((0.0, "runner", 0.0, 0.0, None))
        items.sort(key=lambda it: it[0])

        for it in items:
            depth, kind, du, dv, extra = it
            if kind == "palm":
                self.draw_palm(du, dv)
            elif kind == "tree":
                self.draw_tree(du, dv)
            elif kind == "rock":
                self.draw_rock(du, dv)
            elif kind == "snake":
                self.draw_snake(du, dv)
            elif kind == "jaguar":
                self.draw_jaguar(du, dv)
            elif kind == "bird":
                self.draw_bird(du, dv)
            elif kind == "vine":
                self.draw_vine(extra, du, dv)
            elif kind == "gate":
                self.draw_gate(du)
            elif kind == "runner":
                self.draw_runner()
        self.draw_fx()

    def blit_shadow(self, du, dv):
        x, y = project(du, dv, 0)
        self.surf.blit(self.shadow, (x - 25, y - 12))

    def draw_palm(self, du, dv):
        base = project(du, dv, 0)
        top = project(du, dv, 8)
        pygame.draw.line(self.surf, (110, 80, 45), base, top, 4)
        for ang in (-2.6, -1.4, -0.3, 0.9, 2.2):
            ex = top[0] + math.cos(ang) * 14
            ey = top[1] + math.sin(ang) * 8
            pygame.draw.line(self.surf, (40, 110, 50), top, (ex, ey), 4)

    def draw_tree(self, du, dv):
        trunk = project(du, dv, 0)
        t5 = project(du, dv, 5)
        crown = project(du, dv, 7)
        pygame.draw.line(self.surf, (100, 66, 36), trunk, t5, 5)
        pygame.draw.circle(self.surf, (34, 92, 44), (int(crown[0]), int(crown[1])), 14)
        pygame.draw.circle(self.surf, INK, (int(crown[0]), int(crown[1])), 14, 1)

    def draw_rock(self, du, dv):
        hu, hv = 1.6, 1.6
        base = [(du - hu, dv - hv), (du + hu, dv - hv), (du + hu, dv + hv), (du - hu, dv + hv)]
        top = [project(x, y, 2.6) for x, y in base]
        ground = [project(x, y, 0) for x, y in base]
        for i in range(4):
            j = (i + 1) % 4
            quad = [ground[i], ground[j], top[j], top[i]]
            pygame.draw.polygon(self.surf, (120, 118, 122), quad)
            pygame.draw.polygon(self.surf, INK, quad, 1)
        pygame.draw.polygon(self.surf, (176, 172, 176), top)
        pygame.draw.polygon(self.surf, INK, top, 1)

    def draw_snake(self, du, dv):
        pts = [project(du + k * 0.9, dv + (0.9 if k % 2 else -0.9), 0.5) for k in range(-3, 4)]
        pygame.draw.lines(self.surf, (70, 160, 60), False, pts, 4)
        head = pts[-1]
        pygame.draw.circle(self.surf, (50, 130, 40), (int(head[0]), int(head[1])), 3)

    def draw_jaguar(self, du, dv):
        body = [project(du + x, dv + y, 1.0) for x, y in ((2.2, -0.9), (-1.6, -0.9), (-1.6, 0.9), (2.2, 0.9))]
        pygame.draw.polygon(self.surf, (220, 150, 50), body)
        pygame.draw.polygon(self.surf, INK, body, 1)
        head = project(du + 2.4, dv, 1.8)
        pygame.draw.circle(self.surf, (220, 150, 50), (int(head[0]), int(head[1])), 6)
        for k in range(4):
            sp = project(du - 1.0 + k * 0.8, dv, 1.2)
            pygame.draw.circle(self.surf, INK, (int(sp[0]), int(sp[1])), 2)

    def draw_bird(self, du, dv):
        c = project(du, dv, 7.0)
        flap = 6 if int(self.t * 8) % 2 else -2
        pts = [(c[0] - 10, c[1] + flap), (c[0], c[1] - 3), (c[0] + 10, c[1] + flap)]
        pygame.draw.lines(self.surf, (30, 30, 30), False, pts, 3)

    def draw_vine(self, w, du, dv):
        pivot = project(du, dv, VINE_Z)
        bottom = project(du, dv, VINE_Z - VINE_L)
        pygame.draw.line(self.surf, (110, 74, 40), project(du - 1.5, dv, VINE_Z + 1), project(du + 1.5, dv, VINE_Z + 1), 4)
        pygame.draw.line(self.surf, (60, 150, 60), pivot, bottom, 3)
        if self.vine is w:
            hand = project(0.0, 0.0, self.z + HAND)
            pygame.draw.line(self.surf, (60, 150, 60), pivot, hand, 3)

    def draw_gate(self, du):
        L = self.stage["len"]
        for v in (-CORR, CORR):
            base = project(du, v, 0)
            top = project(du, v, 12)
            pygame.draw.line(self.surf, (160, 150, 130), base, top, 8)
        lintel = [project(du, -CORR, 12), project(du, CORR, 12)]
        pygame.draw.line(self.surf, GOLD, lintel[0], lintel[1], 6)
        mid = project(du, 0, 13)
        self.text("GOAL", int(mid[0]), int(mid[1]) - 10, GOLD, self.font_big, center=True)

    def draw_runner(self):
        x, y = project(0, 0, self.z)
        sc = 1.0 + min(1.0, self.z * 0.04)   # bigger as the jump brings him closer to the viewer
        def P(dx, dy):
            return (x + dx * sc, y + dy * sc)
        phase = self.D * 2.7
        skin = (214, 150, 100)
        cloth = (150, 100, 50)
        on_vine = self.vine is not None
        airborne = self.z > 0.05 or on_vine
        bob = 0.0 if airborne else abs(math.sin(phase)) * 3.0
        lean = self.dir_s * 5.0
        # legs: tucked in the air, big stride on the ground
        if airborne:
            pygame.draw.line(self.surf, skin, P(2, -14), P(9, -9), max(1, round(4 * sc)))
            pygame.draw.line(self.surf, skin, P(-2, -14), P(-5, -6), max(1, round(4 * sc)))
        else:
            sw = math.sin(phase) * 12
            pygame.draw.line(self.surf, skin, P(2, -14 - bob), P(sw, 0), max(1, round(4 * sc)))
            pygame.draw.line(self.surf, skin, P(-2, -14 - bob), P(-sw, 0), max(1, round(4 * sc)))
        pygame.draw.polygon(self.surf, cloth, [P(-5, -18 - bob), P(5, -18 - bob), P(4, -11 - bob), P(-4, -11 - bob)])
        pygame.draw.line(self.surf, skin, P(lean, -28 - bob), P(0, -18 - bob), max(1, round(5 * sc)))
        # arms: up on a vine, wide and up in the jump, big swing on the ground
        sh = (lean, -26 - bob)
        if on_vine:
            pygame.draw.line(self.surf, skin, P(*sh), P(-8, -42 - bob), max(1, round(4 * sc)))
            pygame.draw.line(self.surf, skin, P(*sh), P(8, -42 - bob), max(1, round(4 * sc)))
        elif airborne:
            pygame.draw.line(self.surf, skin, P(*sh), P(-10, -38 - bob), max(1, round(4 * sc)))
            pygame.draw.line(self.surf, skin, P(*sh), P(10, -38 - bob), max(1, round(4 * sc)))
        else:
            sw = math.sin(phase) * 9
            pygame.draw.line(self.surf, skin, P(*sh), P(-sw, -18 - bob), max(1, round(3 * sc)))
            pygame.draw.line(self.surf, skin, P(*sh), P(sw, -18 - bob), max(1, round(3 * sc)))
        hx, hy = P(lean, -34 - bob)
        r = 6 * sc
        pygame.draw.circle(self.surf, skin, (int(hx), int(hy)), max(2, round(r)))
        pygame.draw.circle(self.surf, (60, 30, 20), (int(hx - 2 * sc), int(hy - 1 * sc)), max(1, round(sc)))
        pygame.draw.circle(self.surf, (60, 30, 20), (int(hx + 2 * sc), int(hy - 1 * sc)), max(1, round(sc)))
        pygame.draw.arc(self.surf, (40, 25, 15), pygame.Rect(int(hx - 6 * sc), int(hy - 7 * sc), int(12 * sc), int(10 * sc)), 0.2, 2.9, max(1, round(3 * sc)))
        if self.invuln > 0 and int(self.t * 12) % 2 == 0:
            pygame.draw.circle(self.surf, (255, 80, 80), (int(hx), int(hy)), max(2, round(11 * sc)), 2)

    def draw_fx(self):
        x, y = project(0, 0, 1.0)
        for f in self.fx:
            k = f["t"] / f["max"]
            r = int(6 + 26 * k) if f["big"] else int(4 + 14 * k)
            col = (255, int(200 * (1 - k)), 60) if k < 0.6 else (120, 110, 100)
            pygame.draw.circle(self.surf, col, (int(x), int(y - 20)), max(2, r), 3)

    def draw_hud(self):
        self.text(f"SCORE {self.total_score():06d}", 16, 12, TEXT, self.font_big)
        self.text(self.stage["name"], 16, 44, MUTED)
        for i in range(self.lives):
            cx, cy = 22 + i * 22, 74
            pygame.draw.circle(self.surf, (214, 150, 100), (cx, cy), 7)
            pygame.draw.circle(self.surf, INK, (cx, cy), 7, 1)
        self.text("HEALTH", W - 236, 14, MUTED)
        pygame.draw.rect(self.surf, (40, 40, 50), (W - 160, 16, 140, 12), border_radius=4)
        frac = self.health / MAX_HEALTH
        col = GREEN if frac > 0.4 else RED
        pygame.draw.rect(self.surf, col, (W - 160, 16, int(140 * clamp(frac, 0, 1)), 12), border_radius=4)
        prog = clamp(self.D / self.stage["len"], 0, 1)
        pygame.draw.rect(self.surf, (40, 40, 50), (W // 2 - 200, 16, 400, 8), border_radius=4)
        pygame.draw.rect(self.surf, GOLD, (W // 2 - 200, 16, int(400 * prog), 8), border_radius=4)
        if self.vine is not None:
            self.text("VINE: press Space to let go", W // 2, H - 44, GOLD, self.font_big, center=True)
        elif self.z > 0.05:
            self.text("in the air", W // 2, H - 44, MUTED, self.font_big, center=True)
        if self.msg_t > 0 and self.msg:
            self.text(self.msg, W // 2, int(H * 0.3), TEXT, self.font_big, center=True)
        self.text("arrows: run sideways   Space: jump / grab / let go   Esc: menu", 16, H - 22, MUTED)

    def draw_menu(self):
        surf = self.surf
        for y in range(H):
            t = y / H
            c = (int(60 + 80 * t), int(120 + 80 * t), int(90 + 60 * t))
            pygame.draw.line(surf, c, (0, y), (W, y))
        self.text("JUNGLE RUNNER", W // 2, 130, GOLD, self.font_huge, center=True)
        self.text("A jungle run in isometric view", W // 2, 200, TEXT, self.font_big, center=True)
        lines = [
            "Run to the goal of each of the three stages.",
            "Left / Right: slide across the path.",
            "Space: jump. Space again near a vine to grab it, and Space again to let go.",
            "Lakes and rivers: jump over them, or swing across on a vine.",
            "Animals and obstacles cost health. Falling in the water costs a life.",
        ]
        for i, ln in enumerate(lines):
            self.text(ln, W // 2, 280 + i * 34, TEXT, self.font, center=True)
        self.text("Press Enter to start", W // 2, H - 120, GOLD, self.font_big, center=True)
        pygame.display.flip()


KEYS = {
    pygame.K_UP: "up", pygame.K_DOWN: "down", pygame.K_LEFT: "left", pygame.K_RIGHT: "right",
    pygame.K_SPACE: "jump", pygame.K_RETURN: "enter", pygame.K_ESCAPE: "esc",
}
HELD = {pygame.K_LEFT: "left", pygame.K_RIGHT: "right"}


def main():
    pygame.init()
    surf = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Jungle Runner")
    clock = pygame.time.Clock()
    game = Game(surf)
    running = True
    while running:
        pressed = set()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN and ev.key in KEYS:
                pressed.add(KEYS[ev.key])
                if ev.key == pygame.K_ESCAPE and game.state == "menu":
                    running = False
        keys = pygame.key.get_pressed()
        held = {name for code, name in HELD.items() if keys[code]}
        game.update(1.0 / FPS, held, pressed)
        game.draw()
        clock.tick(FPS)
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
