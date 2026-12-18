"""Whale + sea + particles + timing.  The window and the exporter both drive this."""
import numpy as np

from .ocean import Ambient, Backdrop, Particles, Surface
from .palette import M
from .renderer import Renderer
from .whale import Whale, radius

TAU = 2 * np.pi
BLOW = (9.55, 11.2)                       # when the whale breathes out


class Scene:
    def __init__(self, cfg):
        self.cfg = cfg
        self.R = Renderer(cfg)
        self.seed = cfg.seed
        self._build()

    def _build(self):
        cfg = self.cfg
        rng = np.random.default_rng(self.seed)
        self.rng = rng
        self.whale = Whale(rng, cfg.density)
        self.sea = Surface(cfg, rng, cfg.density)
        self.parts = Particles()
        self.amb = Ambient(cfg, rng, cfg.density)
        self.back = Backdrop(self.R, cfg, rng)
        self.t = 0.0
        self.clock = 0.0                   # performance time (speed applied)
        self._prev_spine = None
        self._acc = {}
        self.R.reset()

    def replay(self):
        self._build()

    def splash(self):
        """Click: a burst of spray from the surface above the whale."""
        x = float(np.clip(self.whale.last["P"][0][0], -0.9, 0.9)) if hasattr(self.whale, "last") else 0.0
        self._spray(np.array([[x, self.cfg.surface]]), 250, 1.6)

    # ------------------------------------------------------------------ helpers
    def _rate(self, key, rate, dt):
        self._acc[key] = self._acc.get(key, 0.0) + rate * dt
        n = int(self._acc[key])
        self._acc[key] -= n
        return n

    def _spray(self, at, n, power=1.0, up=1.0):
        r = self.rng
        if n <= 0 or len(at) == 0:
            return
        o = at[r.integers(0, len(at), n)] + np.stack([r.normal(0, 0.02, n), np.zeros(n)], 1)
        ang = np.radians(90 + r.normal(0, 28, n))
        sp = r.uniform(0.3, 1.0, n) * power
        v = np.stack([np.cos(ang) * sp, np.sin(ang) * sp * up], 1)
        self.parts.add(o, v, r.uniform(0.6, 1.4, n), r.uniform(0.5, 1.0, n), M["foam"],
                       np.where(r.random(n) < 0.3, 2.0, 1.0), 2.4, 0.6, 0)

    # --------------------------------------------------------------------- step
    def step(self, dt):
        cfg = self.cfg
        if cfg.loop and self.clock >= cfg.duration:
            self._build()
        self.t += dt
        self.clock += dt * cfg.speed
        t, r = self.clock, self.rng
        sea = self.sea
        P = self.whale.spine(t)[1]
        V = (P - self._prev_spine) / max(dt, 1e-6) if self._prev_spine is not None else np.zeros_like(P)
        self._prev_spine = P

        # where the body cuts the waterline: white water, scaled by how fast it moves through
        s = np.linspace(0, 1, len(P))
        rr = radius(s)
        sy = sea.height(P[:, 0], t)
        cut = np.abs(P[:, 1] - sy) < rr * 0.9
        if cut.any():
            vy = np.abs(V[cut, 1]).mean()
            n = self._rate("cut", 40 + 260 * min(vy, 1.5), dt)
            xs = P[cut, 0] * np.cos(cfg.yaw)
            self._spray(np.stack([xs, sy[cut]], 1), n, 0.55 + 0.6 * min(vy, 1.5))
            if self._rate("ring", 2.0, dt):
                sea.ring(float(xs.mean()), t, 0.012 + 0.02 * min(vy, 1.0))

        # the blow: a bushy V of spray that turns into drifting mist
        if BLOW[0] < t < BLOW[1]:
            hole, up = self.whale.blowhole(t, cfg.yaw)
            k = np.clip((t - BLOW[0]) / 0.25, 0, 1) * np.clip((BLOW[1] - t) / 0.6, 0, 1)
            n = self._rate("blow", 1400 * k, dt)
            if n:
                side = r.choice([-1.0, 1.0], n)
                ang = np.radians(90 + side * r.uniform(6, 18, n) + r.normal(0, 4, n))
                sp = r.uniform(1.7, 2.6, n) * (0.8 + 0.2 * k)
                v = np.stack([np.cos(ang) * sp, np.sin(ang) * sp], 1)
                o = hole + r.normal(0, 0.008, (n, 2))
                mist = r.random(n) < 0.45
                self.parts.add(o[~mist], v[~mist], r.uniform(0.7, 1.2, (~mist).sum()), r.uniform(0.6, 1.0, (~mist).sum()),
                               M["white"], np.where(r.random((~mist).sum()) < 0.4, 2.0, 1.0), 2.2, 0.9, 0)
                self.parts.add(o[mist], v[mist] * 0.75, r.uniform(2.0, 3.8, mist.sum()), r.uniform(0.15, 0.4, mist.sum()),
                               M["foam"], np.full(mist.sum(), 3.0), 0.55, 1.8, 1)

        # flukes in the air: water streams off the trailing edge
        wy = getattr(self.whale, "last", {}).get("world_y")
        if wy is not None:
            tail = (self.whale.kind == 3) & (self.whale.b > 0.9)
            scr = self.whale.last["screen"]
            above = tail & (wy > cfg.surface + 0.03)
            if above.any():
                n = self._rate("drip", 220, dt)
                idx = np.flatnonzero(above)[r.integers(0, above.sum(), n)]
                self.parts.add(scr[idx], np.stack([r.normal(0, 0.05, n), r.uniform(-0.3, 0.0, n)], 1),
                               r.uniform(0.8, 1.6, n), r.uniform(0.5, 1.0, n), M["foam"],
                               np.where(r.random(n) < 0.3, 2.0, 1.0), 2.0, 0.2, 0)

        # bubbles while it dives
        if t > 12.5:
            hole, _ = self.whale.blowhole(t, cfg.yaw)
            if hole[1] < cfg.surface - 0.05:
                n = self._rate("bub", 70, dt)
                self.parts.add(hole + r.normal(0, 0.02, (n, 2)), np.stack([r.normal(0, 0.03, n), r.uniform(0.15, 0.4, n)], 1),
                               r.uniform(3, 6, n), r.uniform(0.4, 0.9, n), M["foam"],
                               np.where(r.random(n) < 0.4, 2.0, 1.0), -0.15, 0.4, 2)

        self.parts.step(dt, t, sea, on_pop=self._pop)

    def _pop(self, at):
        if len(at):
            self._spray(at, min(len(at) * 3, 30), 0.25)

    # ------------------------------------------------------------------- render
    def render(self):
        cfg, t = self.cfg, self.clock
        scr, nrm, z = self.whale.points(t, cfg.yaw)
        wy = self.whale.last["world_y"]
        w = self.whale
        rim = 1 - np.abs(nrm[:, 2])
        lit = np.clip(nrm[:, 1], 0, 1)
        depth = np.clip(cfg.surface - wy, 0, None)
        above = wy > self.sea.height(scr[:, 0], t)
        fade = np.where(above, 1.25, np.exp(-depth * 0.55) * 0.95)
        intro = min(1.0, self.t / 1.0)
        al = w.al * (0.30 + 0.55 * rim ** 2 + 0.35 * lit) * fade * (0.85 + 0.15 * np.sin(2.1 * t + w.tw))
        mat = np.clip(w.mat + 0.18 * rim ** 3 + np.where(above, 0.12, 0.0), 0, 1)

        layers = [(scr, al, mat, w.size),
                  self.sea.points(t, self.back.moon_x),
                  self.amb.points(t),
                  self.parts.points()]
        pos = np.vstack([l[0] for l in layers])
        alpha = np.concatenate([np.asarray(l[1], float) for l in layers]) * intro
        mats = np.concatenate([np.asarray(l[2], float) for l in layers])
        size = np.concatenate([np.asarray(l[3], float) for l in layers])
        self._count = len(alpha)
        return self.R.render(pos.astype(np.float32), alpha.astype(np.float32), mats.astype(np.float32),
                             size.astype(np.float32), bg=self.back.frame(t))

    @property
    def dots(self):
        return getattr(self, "_count", 0)
