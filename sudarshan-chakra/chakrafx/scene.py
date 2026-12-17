"""Ties chakra + sparks + camera + timeline together (window and exporter share it)."""
import numpy as np

from .chakra import Chakra, smooth
from .renderer import Renderer
from .sparks import Sparks
from .timeline import Timeline


class Scene:
    def __init__(self, cfg):
        self.cfg = cfg
        self.renderer = Renderer(cfg)
        self.seed = cfg.seed
        self.auto_orbit = True
        self.yaw = 0.0
        self.tilt = 0.30
        self._build()

    def _build(self):
        cfg = self.cfg
        self.chakra = Chakra(self.seed, cfg.density, cfg.spokes, cfg.teeth)
        self.sparks = Sparks(cfg.sparks, self.seed)
        self.timeline = Timeline(cfg.time_scale, cfg.loop, cfg.hold_seconds)
        self.t = 0.0
        self.psi = 0.0                   # spin angle
        self.omega = 0.0                 # spin speed (rad/s)
        self._spark_acc = self._ember_acc = 0.0
        self._climaxed = False
        self.renderer.reset()

    # --------------------------------------------------------------- control
    def replay(self):
        self._build()

    def new_chakra(self):
        self.seed += 1
        self._build()

    def toggle_loop(self):
        self.timeline.loop = not self.timeline.loop
        self.cfg.loop = self.timeline.loop

    def speed(self, factor):
        self.timeline.ts = float(np.clip(self.timeline.ts * factor, 0.25, 12.0))

    def seek(self, seconds):
        self.timeline.seek(seconds)

    def burst(self):
        self.chakra.pop()
        self.sparks.burst((0.0, 0.0))

    @property
    def formed(self):
        return self.timeline.percent

    @property
    def dots(self):
        return getattr(self, "_count", 0)

    # ------------------------------------------------------------------ step
    def step(self, dt, look=None):
        """look = (nx, ny) in [-1, 1] from the pointer, or None for the auto orbit."""
        cfg = self.cfg
        self.t += dt
        self.timeline.step(dt)
        g = self.timeline.g

        # spin: barely turning while it forms, roaring once the blades are out
        target = cfg.max_spin * float(smooth((g - 0.25) / 0.65)) ** 1.3 + 0.12 * float(smooth(g / 0.1))
        self.omega += (target - self.omega) * (1 - np.exp(-3.0 * dt))
        self.psi += self.omega * dt

        # camera
        if look is not None:
            ty, tt = look[0] * 0.8, 0.30 + look[1] * 0.5
        elif self.auto_orbit:
            ty, tt = 0.22 * np.sin(0.31 * self.t), 0.30 + 0.12 * np.sin(0.23 * self.t + 1.0)
        else:
            ty, tt = 0.0, 0.30
        k = 1 - np.exp(-4.0 * dt)
        self.yaw += (ty - self.yaw) * k
        self.tilt += (tt - self.tilt) * k

        self.chakra.step_kick(dt)
        self.sparks.step(dt)
        self._emit(dt, g)

        # climax: the moment it is complete, it flares
        if g > 0.985 and not self._climaxed:
            self._climaxed = True
            self.chakra.pop(3.0)
            self.sparks.burst((0.0, 0.0), 360, (0.8, 2.6))
        elif g < 0.5:
            self._climaxed = False

    def _emit(self, dt, g):
        cfg, ch, r = self.cfg, self.chakra, self.sparks.rng
        spin = self.omega / max(cfg.max_spin, 1e-6)
        self._spark_acc += cfg.spark_rate * spin ** 2 * dt
        n = int(self._spark_acc)
        self._spark_acc -= n
        if n and len(ch.emit_pos):
            pick = r.choice(len(ch.emit_pos), min(n, len(ch.emit_pos)), replace=False)
            o = ch.emit_pos[pick]
            out = o / np.maximum(np.hypot(o[:, 0], o[:, 1]), 1e-6)[:, None]
            self.sparks.emit(o, ch.emit_vel[pick] * 0.9 + out * 0.25)

        self._ember_acc += cfg.ember_rate * float(smooth((g - 0.75) / 0.2)) * dt
        n = int(self._ember_acc)
        self._ember_acc -= n
        if n and len(ch.flame_pos):
            pick = r.choice(len(ch.flame_pos), min(n, len(ch.flame_pos)), replace=False)
            v = np.stack([r.normal(0, 0.05, len(pick)), r.uniform(0.15, 0.4, len(pick))], 1)
            self.sparks.emit(ch.flame_pos[pick], v, life=(1.5, 3.0), grav=-0.05, jitter=0.03)

    def render(self):
        intro = min(1.0, self.t / 1.2)
        p1, a1, m1, s1 = self.chakra.points(self.t, self.timeline.g, self.psi, self.omega,
                                            self.yaw, self.tilt, intro)
        p2, a2, m2, s2 = self.sparks.points()
        self._count = len(a1) + len(a2)
        return self.renderer.render(np.vstack([p1, p2]), np.concatenate([a1, a2]),
                                    np.concatenate([m1, m2]), np.concatenate([s1, s2]))
