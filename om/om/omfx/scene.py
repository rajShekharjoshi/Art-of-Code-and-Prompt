"""Ties the medallion, god rays, mandala, sound rings, sparks and camera together."""
import numpy as np

from .config import T_ALIVE, T_AWAKE
from .effects import Rings, Sky, Sparks
from .geometry import TAU, View, ease_io, smooth
from .medallion import Medallion
from .palette import M
from .renderer import Renderer

_f = np.float32


class Mandala:
    """A faint lotus mandala of dots behind the medallion, turning the other way."""

    def __init__(self, rng, density=1.0):
        P, A = [], []
        for rad, petals, k in ((1.42, 32, 2600), (1.62, 16, 2600), (1.86, 48, 3000), (2.15, 24, 3200)):
            k = int(k * density)
            a = rng.uniform(0, TAU, k)
            bump = np.abs(np.cos(a * petals / 2)) ** 3
            r = rad + 0.06 * bump * rng.random(k) + rng.normal(0, 0.004, k)
            P.append(np.stack([r * np.cos(a), r * np.sin(a)], 1)); A.append(0.10 + 0.10 * bump)
        k = int(4000 * density)                                 # dot rosettes between the rings
        a = np.repeat(np.linspace(0, TAU, 36, endpoint=False), k // 36) + rng.normal(0, 0.012, k // 36 * 36)
        r = 1.74 + rng.normal(0, 0.012, len(a))
        P.append(np.stack([r * np.cos(a), r * np.sin(a)], 1)); A.append(np.full(len(a), 0.16))
        self.p = np.vstack(P); self.a = np.concatenate(A)
        self.r, self.th = np.hypot(*self.p.T), np.arctan2(self.p[:, 1], self.p[:, 0])

    def dots(self, ang, view, alpha):
        a = self.th + ang
        pos, _ = view.project(self.r * np.cos(a), self.r * np.sin(a), np.full(len(a), -0.25))
        return pos, (self.a * alpha).astype(_f), np.full(len(a), M["deep"] + 0.05, _f), np.ones(len(a), _f)


class Scene:
    def __init__(self, cfg):
        self.cfg = cfg
        self.renderer = Renderer(cfg)
        self.seed = cfg.seed
        self.look = 0.0
        self._build()

    def _build(self):
        cfg = self.cfg
        self.med = Medallion(self.seed, cfg.density)
        self.rng = np.random.default_rng(self.seed + 7)
        self.sky = Sky(np.random.default_rng(self.seed + 3), cfg.density)
        self.mandala = Mandala(np.random.default_rng(self.seed + 4), cfg.density)
        self.rings = Rings(np.random.default_rng(self.seed + 9))
        self.sparks = Sparks(cfg.sparks, self.seed)
        nr = int(9000 * cfg.density)                                     # god-ray dots: 36 beams
        self.ray_k = self.rng.integers(0, 36, nr)
        self.ray_s = self.rng.random(nr)
        self.ray_j = self.rng.normal(0, 1, nr)
        self.t = 0.0
        self.awake_t = T_AWAKE
        self._woke = False
        self._chant = -1
        self._ember = 0.0
        self._count = 0
        self.renderer.reset()

    # --------------------------------------------------------------- control
    def replay(self):
        self._build()

    def new_seed(self):
        self.seed += 1
        self._build()

    def awaken(self):
        """Trigger the awakening again (once formed)."""
        if self.t > 11.0:
            self.awake_t = self.t
            self._woke = False

    def seek(self, seconds):
        for _ in range(int(max(0, seconds) * 30)):
            self.step(1 / 30)

    @property
    def dots(self):
        return self._count

    # ------------------------------------------------------------- timeline
    def resonance(self, t):
        return float(smooth((t - 11.0) / (self.awake_t - 11.0 + 1e-6))) if t < self.awake_t else 0.0

    def power(self, t):
        after = float(smooth((t - self.awake_t) / 0.6)) if t >= self.awake_t else 0.0
        return 0.3 * float(smooth((t - 7.4) / 2.0)) + 0.25 * self.resonance(t) + 0.6 * after

    def sun_angle(self, t):
        spin = 0.9 * float(ease_io((t - self.awake_t) / 2.6)) if t > self.awake_t else 0.0
        return -0.05 * max(0.0, t - 4.0) - spin                          # clockwise, with a kick at the awakening

    def chant(self, t):
        """0..1 pulse each time the Om sounds (after it is alive)."""
        if t < T_ALIVE:
            return 0.0
        ph = ((t - T_ALIVE) % self.cfg.chant) / self.cfg.chant
        return float(np.exp(-ph * 6.0))

    def view(self, t):
        ts = self.awake_t
        sway = 0.30 * np.sin(0.31 * t + 0.4)
        spin = TAU * float(ease_io((t - ts - 0.2) / 2.2)) if t > ts else 0.0
        tilt = 0.06 * np.sin(0.23 * t)
        punch = 0.07 * np.exp(-(t - ts) / 0.35) if t > ts else 0.0
        zoom = 0.86 + 0.12 * float(smooth((t - 0.5) / 11.0)) + punch + 0.012 * self.chant(t)
        amp = 0.006 * self.resonance(t) + (0.03 * np.exp(-(t - ts) / 0.22) if t > ts else 0.0)
        off = (amp * np.sin(t * 61.0), 0.015 * np.sin(0.7 * t) + amp * np.cos(t * 47.0))
        return View(sway + spin + self.look, tilt, zoom, off)

    # ------------------------------------------------------------------ step
    def step(self, dt):
        cfg = self.cfg
        dt = dt * cfg.time_scale
        self.t += dt
        t, med = self.t, self.med
        v = self.view(t)
        sa = self.sun_angle(t)

        if t >= self.awake_t and not self._woke:                          # the awakening
            self._woke = True
            c = v.project(*[np.array([q]) for q in (0.0, 0.0, 0.0)])[0][0]
            b = v.project(*[np.array([q]) for q in med.bindu_c])[0][0]
            self.rings.add(c, t, 1.5, 0.1, 3.2, 1.0, int(7000 * cfg.density), 0.95, M["bolt"])
            self.rings.add(c, t + 0.14, 1.3, 0.1, 2.4, 1.0, int(4000 * cfg.density), 0.6, M["glow"])
            self.rings.add(b, t, 0.8, 0.02, 0.7, 1.0, int(1600 * cfg.density), 0.8, M["core"])
            self.sparks.burst(b, 800, (0.4, 2.6), 0.5)
            self.sparks.burst(c, 600, (1.2, 3.0), 0.4)

        # resonance and chanting: rings of sound from the centre
        res = self.resonance(t)
        if res > 0 and int(t * 4) != self._chant:
            self._chant = int(t * 4)
            c = v.project(np.array([0.0]), np.array([0.0]), np.array([0.0]))[0][0]
            self.rings.add(c, t, 1.0, 0.25, 1.1 + 0.6 * res, 1.0, int(1500 * cfg.density), 0.22 + 0.25 * res, M["glow"])
        if t >= T_ALIVE:
            k = int((t - T_ALIVE) / cfg.chant)
            if k != self._chant:
                self._chant = k
                c = v.project(np.array([0.0]), np.array([0.0]), np.array([0.0]))[0][0]
                self.rings.add(c, t, 1.8, 0.3, 2.8, 1.0, int(3500 * cfg.density), 0.55, M["glow"])
                self.rings.add(c, t + 0.1, 1.4, 0.3, 1.9, 1.0, int(1800 * cfg.density), 0.35, M["bolt"])

        # embers rising off the flame tips
        self.sparks.step(dt)
        pw = self.power(t)
        self._ember += cfg.ember_rate * max(0.0, pw - 0.15) * dt
        n = int(self._ember)
        self._ember -= n
        if n and len(med.flame_tips):
            pick = med.flame_tips[self.rng.integers(0, len(med.flame_tips), n)]
            o = med.world_of(pick, sa, v)
            d = o / (np.linalg.norm(o, axis=1, keepdims=True) + 1e-6)
            vel = d * self.rng.uniform(0.08, 0.3, (n, 1)) + np.array([0, 0.18])
            self.sparks.emit(o, vel, life=(1.0, 2.4), grav=-0.05, jitter=0.04)

    # ---------------------------------------------------------------- render
    def _rays(self, t, v, sa, strength):
        if strength <= 0.01:
            return None
        k, s = self.ray_k, self.ray_s
        a = k / 36 * TAU + sa * 0.5 + self.ray_j * 0.012 * (0.4 + s)
        r = 0.95 + s ** 0.8 * 2.4
        pos, _ = v.project(r * np.cos(a), r * np.sin(a), np.full(len(a), -0.15))
        flick = 0.7 + 0.3 * np.sin(t * 2.0 + k * 1.7)
        al = strength * 0.4 * (1 - s) ** 1.4 * flick * np.where(k % 2 == 0, 1.0, 0.55)
        return pos, al.astype(_f), np.full(len(a), M["glow"], _f), np.ones(len(a), _f)

    def render(self):
        t, med = self.t, self.med
        v = self.view(t)
        sa = self.sun_angle(t)
        intro = float(smooth(t / 1.5))
        ts = self.awake_t
        flare = float(np.exp(-(t - ts) / 0.9)) if t >= ts else 0.0
        flare += 0.15 * self.power(t) * np.sin(t * 2.2) ** 2
        flash = 1.3 * np.exp(-(t - ts) / 0.12) if t >= ts else 0.0
        burst = float(np.exp(-(t - ts) / 0.6)) if t >= ts else 0.0
        chant = self.chant(t)
        pw = self.power(t)

        rays = (0.25 * float(smooth((t - 7.0) / 3.0)) + 0.9 * burst + 0.35 * float(smooth((t - ts) / 1.0)) * (t >= ts)) * (1 + 0.6 * chant)
        layers = [self.sky.dots(t, intro, min(1.0, pw)),
                  self.mandala.dots(-sa * 0.6, v, intro * (0.4 + 0.6 * float(smooth((t - 3.0) / 6.0)))),
                  med.points(t, v, sun_angle=sa, power=pw, flare=flare, pulse=chant + 0.4 * self.resonance(t) * abs(np.sin(t * 12)),
                             vibr=self.resonance(t) + 0.4 * chant, intro=intro, glow=0.6 * flash, burst=burst)]
        for extra in (self._rays(t, v, sa, rays), self.rings.dots(t)):
            if extra is not None:
                layers.append(extra)
        layers.append(self.sparks.dots())

        pos = np.vstack([l[0] for l in layers])
        al = np.concatenate([l[1] for l in layers])
        mt = np.concatenate([l[2] for l in layers])
        sz = np.concatenate([l[3] for l in layers])
        keep = al > 0.004
        self._count = int(keep.sum())
        return self.renderer.render(pos[keep], al[keep].astype(_f), mt[keep].astype(_f), sz[keep].astype(_f), flash=0.6 * flash)
