"""Ties everything together: choreography -> figure, leaves, ink slash, particles, fog, quote."""
import numpy as np

from . import choreo, palette as P
from .background import Fog, build
from .effects import Leaves, Particles
from .figure import BLADE, Figure, perp, solve
from .quote import Quote
from .renderer import Renderer


def _seg_dist(p, a, b):
    d = b - a
    t = np.clip(((p - a) @ d) / max(d @ d, 1e-12), 0, 1)
    q = a + np.outer(t, d)
    return np.hypot(*(p - q).T)


class Scene:
    def __init__(self, cfg):
        self.cfg = cfg
        self.R = Renderer(cfg)
        rng = np.random.default_rng(cfg.seed)
        self.bg = build(self.R, rng, 1.0)
        self.fog = Fog(self.R, rng)
        self.quote = Quote(cfg, np.random.default_rng(cfg.seed + 1))
        self.seed = cfg.seed
        self._build()

    def _build(self):
        cfg = self.cfg
        rng = np.random.default_rng(self.seed + 7)
        self.figure = Figure(rng, 1.0)
        self.leaves = Leaves(rng, cfg.leaves, self._hero_targets())
        self.parts = Particles()
        self.rng = rng
        self.t = 0.0
        self.figure.update(choreo.pose(0.0), 0.0, 0.0)
        self._last_blade = None
        self._gust = 0.0

    def _hero_targets(self):
        """Points the blade tip region will sweep through, and when: leaves are sent there."""
        out = []
        for f, frac in ((0.42, 0.92), (0.55, 0.75), (0.66, 0.95), (0.78, 0.82)):
            tc = choreo.CUT_START + (choreo.CUT_END - choreo.CUT_START) * f
            j = solve(choreo.pose(tc))
            out.append((j["guard"] + j["u"] * BLADE * frac, tc))
        return out

    def replay(self):
        self._build()

    def gust(self):
        self._gust = 1.0
        self.leaves.vel[:, 0] -= 0.25

    @property
    def time(self):
        return self.t

    # ------------------------------------------------------------------ step
    def step(self, dt):
        cfg = self.cfg
        if cfg.loop and self.t + dt > cfg.duration:
            self._build()
        self.t += dt
        t = self.t
        p = choreo.pose(t)
        j = self.figure.update(p, t, dt)
        self.leaves.step(dt, t)
        self._gust = max(0.0, self._gust - dt * 0.5)

        # the slash: ink stroke, cut leaves, embers
        blade = (j["guard"].copy(), j["tip"].copy())
        if self._last_blade is not None and choreo.CUT_START + 0.15 <= t <= choreo.CUT_END + 0.08:
            self._slash(self._last_blade, blade, dt)
        self._last_blade = blade
        self.parts.step(dt)

    def _slash(self, b0, b1, dt):
        r = self.rng
        g0, t0 = b0
        g1, t1 = b1
        speed = np.hypot(*(t1 - t0)) / max(dt, 1e-6)
        if speed < 2.5:
            return
        # ink: fill the area swept by the outer 60% of the blade, brushed in lanes
        n = int(np.clip(speed * 120 * dt * 30, 120, 1400))
        s = 0.74 + 0.28 * r.random(n) ** 0.7                 # outer quarter of the blade: a crescent
        f = r.random(n)                                       # between previous and current frame
        a = g0 + (t0 - g0) * s[:, None]
        b = g1 + (t1 - g1) * s[:, None]
        pos = a + (b - a) * f[:, None]
        lane = np.sin(s * 55 + r.normal(0, 0.4, n))
        al = (0.15 + 0.75 * (lane > 0.1)) * (0.35 + 0.65 * np.sin(np.pi * np.clip((s - 0.74) / 0.28, 0, 1)))
        move = (t1 - t0) / max(np.hypot(*(t1 - t0)), 1e-9)
        out = (pos - g1) / np.maximum(np.hypot(*(pos - g1).T), 1e-6)[:, None]
        vel = out * r.uniform(0.05, 0.35, (n, 1)) + move * 0.08 + r.normal(0, 0.05, (n, 2))
        col = np.asarray(P.INK, float) + r.normal(0, 5, (n, 3))
        self.parts.add(pos, vel, col, al, life=r.uniform(1.6, 2.8, n), hold=r.uniform(0.35, 0.8, n),
                       size=np.where(r.random(n) < 0.35, 2.0, 1.0), drag=1.2)
        # embers off the tip
        k = int(np.clip(speed * 4, 4, 40))
        self.parts.add(np.repeat(t1[None], k, 0) + r.normal(0, 0.01, (k, 2)),
                       move * r.uniform(0.3, 1.0, (k, 1)) + r.normal(0, 0.25, (k, 2)),
                       P.EMBER, 1.0, life=r.uniform(0.4, 1.2, k), size=np.where(r.random(k) < 0.5, 3.0, 2.0),
                       grav=0.3, drag=1.5)
        # leaves in the way are cut
        L = self.leaves
        cen = L.where(self.t)
        live = np.flatnonzero(L.gone <= 0)
        if len(live):
            hit = np.zeros(len(live), bool)
            for f in (0.0, 0.33, 0.66, 1.0):
                ga, ta = g0 + (g1 - g0) * f, t0 + (t1 - t0) * f
                hit |= _seg_dist(cen[live], ga, ta) < L.size[live] * 0.9 + 0.012
            normal = perp((t1 - g1) / max(np.hypot(*(t1 - g1)), 1e-9))
            for i in live[hit]:
                L.cut(i, self.t, normal, move * 0.6, self.parts)

    # ------------------------------------------------------------------ render
    def camera(self):
        t, d = self.t, self.cfg.duration
        z = 1.0 + 0.05 * min(t / d, 1.0)
        dx = dy = 0.0
        if choreo.CUT_END - 0.05 < t < choreo.CUT_END + 0.4:                   # impact shake
            k = (choreo.CUT_END + 0.4 - t) / 0.45
            dx = 7 * k * np.sin(95 * t) * self.R.k
            dy = 5 * k * np.cos(81 * t) * self.R.k
        return z, dx, dy

    def render(self):
        import cv2
        R, cam = self.R, self.camera()
        z, dx, dy = cam
        M = np.float32([[z, 0, R.cx * (1 - z) + dx], [0, z, R.cy * (1 - z) + dy]])
        img = cv2.warpAffine(self.bg, M, (R.W, R.H), borderMode=cv2.BORDER_REFLECT)

        def put(layer, ink=None):
            pos, al, col, size = layer
            if len(pos):
                x, y = R.to_px(np.asarray(pos), cam)
                R.composite(img, x, y, np.asarray(al, np.float32), np.asarray(col, np.float32),
                            np.asarray(size, np.float32), ink=ink)

        def merge(parts):
            parts = [p for p in parts if len(p[0])]
            if not parts:
                return np.zeros((0, 2)), np.zeros(0), np.zeros((0, 3)), np.zeros(0)
            return (np.vstack([p[0] for p in parts]), np.concatenate([np.asarray(p[1], float) for p in parts]),
                    np.vstack([p[2] for p in parts]), np.concatenate([np.asarray(p[3], float) for p in parts]))

        put(self.leaves.dots(self.t, False))                                    # far leaves
        back, body, front = self.figure.layers(wind=1.0 + 0.6 * self._gust)
        fi = self.cfg.ink * 1.6
        put(merge(back), fi); put(merge(body), fi); put(merge(front), fi)
        put(self.leaves.dots(self.t, True))                                     # near leaves
        put(self.parts.points())                                                # ink, debris, embers
        a = self.fog.alpha(self.t, self.cfg.fog)[..., None]
        img += (P.arr(P.FOG) - img) * a
        self.quote.draw(R, img, self.t)
        frame = np.clip(img, 0, 255).astype(np.uint8)
        self.last = frame
        return frame
