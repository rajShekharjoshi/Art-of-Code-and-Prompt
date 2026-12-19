"""Ray-trace the solar system into a grid of coloured characters.

Every character cell shoots one ray from the camera. The ray can hit the Sun, a planet or a moon
(sphere), Saturn's or Uranus's rings (plane), or nothing (then it may pass the corona, an orbit
line, the Milky Way). The hit gives a brightness, which picks a character from a density ramp, and
a colour. Stars, asteroids, the comet, labels and the fact panel are written in as characters.
"""
import numpy as np

from . import bodies as B
from .camera import DURATION, camera, shot_at
from .glyphs import RAMP, Atlas, Grid, ramp_codes
from .noise import fbm

TAU = 2 * np.pi
WHITE = np.array([235, 240, 255], np.float32)
DIM = np.array([140, 150, 180], np.float32)


def _unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def _rot_y(v, a):
    c, s = np.cos(a), np.sin(a)
    return np.stack([v[:, 0] * c + v[:, 2] * s, v[:, 1], -v[:, 0] * s + v[:, 2] * c], 1)


def _rot_z(v, a):
    c, s = np.cos(a), np.sin(a)
    return np.stack([v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c, v[:, 2]], 1)


class Scene:
    def __init__(self, cfg):
        self.cfg = cfg
        k = cfg.width / 1080
        self.cw, self.ch = max(4, round(cfg.cell_w * k)), max(7, round(cfg.cell_h * k))
        self.cols, self.rows = cfg.width // self.cw, cfg.height // self.ch
        self.atlas = Atlas(self.cw, self.ch)
        W, H = self.cols * self.cw, self.rows * self.ch
        cx = ((np.arange(self.cols) + 0.5) * self.cw - W / 2) / (H / 2)
        cy = (H / 2 - (np.arange(self.rows) + 0.5) * self.ch) / (H / 2)
        self.px, self.py = [a.ravel() for a in np.meshgrid(cx, cy)]
        self.aspect = W / H
        rng = np.random.default_rng(cfg.seed)
        n = 2600                                                          # background stars
        self.star = _unit(rng.normal(0, 1, (n, 3)))
        self.star_b = rng.random(n) ** 3
        self.star_c = np.array([[200, 215, 255], [255, 240, 220], [255, 210, 170]], np.float32)[rng.integers(0, 3, n)]
        self.star_ph = rng.uniform(0, TAU, n)
        self.gal = _unit(np.array([0.3, 0.5, -0.8]))                      # Milky Way plane normal
        n = 3200                                                          # asteroid belt
        self.belt_r = rng.uniform(4.35, 5.15, n)
        self.belt_a = rng.uniform(0, TAU, n)
        self.belt_y = rng.normal(0, 0.06, n)
        self.belt_w = B.angular_speed(1680) * (4.75 / self.belt_r) ** 1.5
        self.belt_ch = np.array([ord(c) for c in ".,'`:;"], np.int32)[rng.integers(0, 6, n)]
        self.tail = rng.random(900)                                       # comet tail
        self.tail_j = rng.normal(0, 1, (900, 3))
        self.t = 0.0
        self.shot = -1
        self.cut = -9.0

    # ------------------------------------------------------------------ helpers
    def step(self, dt):
        self.t += dt * self.cfg.time_scale

    def _project(self, P, o, fwd, right, up, th):
        """World points -> (row, col, distance, in_front)."""
        v = P - o
        z = v @ fwd
        x, y = (v @ right) / np.maximum(z, 1e-6) / th, (v @ up) / np.maximum(z, 1e-6) / th
        col = np.floor((x * (self.rows * self.ch / 2) + self.cols * self.cw / 2) / self.cw).astype(int)
        row = np.floor((self.rows * self.ch / 2 - y * (self.rows * self.ch / 2)) / self.ch).astype(int)
        ok = (z > 0.05) & (col >= 0) & (col < self.cols) & (row >= 0) & (row < self.rows)
        return row, col, np.linalg.norm(v, axis=1), ok

    def comet(self, t):
        ph = 2.3 + t * 0.11
        r = 3.2 * (1 + 0.82) / (1 + 0.82 * np.cos(ph))
        p = np.array([r * np.cos(ph), 0.0, r * np.sin(ph)])
        inc = 0.35
        return np.array([p[0], p[2] * np.sin(inc), p[2] * np.cos(inc)])

    # ------------------------------------------------------------------ frame
    def render(self):
        cfg, t = self.cfg, self.t
        k = cfg.orbit_speed
        centres, moons = B.positions(t, k)
        allc = dict(centres, SUN=np.zeros(3))
        o, look, fov, si, shot, local = camera(t, allc)
        if si != self.shot:
            self.shot, self.cut = si, t
        fwd = _unit(look - o)
        right = np.cross(fwd, [0, 1, 0])
        right = _unit(right if np.linalg.norm(right) > 1e-3 else np.array([1.0, 0, 0]))
        up = np.cross(right, fwd)
        th = np.tan(np.radians(fov) / 2)
        D = _unit(fwd[None] + (self.px * th)[:, None] * right[None] + (self.py * th)[:, None] * up[None])
        M = len(D)
        bright = np.zeros(M, np.float32)
        rgb = np.zeros((M, 3), np.float32)
        code = np.zeros(M, np.int32)                                       # 0 = use the ramp

        # ---- background: Milky Way haze and the Sun's corona
        mw = np.exp(-((D @ self.gal) / 0.16) ** 2)
        haze = mw * fbm(D * 5.0 + 3.0, 3)
        bright += 0.16 * haze
        rgb += np.float32([110, 115, 170]) * (haze[:, None] * 0.9 + 0.1)
        oc = -o                                                            # sun at the origin
        tc = D @ oc
        perp = np.linalg.norm(oc[None] - tc[:, None] * D, axis=1)
        R_s = B.SUN["r"]
        ang = np.arctan2(D @ up, D @ right)
        streak = 0.55 + 0.45 * fbm(np.stack([np.cos(ang) * 3, np.sin(ang) * 3, np.full(M, t * 0.15)], 1), 3)
        cor = np.where((tc > 0) & (perp > R_s), np.exp(-(perp - R_s) / (0.14 * R_s)) * 0.9 + 0.2 * streak * np.exp(-(perp - R_s) / (0.42 * R_s)), 0.0)
        cor = np.where(cor > 0.05, cor, 0.0)
        bright = np.maximum(bright, cor)
        rgb = np.where(cor[:, None] > 0.02, np.float32([255, 160, 50]) * (0.6 + 0.4 * np.minimum(1, cor))[:, None], rgb)

        # ---- spheres: sun, planets, moons
        names = ["SUN"] + [p["name"] for p in B.PLANETS]
        C = np.array([allc[n] for n in names] + moons)
        Rr = np.array([R_s] + [p["r"] for p in B.PLANETS] + [m[2] for m in B.MOONS])
        L = o[None] - C                                                     # (N, 3)
        b = D @ L.T                                                          # (M, N)
        cc = (L * L).sum(1) - Rr * Rr
        disc = b * b - cc[None]
        tt = np.where(disc > 0, -b - np.sqrt(np.maximum(disc, 0)), np.inf)
        tt = np.where(tt > 1e-3, tt, np.inf)
        hit = np.argmin(tt, 1)
        thit = tt[np.arange(M), hit]
        has = np.isfinite(thit)

        texs = [B.SUN["tex"]] + [p["tex"] for p in B.PLANETS] + [m[5] for m in B.MOONS]
        spins = [0.12] + [p["spin"] for p in B.PLANETS] + [0.3] * len(B.MOONS)
        tilts = [0.0] + [0.41 if p["name"] == "EARTH" else (1.71 if p["name"] == "URANUS" else 0.0) for p in B.PLANETS] + [0.0] * len(B.MOONS)
        P = o[None] + D * np.where(has, thit, 0)[:, None]
        for j in np.unique(hit[has]):
            m = has & (hit == j)
            n = _unit(P[m] - C[j])
            q = _rot_y(_rot_z(n, -tilts[j]), -spins[j] * t)
            col = texs[j](q, t)
            if j == 0:                                                       # the Sun glows
                limb = np.clip(-(n * D[m]).sum(1), 0, 1) ** 0.45
                bright[m] = 0.72 + 0.28 * limb
                rgb[m] = col * (0.75 + 0.35 * limb)[:, None]
                continue
            Ls = _unit(-C[j][None])
            dif = np.clip((n * Ls).sum(1), 0, 1)
            if j >= 1 + len(B.PLANETS):                                        # moons: shadowed by nothing, lit by the Sun
                pass
            lum = col @ np.array([0.3, 0.55, 0.15]) / 255
            bright[m] = np.clip(0.05 + 0.95 * dif ** 0.85 * (0.55 + 0.6 * lum), 0, 1)
            rgb[m] = col * (0.28 + 0.9 * dif)[:, None]
            name = names[j] if j < len(names) else ""
            if name in ("EARTH", "VENUS", "NEPTUNE", "URANUS"):              # atmosphere rim
                rim = (1 - np.clip(-(n * D[m]).sum(1), 0, 1)) ** 3 * np.clip(dif * 1.5 + 0.1, 0, 1)
                rgb[m] += np.float32([90, 150, 255]) * rim[:, None]
                bright[m] = np.maximum(bright[m], rim * 0.7)
            if name == "EARTH":                                               # city lights on the night side
                night = (dif < 0.03) & B.earth_night(q, t)
                idx = np.flatnonzero(m)[night]
                code[idx] = ord("*"); rgb[idx] = (255, 190, 90)

        # ---- rings (Saturn, Uranus): semi-transparent bands with the planet's shadow
        for p in B.PLANETS:
            if "ring" not in p:
                continue
            r_in, r_out, tilt, rcol = p["ring"]
            c = centres[p["name"]]
            nr = np.array([np.sin(tilt) * np.cos(0.5), np.cos(tilt), np.sin(tilt) * np.sin(0.5)])
            den = D @ nr
            tr = ((c - o) @ nr) / np.where(np.abs(den) < 1e-6, 1e-6, den)
            Q = o[None] + D * tr[:, None]
            rho = np.linalg.norm(Q - c, axis=1) / p["r"]
            on = (tr > 0) & (tr < thit) & (rho > r_in) & (rho < r_out)
            if not on.any():
                continue
            u = (rho[on] - r_in) / (r_out - r_in)
            if p["name"] == "SATURN":
                dens = 0.55 + 0.35 * np.sin(u * 70) * np.sin(u * 23) + 0.25 * (u > 0.35)
                dens = np.where((u > 0.69) & (u < 0.75), 0.05, dens)           # the Cassini division
                dens *= np.where(u < 0.12, 0.4, 1.0)
            else:
                dens = np.full(len(u), 0.6)
            Lp = _unit(-Q[on])                                                 # shadow of the planet on the ring
            w = Q[on] - c
            bb = (w * Lp).sum(1)
            shadow = (bb < 0) & ((w * w).sum(1) - bb * bb < p["r"] ** 2)
            lit = np.where(shadow, 0.15, 0.95)
            a = np.clip(dens, 0, 1) * 0.9
            idx = np.flatnonzero(on)
            rb = np.clip(0.2 + 0.7 * dens * lit, 0, 1)
            bright[idx] = bright[idx] * (1 - a) + rb * a
            rgb[idx] = rgb[idx] * (1 - a[:, None]) + np.float32(rcol) * (0.35 + 0.7 * lit)[:, None] * a[:, None]
            code[idx] = np.where(a > 0.3, 0, code[idx])

        # ---- orbits on the ecliptic
        sh_i, sh, _, _ = shot_at(t)
        orbit_a = 1.0 if sh["follow"] == "SUN" else 0.45
        dy = D[:, 1]
        tp = -o[1] / np.where(np.abs(dy) < 1e-6, -1e-6, dy)
        Pp = o[None] + D * tp[:, None]
        rho = np.hypot(Pp[:, 0], Pp[:, 2])
        w = tp * (2 * th / self.rows) * 0.55 / np.maximum(np.abs(dy), 0.12)
        for p in B.PLANETS:
            ln = (tp > 0) & (tp < thit) & (np.abs(rho - p["a"]) < w) & (bright < 0.3)
            bright[ln] = np.maximum(bright[ln], 0.22 * orbit_a)
            code[ln] = ord(".")
            rgb[ln] = np.float32(p["color"]) * 0.55 * orbit_a

        grid = Grid(self.rows, self.cols)
        codes = np.where(code > 0, code, ramp_codes(bright))
        grid.code[:] = codes.reshape(self.rows, self.cols)
        grid.rgb[:] = (rgb * np.clip(0.45 + 0.75 * bright, 0, 1.2)[:, None]).reshape(self.rows, self.cols, 3)
        tgrid = thit.reshape(self.rows, self.cols)
        empty = (bright.reshape(self.rows, self.cols) < 0.12) & (code.reshape(self.rows, self.cols) == 0)

        # ---- stars (at infinity) where nothing else is
        z = self.star @ fwd
        x, y = (self.star @ right) / np.maximum(z, 1e-6) / th, (self.star @ up) / np.maximum(z, 1e-6) / th
        col = np.floor((x * (self.rows * self.ch / 2) + self.cols * self.cw / 2) / self.cw).astype(int)
        row = np.floor((self.rows * self.ch / 2 - y * (self.rows * self.ch / 2)) / self.ch).astype(int)
        ok = (z > 0) & (col >= 0) & (col < self.cols) & (row >= 0) & (row < self.rows)
        ok[ok] &= empty[row[ok], col[ok]]
        tw = 0.6 + 0.4 * np.sin(t * 3 + self.star_ph)
        sb = self.star_b * tw
        ch_ = np.where(sb > 0.55, ord("*"), np.where(sb > 0.25, ord("+"), ord(".")))
        grid.code[row[ok], col[ok]] = ch_[ok]
        grid.rgb[row[ok], col[ok]] = self.star_c[ok] * (0.35 + 0.65 * sb[ok])[:, None]

        # ---- asteroid belt
        a = self.belt_a + self.belt_w * k * t
        Pb = np.stack([self.belt_r * np.cos(a), self.belt_y, -self.belt_r * np.sin(a)], 1)
        row, col, dist, ok = self._project(Pb, o, fwd, right, up, th)
        ok[ok] &= dist[ok] < tgrid[row[ok], col[ok]]
        grid.code[row[ok], col[ok]] = self.belt_ch[ok]
        grid.rgb[row[ok], col[ok]] = np.float32([170, 150, 125]) * (0.6 + 0.4 * orbit_a)

        # ---- the comet: a bright head and a tail pointing away from the Sun
        hd = self.comet(t)
        away = _unit(hd)
        s = self.tail
        spread = 0.05 + 0.3 * s
        Pt = hd[None] + away[None] * (s * 2.6)[:, None] + self.tail_j * spread[:, None] * 0.5
        row, col, dist, ok = self._project(Pt, o, fwd, right, up, th)
        ok[ok] &= dist[ok] < tgrid[row[ok], col[ok]]
        tb = (1 - s) ** 1.5
        tch = np.array([ord(c) for c in " .'`:-~+*"], np.int32)
        grid.code[row[ok], col[ok]] = tch[np.clip((tb[ok] * 8).astype(int), 1, 8)]
        grid.rgb[row[ok], col[ok]] = np.float32([170, 215, 255]) * (0.4 + 0.6 * tb[ok])[:, None]
        r_, c_, d_, ok_ = self._project(hd[None], o, fwd, right, up, th)
        if ok_[0] and d_[0] < tgrid[r_[0], c_[0]]:
            grid.write(r_[0], c_[0], "@", (230, 245, 255))

        if cfg.hud:
            self._hud(grid, t, centres, o, fwd, right, up, th, tgrid, sh_i, sh, local)
        self._glitch(grid, t)
        return grid.to_image(self.atlas, cfg.theme, cfg.glow)

    # ------------------------------------------------------------------ text in characters
    def _type(self, text, secs, cps=26):
        n = int(max(0, secs) * cps)
        return text[:n] + ("_" if n < len(text) and int(secs * 6) % 2 == 0 else "")

    def _hud(self, grid, t, centres, o, fwd, right, up, th, tgrid, si, sh, local):
        title = "S O L A R   S Y S T E M"
        grid.write(1, 0, self._type(title, t - 0.3, 14) if t < 4 else title, WHITE, "center")
        sub = f"- {sh['title']} -"
        grid.write(3, 0, self._type(sub, local - 0.15, 30), DIM, "center")
        days = t * B.angular_speed(365.25, self.cfg.orbit_speed) / TAU * 365.25
        grid.write(self.rows - 2, 2, f"t + {days:7.0f} days", DIM * 0.8)
        grid.write(self.rows - 2, 2, f"{si + 1}/8", DIM * 0.8, "right")

        if sh["follow"] == "SUN":                                            # labels next to each planet
            for p in B.PLANETS:
                row, col, dist, ok = self._project(centres[p["name"]][None], o, fwd, right, up, th)
                if ok[0] and dist[0] <= tgrid[row[0], col[0]] + p["r"] * 1.5:
                    pr = int(p["r"] / dist[0] / th * self.rows / 2 * self.ch / self.cw) + 2
                    grid.write(row[0], col[0] + pr, p["name"].title(), np.float32(p["color"]))
            row, col, dist, ok = self._project(np.zeros((1, 3)), o, fwd, right, up, th)
            if ok[0] and sh["panel"] is None:
                grid.write(row[0] + max(3, int(B.SUN["r"] / dist[0] / th * self.rows / 2)) + 1, col[0] - 1, "Sun", np.float32([255, 210, 120]))

        name = sh["panel"]
        if name:                                                             # the fact panel
            body = B.SUN if name == "SUN" else next(p for p in B.PLANETS if p["name"] == name)
            r1 = self.rows - 4
            r0 = r1 - len(body["facts"]) - 3
            c0, c1 = 4, self.cols - 5
            grid.box(r0, c0, r1, c1, DIM * 0.9)
            grid.write(r0 + 1, c0 + 3, self._type(body["name"], local - 0.3, 30), np.float32(body["color"]))
            for i, f in enumerate(body["facts"]):
                grid.write(r0 + 2 + i, c0 + 3, self._type("> " + f, local - 0.6 - i * 0.45, 40), WHITE * 0.9)

    def _glitch(self, grid, t):
        g = t - self.cut
        if 0 <= g < 0.2 and self.t > 0.2:
            rng = np.random.default_rng(int(t * 1000))
            m = rng.random((grid.rows, grid.cols)) < 0.12 * (1 - g / 0.2)
            grid.code[m] = rng.integers(33, 127, m.sum())
            grid.rgb[m] = (120, 255, 170)
            for r in rng.integers(0, grid.rows, 6):
                grid.code[r] = np.roll(grid.code[r], rng.integers(-8, 8))
                grid.rgb[r] = np.roll(grid.rgb[r], rng.integers(-8, 8), axis=0)
