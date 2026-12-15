#!/usr/bin/env python3
"""Sky Path: a River Raid style flight shooter in isometric view.

Fly the diagonal path from bottom-left to top-right. Hold a floor with Up/Down,
slide with Left/Right, shoot with Space and launch a missile with X.
Refuel over depots at the matching altitude. Land on the strip (or the carrier).

Keys: arrows move, Space cannon, X missile, Esc menu.
"""
import math
import random
import sys

import pygame

W, H = 1024, 640
FPS = 60
SUB = 2                       # physics substeps per frame
DT = 1.0 / (FPS * SUB)

K = 3.2                       # pixels per metre
C = 0.6325                    # iso projection scale along each path axis
CK = C * K
VX, VY = W * 0.25, H * 0.75   # the plane sits halfway between the bottom-left corner and the centre

LOW_Z, HIGH_Z = 12.0, 42.0    # the two flight floors (metres)
ALT_RATE = 22.0               # m/s to climb or descend between floors
CRUISE = 140.0                # m/s
ACCEL = 35.0                  # m/s^2 during take-off
TAKEOFF_V = 60.0
LAND_V = 60.0                 # speed the plane has reached at the end of the landing strip
LAND_LEN = 600.0              # length of the landing approach (m)
LAND_MAX_V = 80.0             # fastest speed at which a touchdown counts
CORR = 110.0                  # lateral limit from the centreline (m)
TILE = 16.0
SPAWN = 400.0                 # enemies appear this far ahead of the plane
DEPOT_GAP = 430.0
BUILD_GAP = 260.0             # average distance between ground buildings (m)
BUILD_H = 20.0               # building height: a plane below this floor crashes into it
REFUEL_RATE = 40.0            # fuel per second while over a depot at the right floor
FUEL_DRAIN = 1.0              # fuel per second in the air
MIG_VU = -80.0
BULLET_VU = 620.0
EBULLET_VU = -300.0
PMISSILE_SPEED = 320.0
EMISSILE_SPEED = 230.0
BOMB_FALL = 30.0

TEXT = (240, 240, 245)
MUTED = (150, 160, 175)
GOLD = (255, 205, 90)
RED = (235, 80, 70)
GREEN = (100, 220, 120)
CYAN = (120, 220, 255)
ORANGE = (255, 170, 80)
INK = (20, 22, 30)

LEVELS = [
    dict(name="Desert", biome="desert", len=4800.0, rate=1.0, sky=(236, 206, 150)),
    dict(name="Forest", biome="forest", len=5400.0, rate=0.85, sky=(160, 205, 235)),
    dict(name="Carrier", biome="water", len=5600.0, rate=0.7, sky=(170, 215, 240)),
]

PALETTE = {
    "desert": dict(a=(222, 186, 124), b=(208, 172, 112), strip=(70, 70, 76)),
    "forest": dict(a=(78, 136, 64), b=(68, 124, 56), strip=(70, 70, 76)),
    "water": dict(a=(34, 96, 164), b=(40, 108, 178), strip=(150, 150, 160)),
}

AIRCRAFT = {
    "F-14": dict(name="F-14 Tomcat", hull=120, fuel=100, missiles=6, slide=55.0, cannon=0.11,
                 detect=300.0, shape="swept", color=(92, 98, 108), accent=(60, 64, 72)),
    "F-16": dict(name="F-16 Fighting Falcon", hull=100, fuel=90, missiles=4, slide=70.0, cannon=0.09,
                 detect=320.0, shape="delta", color=(190, 194, 200), accent=(120, 124, 132)),
    "F-22": dict(name="F-22 Raptor", hull=130, fuel=110, missiles=8, slide=62.0, cannon=0.10,
                 detect=220.0, shape="flat", color=(40, 44, 58), accent=(90, 110, 140)),
}

# Half-shapes in local metres: x forward (nose +x), y to the right. Wings and tails are mirrored.
SHAPES = {
    "swept": {
        "fuse": [(12, 0), (5, -2.4), (-8, -2.2), (-12, 0), (-8, 2.2), (5, 2.4)],
        "wing": [(4, 2.2), (-4, 12), (-9, 12), (-6, 2.2)],
        "tail": [(-8, 2.2), (-13, 6.5), (-14, 4), (-11, 1.4)],
    },
    "delta": {
        "fuse": [(12, 0), (0, -2.2), (-10, -1.8), (-10, 1.8), (0, 2.2)],
        "wing": [(6, 2), (-10, 11), (-10, 2)],
        "tail": [(-9, 0.5), (-13, 1.5), (-13, 0.5)],
    },
    "flat": {
        "fuse": [(12, 0), (3, -3.5), (-8, -3), (-12, 0), (-8, 3), (3, 3.5)],
        "wing": [(6, 3), (-6, 13), (-11, 8), (-4, 3)],
        "tail": [(-9, 2), (-13, 3), (-13, 1.5)],
    },
}


def clamp(x, a, b):
    return a if x < a else b if x > b else x


