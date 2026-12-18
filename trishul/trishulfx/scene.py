"""Ties the trishul, lightning, rings, sparks and camera together (window and exporter share it)."""
import numpy as np

from .config import T_AWAKE, T_STRIKE
from .effects import Arcs, Rings, Sky, Sparks, bolt_dots, bolt_path, branched, sample_path
from .geometry import TAU, View, ease_io, smooth
from .palette import M
from .renderer import Renderer
from .trishul import FORK_Y, Trishul

_f = np.float32
RATTLE_HZ = 5.0


class Scene:
    def __init__(self, cfg):
        self.cfg = cfg
        self.renderer = Renderer(cfg)
        self.seed = cfg.seed
        self.look = 0.0
        self._build()

    def _build(self):
        cfg = self.cfg
        self.tri = Trishul(self.seed, cfg.density)
        self.rng = np.random.default_rng(self.seed + 7)
        self.sky = Sky(np.random.default_rng(self.seed + 3), cfg.density)
        self.arcs = Arcs(np.random.default_rng(self.seed + 5))
        self.rings = Rings(np.random.default_rng(self.seed + 9))
        self.sparks = Sparks(cfg.sparks, self.seed)
        self.t = 0.0
        self.strike_t = T_STRIKE
        self._struck = False
        self._bolt = None
        self._bolt_next = 0.0
        self._hit = -1
        self._ember = 0.0
        tri = self.tri
        self.anchors = np.stack(tri.model_of(tri.blade), 1)
        self.tip_pts = np.array([tri.tips[k] for k in ("c", "l", "r")])
        self.renderer.reset()
        self._count = 0

    # --------------------------------------------------------------- control
    def replay(self):
        self._build()

    def new_seed(self):
        self.seed += 1
        self._build()

    def strike(self):
        """Call lightning down now (once the trishul has formed)."""
        if self.t > 10.5:
            self.strike_t = self.t
            self._struck = False

    def seek(self, seconds):
        """Jump forward by simulating quickly (keeps everything consistent)."""
        steps = int(max(0, seconds) * 30)
        for _ in range(steps):
            self.step(1 / 30)

    @property
    def dots(self):
        return self._count

    # ------------------------------------------------------------- timeline
    def charge(self, t):
        return float(smooth((t - 11.0) / (self.strike_t - 11.0 + 1e-6))) if t < self.strike_t else 1.0

    def power(self, t):
        after = float(smooth((t - self.strike_t) / 0.6)) if t >= self.strike_t else 0.0
        return 0.25 * float(smooth((t - 9.0) / 2.0)) + 0.3 * self.charge(t) * (t < self.strike_t) + 0.75 * after

    def rattle(self, t):
        if t < T_AWAKE:
            return 0.0
        env = 0.55 + 0.45 * np.sin(t * 1.1) ** 2
        return float(smooth((t - T_AWAKE) / 0.6)) * env

    def view(self, t):
        ts = self.strike_t
        sway = 0.40 * np.sin(0.33 * t + 0.4)
        spin = TAU * float(ease_io((t - ts - 0.25) / 2.0)) if t > ts else 0.0
        yaw = sway + spin + self.look
        tilt = 0.05 + 0.03 * np.sin(0.21 * t)
        punch = 0.06 * np.exp(-(t - ts) / 0.35) if t > ts else 0.0
        zoom = 0.90 + 0.10 * float(smooth((t - 0.5) / 11.0)) + punch
        ch = self.charge(t) if t < ts else 0.0
        amp = 0.007 * ch + (0.035 * np.exp(-(t - ts) / 0.22) if t > ts else 0.0)
        off = (amp * np.sin(t * 61.0), 0.02 * np.sin(0.8 * t) + amp * np.cos(t * 47.0))
        return View(yaw, tilt, zoom, off)

    # ------------------------------------------------------------------ step
    def step(self, dt):
        cfg = self.cfg
        dt = dt * cfg.time_scale
        self.t += dt
        t, tri = self.t, self.tri
        v = self.view(t)

        # the strike: lightning, eye opens, shockwave, sparks
        if t >= self.strike_t and not self._struck:
            self._struck = True
            fork = v.project(*[np.array([q]) for q in (0.0, FORK_Y + 0.05, 0.0)])[0][0]
            tip = v.project(*[np.array([q]) for q in self.tip_pts[0]])[0][0]
            self.rings.add(fork, t, 1.4, 0.05, 2.6, 0.18, int(6000 * cfg.density), 0.95, M["bolt"])
            self.rings.add(fork, t + 0.12, 1.2, 0.05, 1.8, 0.18, int(3500 * cfg.density), 0.6, M["glow"])
            self.rings.add(tip, t, 0.7, 0.02, 0.6, 1.0, int(1500 * cfg.density), 0.7, M["core"])
            self.sparks.burst(tip, 700, (0.5, 2.8), 0.7)
            self.sparks.burst(fork, 400, (0.4, 2.0), 0.9)

        # crawling arcs over the prongs
        ch = self.charge(t)
        want = 0
        if t > 9.5:
            want = int(round(cfg.arcs * (0.25 * smooth((t - 9.5) / 1.5) + 0.75 * ch if t < self.strike_t
                                         else 0.35 + 0.65 * self.rattle(t))))
        self.arcs.step(t, self.anchors, self.tip_pts, want)

        # damaru: each knock sends out a ring of sound
        tw = self.rattle(t) * 0.38 * np.sin(TAU * RATTLE_HZ * t)
        k = int(t * RATTLE_HZ * 2)
        if k != self._hit and self.rattle(t) > 0.3:
            self._hit = k
            head = tri.damaru_heads(tw)[k % 2]
            c = v.project(*[np.array([q]) for q in head])[0][0]
            self.rings.add(c, t, 1.0, 0.02, 0.5, 1.0, int(420 * cfg.density), 0.30, M["glow"])
        self._twist = tw

        # blue embers rising off the blades once awake
        self.sparks.step(dt)
        pw = self.power(t)
        self._ember += cfg.ember_rate * max(0.0, pw - 0.2) * dt
        n = int(self._ember)
        self._ember -= n
        if n:
            pick = self.anchors[self.rng.integers(0, len(self.anchors), n)]
            o = v.project(pick[:, 0], pick[:, 1], pick[:, 2])[0]
            vel = np.stack([self.rng.normal(0, 0.06, n), self.rng.uniform(0.12, 0.4, n)], 1)
            self.sparks.emit(o, vel, life=(1.2, 2.6), grav=-0.04, jitter=0.03)

    # ---------------------------------------------------------------- render
    def _strike_dots(self, t, v):
        ts = self.strike_t
        if not (ts <= t < ts + 0.55):
            self._bolt = None
            return None
        if self._bolt is None or t >= self._bolt_next:
            tip = v.project(*[np.array([q]) for q in self.tip_pts[0]])[0][0]
            top = np.array([self.rng.uniform(-0.5, 0.5), 2.6])
            self._bolt = branched(top, tip, self.rng, 0.22, 7, 5, 0.35)
            self._bolt_next = t + 0.07
        f = (t - ts) / 0.55
        return bolt_dots(self._bolt, self.rng, 0.0045, 1.4 * (1 - f) ** 0.7)

    def _arc_dots(self, v):
        P, A, Mt, S = [], [], [], []
        for path in self.arcs.paths():
            p, _ = sample_path(path, 0.006, self.rng)
            g, _ = sample_path(path, 0.009, self.rng, 0.008)
            for q, al, m, s in ((p, 1.0, M["core"], 2.0), (g, 0.3, M["bolt"], 1.0)):
                w = v.project(q[:, 0], q[:, 1], q[:, 2])[0]
                P.append(w); A.append(np.full(len(w), al)); Mt.append(np.full(len(w), m)); S.append(np.full(len(w), s))
        if not P:
            return None
        return np.vstack(P), np.concatenate(A), np.concatenate(Mt), np.concatenate(S)

    def render(self):
        t, tri = self.t, self.tri
        v = self.view(t)
        intro = float(smooth(t / 1.5))
        ts = self.strike_t
        flare = float(np.exp(-(t - ts) / 0.9)) if t >= ts else 0.0
        flare += 0.12 * self.power(t) * np.sin(t * 2.2) ** 2
        flash = 1.3 * np.exp(-(t - ts) / 0.12) if t >= ts else 0.0
        tw = getattr(self, "_twist", 0.0)
        pw = self.power(t)

        layers = [self.sky.dots(t, intro, min(1.0, pw)),
                  tri.points(t, v, pw, flare, tw, intro, glow=0.6 * flash)]
        for extra in (self._arc_dots(v), self._strike_dots(t, v), self.rings.dots(t)):
            if extra is not None:
                layers.append(extra)
        layers.append(self.sparks.dots())

        pos = np.vstack([l[0] for l in layers])
        al = np.concatenate([l[1] for l in layers])
        mt = np.concatenate([l[2] for l in layers])
        sz = np.concatenate([l[3] for l in layers])
        keep = al > 0.004
        self._count = int(keep.sum())
        return self.renderer.render(pos[keep], al[keep].astype(_f), mt[keep].astype(_f), sz[keep].astype(_f),
                                    flash=0.6 * flash)
