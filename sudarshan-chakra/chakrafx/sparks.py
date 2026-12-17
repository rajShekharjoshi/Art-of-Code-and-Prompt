"""Grinder sparks flung off the blades, rising embers, and click / climax bursts."""
import numpy as np

from .palette import M

_f = np.float32
TAU = 2 * np.pi


class Sparks:
    def __init__(self, n, seed=3):
        self.rng = np.random.default_rng(seed + 1000)
        self.n = n
        self.pos = np.zeros((n, 2), _f)
        self.vel = np.zeros((n, 2), _f)
        self.age = np.full(n, 99.0, _f)
        self.life = np.ones(n, _f)
        self.grav = np.zeros(n, _f)                 # + falls (sparks), - rises (embers)

    def _free(self, k):
        return np.flatnonzero(self.age >= self.life)[:k]

    def emit(self, origins, vels, life=(0.5, 1.2), grav=1.1, jitter=0.12):
        """Particles born at `origins` with velocity `vels` (+ a little randomness)."""
        ids = self._free(len(origins))
        n = len(ids)
        if n == 0:
            return
        r = self.rng
        self.pos[ids] = origins[:n] + r.normal(0, 0.005, (n, 2))
        self.vel[ids] = vels[:n] * r.uniform(0.7, 1.3, (n, 1)) + r.normal(0, jitter, (n, 2))
        self.life[ids] = r.uniform(*life, n)
        self.grav[ids] = grav
        self.age[ids] = 0.0

    def burst(self, centre, count=260, speed=(0.6, 2.2)):
        ids = self.rng.choice(self.n, min(count, self.n), replace=False)
        r, k = self.rng, len(ids)
        a = r.uniform(0, TAU, k)
        sp = r.uniform(*speed, k)
        self.pos[ids] = np.asarray(centre) + r.normal(0, 0.05, (k, 2))
        self.vel[ids] = np.stack([np.cos(a) * sp, np.sin(a) * sp], 1)
        self.life[ids] = r.uniform(1.0, 2.5, k)
        self.grav[ids] = 0.35
        self.age[ids] = 0.0

    def step(self, dt):
        self.age += dt
        self.vel[:, 1] -= self.grav * dt
        self.vel *= 1 - 0.6 * dt
        self.pos += self.vel * dt

    def points(self):
        frac = np.clip(self.age / self.life, 0, 1)
        alive = self.age < self.life
        a = (1 - frac) ** 1.2 * 1.4 * alive                                    # bright at birth, cools down
        mat = M["flame"] + (M["core"] - M["flame"]) * (1 - frac)              # white-hot -> orange
        size = np.where(((self.age * 6.0 + self.pos[:, 0] * 7.0) % 1.0) < 0.5, 4.0, 3.0)   # twinkle
        return self.pos, a.astype(_f), mat.astype(_f), size.astype(_f)