def project(du, dv, z):
    """Path-relative offset (metres) and altitude to screen pixels."""
    return (VX + (du + dv) * CK, VY + (dv - du) * CK - z * K)


def hash01(i, j, salt=0):
    h = (i * 374761393 + j * 668265263 + salt * 982451653) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def on_screen(points, margin=40):
    return any(-margin < x < W + margin and -margin < y < H + margin for x, y in points)


def draw_jet(surf, mapper, shape, color, accent, scale=1.0, facing=1):
    """Draw a jet. mapper(du, dv, z) -> screen point; du/dv are offsets from the centre."""
    sh = SHAPES[shape]
    f = facing * scale

    def P(x, y):
        return mapper(x * f, y * scale, 0.0)

    for part in (sh["tail"], sh["wing"]):
        for mirror in (1, -1):
            pts = [P(x, mirror * y) for x, y in part]
            pygame.draw.polygon(surf, accent, pts)
            pygame.draw.polygon(surf, INK, pts, 1)
    pts = [P(x, y) for x, y in sh["fuse"]]
    pygame.draw.polygon(surf, color, pts)
    pygame.draw.polygon(surf, INK, pts, 1)


class Game:
    def __init__(self, surf, seed=None):
        self.surf = surf
        self.rng = random.Random(seed)
        self.font = pygame.font.Font(None, 26)
        self.font_big = pygame.font.Font(None, 40)
        self.font_huge = pygame.font.Font(None, 84)
        self.shadow = pygame.Surface((70, 34), pygame.SRCALPHA)
        pygame.draw.ellipse(self.shadow, (0, 0, 0, 90), self.shadow.get_rect())
        self.kinds = list(AIRCRAFT)
        self.choice = 0
        self.kind = self.kinds[0]
        self.state = "menu"
        self.score = 0
        self.lives = 3
        self.level_index = 0
        self.level = LEVELS[0]
        self.msg = ""
        self.msg_t = 0.0
        self.timer = 0.0
        self.t = 0.0
        self.start_level(0, fresh=True)
        self.state = "menu"

    # ------------------------------------------------------------ setup ----
    def say(self, text, seconds):
        self.msg = text
        self.msg_t = seconds

    def start_level(self, index, fresh=False):
        self.level_index = index
        self.level = LEVELS[index]
        ac = AIRCRAFT[self.kind]
        self.hull = float(ac["hull"])
        self.fuel = float(ac["fuel"])
        self.ammo = ac["missiles"]
        self.D = 0.0
        self.s = 0.0
        self.z = 0.0
        self.zt = LOW_Z
        self.v = 0.0
        self.vz = 0.0
        self.on_ground = True
        self.cool = 0.0
        self.refuelling = False
        self.level_t = 0.0
        self.enemies = []
        self.ebullets = []
        self.bombs = []
        self.bullets = []
        self.pmissiles = []
        self.depots = []
        self.buildings = []
        self.fx = []
        self.next_depot = 260.0
        self.next_building = 300.0
        self.timers = {"mig": 3.0, "bomber": 8.0, "emissile": 6.0}
        self.state = "play"
        if not fresh:
            self.say(f"{self.level['name'].upper()} - take off", 2.5)

    def begin(self):
        self.score = 0
        self.lives = 3
        self.start_level(0)

    # ------------------------------------------------------------ input ----
    def update(self, frame_dt, held, pressed):
        """held: set of keys currently down; pressed: keys that went down this frame."""
        self.t += frame_dt
        self.msg_t = max(0.0, self.msg_t - frame_dt)
        for fx in self.fx:
            fx["t"] += frame_dt
        self.fx = [f for f in self.fx if f["t"] < f["max"]]

        if self.state == "menu":
            if "left" in pressed:
                self.choice = (self.choice - 1) % len(self.kinds)
            if "right" in pressed:
                self.choice = (self.choice + 1) % len(self.kinds)
            if "enter" in pressed or "fire" in pressed:
                self.kind = self.kinds[self.choice]
                self.begin()
            return

        if self.state == "play" and "esc" in pressed:
            self.state = "menu"
            return

        if self.state in ("crash", "clear"):
            self.timer -= frame_dt
            if self.timer <= 0:
                if self.state == "clear":
                    if self.level_index + 1 < len(LEVELS):
                        self.start_level(self.level_index + 1)
                    else:
                        self.state = "win"
                else:
                    if self.lives > 0:
                        self.start_level(self.level_index)
                    else:
                        self.state = "over"
            return

        if self.state in ("over", "win"):
            if "enter" in pressed or "fire" in pressed:
                self.state = "menu"
            return

        dt = frame_dt / SUB
        for k in range(SUB):
            self.sim(dt, held, pressed if k == 0 else set())
            if self.state != "play":
                break

    # ------------------------------------------------------------ physics ----
    def sim(self, dt, held, pressed):
        ac = AIRCRAFT[self.kind]
        L = self.level["len"]
        self.level_t += dt
        in_zone = self.D >= L - LAND_LEN

        # forward speed: ramp up on take-off, then fixed; forced deceleration on the landing approach
        if in_zone:
            f = clamp((self.D - (L - LAND_LEN)) / LAND_LEN, 0.0, 1.0)
            self.v = CRUISE + (LAND_V - CRUISE) * f
        else:
            self.v = min(CRUISE, self.v + ACCEL * dt)
        self.D += self.v * dt

        # floors: Up and Down switch floor; the plane flies there at ALT_RATE
        if "up" in pressed:
            self.zt = HIGH_Z
        if "down" in pressed:
            self.zt = LOW_Z
        if self.on_ground:
            if self.v >= TAKEOFF_V:
                self.on_ground = False
            self.vz = 0.0
        else:
            dz = clamp(self.zt - self.z, -ALT_RATE * dt, ALT_RATE * dt)
            self.z += dz
            self.vz = dz / dt

        # slide sideways
        if "left" in held:
            self.s -= ac["slide"] * dt
        if "right" in held:
            self.s += ac["slide"] * dt
        self.s = clamp(self.s, -CORR, CORR)

        # fuel and refuelling
        if not self.on_ground:
            self.fuel -= FUEL_DRAIN * dt
        self.refuelling = False
        if not self.on_ground:
            for d in self.depots:
                if d["alive"] and abs(d["u"] - self.D) < 40 and abs(d["v"] - self.s) < 14 \
                        and abs(d["lane"] - self.z) < 8:
                    self.refuelling = True
                    self.fuel = min(ac["fuel"], self.fuel + REFUEL_RATE * dt)
        if self.fuel <= 0 and not self.on_ground:
            self.fuel = 0.0
            self.crash("out of fuel")
            return

        # weapons
        self.cool -= dt
        if "fire" in held and self.cool <= 0 and not self.on_ground:
            self.cool = ac["cannon"]
            self.bullets.append({"u": self.D + 4, "v": self.s, "z": self.z,
                                 "life": 1.2})
        if "missile" in pressed and self.ammo > 0 and not self.on_ground:
            self.ammo -= 1
            self.pmissiles.append({"u": self.D + 3, "v": self.s, "z": self.z,
                                   "speed": 180.0, "life": 4.5,
                                   "target": self.pick_target(self.D, self.s, self.z, ac["detect"] * 1.2)})

        self.spawn(dt)
        self.update_enemies(dt, ac)
        self.update_bullets(dt)
        self.update_pmissiles(dt)
        self.update_bombs(dt)
        self.check_collisions(ac)
        if self.state != "play":
            return

        # landing: stable, low, slow enough and on the centreline
        if in_zone and not self.on_ground:
            tol = 6.0 if self.level["biome"] == "water" else 8.0
            if self.z <= LOW_Z + 1.0 and abs(self.vz) < 2.5 and self.zt == LOW_Z \
                    and self.v <= LAND_MAX_V and abs(self.s) <= tol:
                self.clear_level()
                return
        if self.D >= L:
            self.crash("missed the landing")

    def pick_target(self, u, v, z, rng_max):
        best, best_d = None, rng_max
        for e in self.enemies:
            if not e["alive"]:
                continue
            du = e["u"] - u
            if du <= 0 or du > rng_max:
                continue
            d = math.sqrt(du * du + (e["v"] - v) ** 2 + (e["z"] - z) ** 2)
            if d < best_d:
                best, best_d = e, d
        return best

    # ------------------------------------------------------------ spawning ----
    def spawn(self, dt):
        rate = self.level["rate"]
        rng = self.rng
        # fuel depots come every DEPOT_GAP metres, in the high or low lane
        while self.D + SPAWN >= self.next_depot:
            self.depots.append({"u": self.next_depot, "v": rng.uniform(-60, 60),
                                "lane": rng.choice((LOW_Z, HIGH_Z)), "alive": True})
            self.next_depot += DEPOT_GAP
        # ground buildings (desert and forest only): low-floor planes crash into them
        if self.level["biome"] != "water":
            while self.D + SPAWN >= self.next_building:
                self.buildings.append({"u": self.next_building, "v": rng.uniform(-70, 70),
                                       "hl": rng.uniform(8, 12), "hw": rng.uniform(6, 9), "alive": True})
                self.next_building += rng.uniform(0.8, 1.2) * BUILD_GAP
        # enemies
        self.timers["mig"] -= dt
        if self.timers["mig"] <= 0:
            self.timers["mig"] = 2.6 * rate
            self.enemies.append({"kind": "mig", "u": self.D + SPAWN, "v": rng.uniform(-70, 70),
                                 "z": rng.choice((LOW_Z, HIGH_Z)), "hp": 1, "alive": True,
                                 "phase": rng.uniform(0, 6.28), "base_v": rng.uniform(-50, 50),
                                 "shoot": rng.uniform(0.5, 1.5), "score": 150, "r": 7.0})
        self.timers["bomber"] -= dt
        if self.timers["bomber"] <= 0:
            self.timers["bomber"] = 8.0 * rate
            self.enemies.append({"kind": "bomber", "u": self.D + SPAWN + 40, "v": rng.uniform(-50, 50),
                                 "z": HIGH_Z, "hp": 3, "alive": True, "phase": 0.0, "base_v": 0.0,
                                 "bomb": 1.0, "score": 400, "r": 12.0})
        self.timers["emissile"] -= dt
        if self.timers["emissile"] <= 0:
            self.timers["emissile"] = 6.0 * rate
            self.enemies.append({"kind": "missile", "u": self.D + SPAWN, "v": rng.uniform(-60, 60),
                                 "z": rng.choice((LOW_Z, HIGH_Z)), "hp": 1, "alive": True,
                                 "life": 9.0, "score": 100, "r": 6.0})

    # ------------------------------------------------------------ enemies ----
    def update_enemies(self, dt, ac):
        D, s, z = self.D, self.s, self.z
        for e in self.enemies:
            if not e["alive"]:
                continue
            rel = e["u"] - D
            if e["kind"] == "mig":
                e["u"] += MIG_VU * dt
                e["v"] = e["base_v"] + 25 * math.sin(self.level_t * 0.9 + e["phase"])
                e["v"] = clamp(e["v"], -CORR, CORR)
                e["shoot"] -= dt
                if e["shoot"] <= 0 and 60 < rel < ac["detect"]:
                    e["shoot"] = 1.6
                    self.ebullets.append({"u": e["u"], "v": e["v"], "z": e["z"], "life": 3.0})
            elif e["kind"] == "bomber":
                e["u"] -= 25.0 * dt
                e["bomb"] -= dt
                if e["bomb"] <= 0 and 60 < rel < 320:
                    e["bomb"] = 2.6
                    self.bombs.append({"u": e["u"], "v": e["v"], "z": e["z"], "vu": -25.0})
            elif e["kind"] == "missile":
                e["life"] -= dt
                du, dv, dz = D - e["u"], s - e["v"], z - e["z"]
                d = math.sqrt(du * du + dv * dv + dz * dz) or 1.0
                e["u"] += du / d * EMISSILE_SPEED * dt
                e["v"] += dv / d * EMISSILE_SPEED * dt
                e["z"] += dz / d * EMISSILE_SPEED * dt
                if e["life"] <= 0:
                    e["alive"] = False
                    self.explode(e["u"], e["v"], e["z"], big=False)
            if rel < -150:
                e["alive"] = False
        self.enemies = [e for e in self.enemies if e["alive"]]

    def update_bullets(self, dt):
        for b in self.bullets:
            b["u"] += BULLET_VU * dt
            b["life"] -= dt
        self.bullets = [b for b in self.bullets if b["life"] > 0]
        for b in self.ebullets:
            b["u"] += EBULLET_VU * dt
            b["life"] -= dt
        self.ebullets = [b for b in self.ebullets if b["life"] > 0]

    def update_pmissiles(self, dt):
        for m in self.pmissiles:
            tgt = m["target"]
            if tgt is None or not tgt["alive"]:
                tgt = m["target"] = self.pick_target(m["u"], m["v"], m["z"], 900.0)
            if tgt is not None:
                du, dv, dz = tgt["u"] - m["u"], tgt["v"] - m["v"], tgt["z"] - m["z"]
            else:
                du, dv, dz = 1.0, 0.0, 0.0
            d = math.sqrt(du * du + dv * dv + dz * dz) or 1.0
            m["speed"] = min(PMISSILE_SPEED, m["speed"] + 300.0 * dt)
            m["u"] += du / d * m["speed"] * dt
            m["v"] += dv / d * m["speed"] * dt
            m["z"] += dz / d * m["speed"] * dt
            m["life"] -= dt
        self.pmissiles = [m for m in self.pmissiles if m["life"] > 0]

    def update_bombs(self, dt):
        for b in self.bombs:
            b["u"] += b["vu"] * dt
            b["z"] -= BOMB_FALL * dt
            if b["z"] <= 0:
                b["dead"] = True
                self.explode(b["u"], b["v"], 0.0, big=False)
                if not self.on_ground and self.z <= LOW_Z + 4 \
                        and abs(b["u"] - self.D) < 12 and abs(b["v"] - self.s) < 10:
                    self.damage(30, "bombed")
        self.bombs = [b for b in self.bombs if not b.get("dead")]

    # ------------------------------------------------------------ collisions ----
    def check_collisions(self, ac):
        D, s, z = self.D, self.s, self.z
        # player cannon and missiles against enemies and depots
        for shot in self.bullets + self.pmissiles:
            if shot.get("used"):
                continue
            for e in self.enemies:
                if not e["alive"]:
                    continue
                r = e["r"] + (4.0 if shot in self.pmissiles else 0.0)
                if abs(e["u"] - shot["u"]) < r and abs(e["v"] - shot["v"]) < r and abs(e["z"] - shot["z"]) < 7:
                    shot["used"] = True
                    e["hp"] -= 1
                    if e["hp"] <= 0:
                        e["alive"] = False
                        self.score += e["score"]
                        self.explode(e["u"], e["v"], e["z"], big=(e["kind"] == "bomber"))
                    else:
                        self.explode(e["u"], e["v"], e["z"], big=False)
                    break
            if shot.get("used"):
                continue
            if shot["z"] <= LOW_Z + 3:
                for d in self.depots:
                    if d["alive"] and abs(d["u"] - shot["u"]) < 10 and abs(d["v"] - shot["v"]) < 12:
                        shot["used"] = True
                        d["alive"] = False
                        self.score += 50
                        self.explode(d["u"], d["v"], 0.0, big=False)
                        break
        self.bullets = [b for b in self.bullets if not b.get("used")]
        self.pmissiles = [m for m in self.pmissiles if not m.get("used")]

        if self.on_ground:
            return
        # ground buildings: any plane below the building top crashes
        for b in self.buildings:
            if abs(b["u"] - D) < b["hl"] + 3 and abs(b["v"] - s) < b["hw"] + 3 and z < BUILD_H:
                self.crash("hit a building")
                return
        # enemy shots and ramming
        for b in self.ebullets:
            if abs(b["u"] - D) < 5 and abs(b["v"] - s) < 5 and abs(b["z"] - z) < 6:
                b["life"] = 0
                self.damage(6, "hit by cannon fire")
                if self.state != "play":
                    return
        self.ebullets = [b for b in self.ebullets if b["life"] > 0]
        for e in self.enemies:
            if not e["alive"]:
                continue
            if abs(e["u"] - D) < e["r"] + 2 and abs(e["v"] - s) < e["r"] and abs(e["z"] - z) < 7:
                e["alive"] = False
                self.explode(e["u"], e["v"], e["z"], big=True)
                self.damage(40 if e["kind"] == "mig" else 35 if e["kind"] == "missile" else 25,
                            "collision")
                if self.state != "play":
                    return
        self.enemies = [e for e in self.enemies if e["alive"]]

    def damage(self, amount, why):
        self.hull -= amount
        self.say(why.upper(), 1.2)
        if self.hull <= 0:
            self.hull = 0.0
            self.crash(why)

    # ------------------------------------------------------------ states ----
    def clear_level(self):
        bonus = 500 + int(self.hull) * 2 + int(self.fuel) * 3
        self.score += bonus
        self.state = "clear"
        self.timer = 2.8
        self.say(f"LANDED - bonus {bonus}", 2.8)

    def crash(self, reason):
        if self.state != "play":
            return
        self.explode(self.D, self.s, self.z, big=True)
        self.lives -= 1
        self.state = "crash"
        self.timer = 2.5
        self.say(f"CRASH: {reason}", 2.5)

    def explode(self, u, v, z, big=False):
        self.fx.append({"u": u, "v": v, "z": z, "t": 0.0,
                        "max": 0.8 if big else 0.4, "big": big})

    # ------------------------------------------------------------ drawing ----
    def draw(self):
        if self.state == "menu":
            self.draw_menu()
        elif self.state == "over":
            self.draw_world()
            self.draw_center("GAME OVER", f"score {self.score}    Enter for menu")
        elif self.state == "win":
            self.draw_world()
            self.draw_center("MISSION COMPLETE", f"score {self.score}    Enter for menu")
        else:
            self.draw_world()
            self.draw_hud()
        pygame.display.flip()

    def draw_center(self, title, sub):
        panel = pygame.Surface((W, 150), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 160))
        self.surf.blit(panel, (0, H // 2 - 75))
        t = self.font_huge.render(title, True, GOLD)
        self.surf.blit(t, t.get_rect(center=(W // 2, H // 2 - 20)))
        s = self.font_big.render(sub, True, TEXT)
        self.surf.blit(s, s.get_rect(center=(W // 2, H // 2 + 30)))

    def text(self, s, x, y, color=TEXT, font=None):
        f = font or self.font
        shade = f.render(s, True, (10, 12, 18))
        self.surf.blit(shade, (x + 2, y + 2))
        surf = f.render(s, True, color)
        self.surf.blit(surf, (x, y))
        return surf.get_width()

    def draw_world(self):
        surf = self.surf
        lv = self.level
        pal = PALETTE[lv["biome"]]
        surf.fill(lv["sky"])
        D, s = self.D, self.s
        u0 = int((D - 160) // TILE)
        u1 = int((D + 360) // TILE)
        v0 = int((s - 280) // TILE)
        v1 = int((s + 280) // TILE)
        items = []
        for i in range(u0, u1 + 1):
            for j in range(v0, v1 + 1):
                u = i * TILE
                v = j * TILE
                corners = [project(u - D, v - s, 0), project(u + TILE - D, v - s, 0),
                           project(u + TILE - D, v + TILE - s, 0), project(u - D, v + TILE - s, 0)]
                if not on_screen(corners):
                    continue
                col = pal["a"] if (i + j) % 2 == 0 else pal["b"]
                pygame.draw.polygon(surf, col, corners)
                h = hash01(i, j, 1)
                du_c = u + TILE / 2 - D
                dv_c = v + TILE / 2 - s
                if lv["biome"] == "forest" and h > 0.84:
                    items.append((dv_c - du_c, "tree", du_c, dv_c))
                elif lv["biome"] == "desert" and h > 0.93:
                    items.append((dv_c - du_c, "cactus", du_c, dv_c))
                elif lv["biome"] == "water" and h > 0.55:
                    a = project(u + 4 - D, v + 4 - s, 0)
                    b = project(u + 11 - D, v + 4 - s, 0)
                    pygame.draw.line(surf, (150, 200, 235), a, b, 1)

        self.draw_strips(pal)

        # ground shadows of flying things
        for e in self.enemies:
            if e["alive"]:
                self.blit_shadow(e["u"] - D, e["v"] - s)
        for b in self.bombs:
            self.blit_shadow(b["u"] - D, b["v"] - s)
        self.blit_shadow(0, 0)

        for b in self.buildings:
            self.blit_shadow(b["u"] - D, b["v"] - s)
        for d in self.depots:
            if d["alive"]:
                du, dv = d["u"] - D, d["v"] - s
                items.append((dv - du, "depot", du, dv, d["lane"]))
        for b in self.buildings:
            items.append((b["v"] - s - (b["u"] - D), "building", b["u"] - D, b["v"] - s, b))
        for e in self.enemies:
            if e["alive"]:
                items.append((e["v"] - s - (e["u"] - D), "enemy", e["u"] - D, e["v"] - s, e))
        for b in self.bullets:
            items.append((b["v"] - s - (b["u"] - D), "bullet", b["u"] - D, b["v"] - s, b["z"]))
        for b in self.ebullets:
            items.append((b["v"] - s - (b["u"] - D), "ebullet", b["u"] - D, b["v"] - s, b["z"]))
        for m in self.pmissiles:
            items.append((m["v"] - s - (m["u"] - D), "pmissile", m["u"] - D, m["v"] - s, m["z"]))
        for b in self.bombs:
            items.append((b["v"] - s - (b["u"] - D), "bomb", b["u"] - D, b["v"] - s, b["z"]))
        items.append((0.0, "plane", 0.0, 0.0, self.z))

        items.sort(key=lambda it: it[0])
        for it in items:
            kind = it[1]
            if kind == "tree":
                self.draw_tree(it[2], it[3])
            elif kind == "cactus":
                self.draw_cactus(it[2], it[3])
            elif kind == "depot":
                self.draw_depot(it[2], it[3], it[4])
            elif kind == "building":
                self.draw_building(it[4], it[2], it[3])
            elif kind == "enemy":
                self.draw_enemy(it[4], it[2], it[3])
            elif kind == "bullet":
                a = project(it[2], it[3], it[4])
                b = project(it[2] - 4, it[3], it[4])
                pygame.draw.line(surf, (255, 240, 120), a, b, 2)
            elif kind == "ebullet":
                a = project(it[2], it[3], it[4])
                pygame.draw.circle(surf, (255, 90, 80), (int(a[0]), int(a[1])), 3)
            elif kind == "pmissile":
                a = project(it[2], it[3], it[4])
                b = project(it[2] - 6, it[3], it[4])
                pygame.draw.line(surf, (240, 240, 255), a, b, 3)
                pygame.draw.circle(surf, (255, 150, 60), (int(b[0]), int(b[1])), 2)
            elif kind == "bomb":
                a = project(it[2], it[3], it[4])
                pygame.draw.circle(surf, (40, 40, 44), (int(a[0]), int(a[1])), 3)
            elif kind == "plane":
                self.draw_player()
        self.draw_fx()

    def blit_shadow(self, du, dv):
        x, y = project(du, dv, 0)
        self.surf.blit(self.shadow, (x - 35, y - 17))

    def draw_strips(self, pal):
        L = self.level["len"]
        surf = self.surf
        strip = pal["strip"]
        if self.level["biome"] == "water":
            u0, u1, half, deck = L - LAND_LEN, L, 12.0, True
        else:
            u0, u1, half, deck = L - LAND_LEN, L, 7.0, False
        start = [(-220, 7.0), (0, 7.0)]
        for (ua, ha), (ub, hb) in [((-220, 7.0), (0, 7.0)), ((u0, half), (u1, half))]:
            poly = [project(ua - self.D, -ha - self.s, 0), project(ub - self.D, -hb - self.s, 0),
                    project(ub - self.D, hb - self.s, 0), project(ua - self.D, ha - self.s, 0)]
            if on_screen(poly):
                pygame.draw.polygon(surf, (120, 120, 128) if deck else strip, poly)
                if deck:
                    pygame.draw.polygon(surf, (200, 200, 210), poly, 2)
                    for uu in range(int(ua), int(ub), 40):
                        a = project(uu - self.D, -half + 2 - self.s, 0)
                        b = project(uu - self.D, half - 2 - self.s, 0)
                        pygame.draw.line(surf, (235, 235, 240), a, b, 1)
                else:
                    for uu in range(int(ua) + 10, int(ub), 60):
                        a = project(uu - self.D, -self.s, 0)
                        b = project(uu + 30 - self.D, -self.s, 0)
                        pygame.draw.line(surf, (235, 235, 235), a, b, 2)

    def draw_tree(self, du, dv):
        crown = project(du, dv, 11)
        trunk = project(du, dv, 0)
        pygame.draw.line(self.surf, (90, 60, 35), trunk, project(du, dv, 5), 3)
        pygame.draw.circle(self.surf, (30, 86, 40), (int(crown[0]), int(crown[1])), 9)
        pygame.draw.circle(self.surf, INK, (int(crown[0]), int(crown[1])), 9, 1)

    def draw_cactus(self, du, dv):
        a = project(du, dv, 0)
        b = project(du, dv, 9)
        pygame.draw.line(self.surf, (60, 120, 60), a, b, 5)
        c = project(du, dv, 5)
        pygame.draw.line(self.surf, (60, 120, 60), c, (c[0] + 6, c[1] - 4), 3)

    def draw_building(self, b, du, dv):
        hl, hw = b["hl"], b["hw"]
        base = [(du - hl, dv - hw), (du + hl, dv - hw), (du + hl, dv + hw), (du - hl, dv + hw)]
        top = [project(x, y, BUILD_H) for x, y in base]
        ground = [project(x, y, 0) for x, y in base]
        if self.level["biome"] == "desert":
            side, roof = (170, 130, 90), (205, 165, 115)
        else:
            side, roof = (110, 110, 115), (150, 150, 155)
        for i in range(4):
            j = (i + 1) % 4
            quad = [ground[i], ground[j], top[j], top[i]]
            pygame.draw.polygon(self.surf, side, quad)
            pygame.draw.polygon(self.surf, INK, quad, 1)
        pygame.draw.polygon(self.surf, roof, top)
        pygame.draw.polygon(self.surf, INK, top, 1)

    def draw_depot(self, du, dv, lane):
        surf = self.surf
        ground = [project(du - 24, dv - 10, 0), project(du + 24, dv - 10, 0),
                  project(du + 24, dv + 10, 0), project(du - 24, dv + 10, 0)]
        top = [project(du - 24, dv - 10, 10), project(du + 24, dv - 10, 10),
               project(du + 24, dv + 10, 10), project(du - 24, dv + 10, 10)]
        lane_col = CYAN if lane == HIGH_Z else ORANGE
        for i in range(4):
            j = (i + 1) % 4
            pygame.draw.polygon(surf, (120, 120, 120), [ground[i], ground[j], top[j], top[i]])
        pygame.draw.polygon(surf, (235, 200, 60), top)
        pygame.draw.polygon(surf, (200, 40, 40), top, 2)
        # the floor the depot refuels at
        a = project(du, dv, 0)
        b = project(du, dv, lane)
        for k in range(0, 10, 2):
            p = (a[0] + (b[0] - a[0]) * k / 10, a[1] + (b[1] - a[1]) * k / 10)
            q = (a[0] + (b[0] - a[0]) * (k + 1) / 10, a[1] + (b[1] - a[1]) * (k + 1) / 10)
            pygame.draw.line(surf, lane_col, p, q, 2)
        pygame.draw.circle(surf, lane_col, (int(b[0]), int(b[1])), 4)

    def draw_enemy(self, e, du, dv):
        if e["kind"] == "mig":
            draw_jet(self.surf, lambda x, y, z: project(du + x, dv + y, e["z"] + z),
                     "swept", (176, 44, 44), (120, 24, 24), scale=1.0, facing=-1)
        elif e["kind"] == "bomber":
            draw_jet(self.surf, lambda x, y, z: project(du + x, dv + y, e["z"] + z),
                     "flat", (110, 110, 120), (80, 80, 92), scale=1.8, facing=-1)
        else:
            tip = project(du, dv, e["z"])
            tail = project(du + 6, dv, e["z"])
            pygame.draw.line(self.surf, (220, 220, 225), tail, tip, 4)
            pygame.draw.circle(self.surf, (255, 150, 60), (int(tail[0]), int(tail[1])), 3)

    def draw_player(self):
        ac = AIRCRAFT[self.kind]
        z = self.z
        draw_jet(self.surf, lambda x, y, zz: project(x, y, z + zz), ac["shape"],
                 ac["color"], ac["accent"], scale=1.1, facing=1)

    def draw_fx(self):
        for f in self.fx:
            p = project(f["u"] - self.D, f["v"] - self.s, f["z"])
            k = f["t"] / f["max"]
            r = int((4 + 16 * k) if not f["big"] else (6 + 26 * k))
            col = (255, int(200 * (1 - k)), 60) if k < 0.6 else (120, 110, 100)
            pygame.draw.circle(self.surf, col, (int(p[0]), int(p[1])), max(2, r))

    def draw_hud(self):
        ac = AIRCRAFT[self.kind]
        L = self.level["len"]
        self.text(f"SCORE {self.score:06d}", 16, 12, TEXT, self.font_big)
        self.text(f"{self.level['name']}  {self.level_index + 1}/{len(LEVELS)}  -  {ac['name']}", 16, 44, MUTED)
        self.text(f"PLANES x{self.lives}", 16, 66, MUTED)

        self.bar(W - 236, 14, 220, "HULL", self.hull / ac["hull"], GREEN)
        frac = self.fuel / ac["fuel"]
        self.bar(W - 236, 44, 220, "FUEL", frac, GOLD if frac > 0.25 else RED)
        self.text(f"MISSILES {self.ammo}", W - 236, 74, MUTED)

        prog = clamp(self.D / L, 0.0, 1.0)
        pygame.draw.rect(self.surf, (40, 40, 50), (W // 2 - 200, 16, 400, 8), border_radius=4)
        pygame.draw.rect(self.surf, (120, 200, 240), (W // 2 - 200, 16, int(400 * prog), 8), border_radius=4)
        self.text("STRIP", W // 2 - 26, 30, MUTED)

        if self.on_ground:
            floor = "TAKE-OFF"
        elif self.zt == HIGH_Z and self.z < HIGH_Z - 1:
            floor = "CLIMBING"
        elif self.zt == LOW_Z and self.z > LOW_Z + 1:
            floor = "DESCENDING"
        else:
            floor = "HIGH" if self.z > (LOW_Z + HIGH_Z) / 2 else "LOW"
        spd = int(self.v * 3.6)
        self.text(f"{floor}   {spd} km/h", W // 2 - 90, H - 40, TEXT, self.font_big)

        if self.refuelling:
            self.text("REFUELLING", W // 2 - 60, 52, GOLD, self.font_big)
        if self.msg_t > 0 and self.msg:
            t = self.font_big.render(self.msg, True, TEXT)
            self.surf.blit(t, t.get_rect(center=(W // 2, H * 0.3)))
        self.text("arrows: floor / slide   Space: cannon   X: missile   Esc: menu", 16, H - 22, MUTED)

    def bar(self, x, y, w, label, frac, color):
        self.text(label, x, y - 2, MUTED)
        pygame.draw.rect(self.surf, (40, 40, 50), (x + 60, y, w - 60, 12), border_radius=4)
        pygame.draw.rect(self.surf, color, (x + 60, y, int((w - 60) * clamp(frac, 0, 1)), 12), border_radius=4)

    def draw_menu(self):
        surf = self.surf
        for y in range(H):
            t = y / H
            c = (int(90 + 120 * t), int(140 + 80 * t), int(210 + 30 * t))
            pygame.draw.line(surf, c, (0, y), (W, y))
        t = self.font_huge.render("SKY PATH", True, (30, 35, 50))
        surf.blit(t, t.get_rect(center=(W // 2, 80)))
        s = self.font_big.render("River raid style flight shooter", True, (30, 35, 50))
        surf.blit(s, s.get_rect(center=(W // 2, 130)))
        for i, key in enumerate(self.kinds):
            ac = AIRCRAFT[key]
            x = W // 2 - 340 + i * 240
            y = 190
            card = pygame.Rect(x, y, 220, 300)
            pygame.draw.rect(surf, (25, 30, 45), card, border_radius=10)
            pygame.draw.rect(surf, GOLD if i == self.choice else (80, 90, 110), card, 3, border_radius=10)
            cx, cy = card.centerx, card.y + 90
            draw_jet(surf, lambda du, dv, z, cx=cx, cy=cy: (cx + du * 4.0, cy + dv * 2.6 - z),
                     ac["shape"], ac["color"], ac["accent"], scale=1.0)
            name = self.font_big.render(key, True, GOLD if i == self.choice else TEXT)
            surf.blit(name, name.get_rect(center=(card.centerx, card.y + 170)))
            lines = [ac["name"], f"hull {ac['hull']}   fuel {ac['fuel']}",
                     f"missiles {ac['missiles']}", f"detected at {int(ac['detect'])} m"]
            for k, line in enumerate(lines):
                t2 = self.font.render(line, True, MUTED)
                surf.blit(t2, t2.get_rect(center=(card.centerx, card.y + 200 + k * 22)))
        hint = self.font_big.render("Left / Right choose plane     Enter to fly     Esc quit", True, (30, 35, 50))
        surf.blit(hint, hint.get_rect(center=(W // 2, H - 80)))
        pygame.display.flip()


KEYS = {
    pygame.K_UP: "up", pygame.K_DOWN: "down", pygame.K_LEFT: "left", pygame.K_RIGHT: "right",
    pygame.K_SPACE: "fire", pygame.K_x: "missile", pygame.K_RETURN: "enter", pygame.K_ESCAPE: "esc",
}
HELD = {pygame.K_LEFT: "left", pygame.K_RIGHT: "right", pygame.K_SPACE: "fire"}


def main():
    pygame.init()
    surf = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Sky Path")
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
        if game.state == "play" and "esc" in pressed:
            pass
        game.update(1.0 / FPS, held, pressed)
        game.draw()
        clock.tick(FPS)
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
