"""Maple leaves (that can be cut in two), a free-particle pool (debris, ink, embers)."""
import numpy as np

from . import palette as P

TAU = 2 * np.pi


def maple_template(rng, n=110):
    """Dots inside a five-lobed maple leaf of radius ~1, plus a stem."""
    pts = []
    while sum(len(p) for p in pts) < n:
        q = rng.uniform(-1, 1, (n * 3, 2))
        th = np.arctan2(q[:, 1], q[:, 0]) - np.pi / 2
        r = 0.45 + 0.55 * (0.5 + 0.5 * np.cos(5 * th)) ** 1.6
        r *= np.where(np.abs(np.sin(th / 2)) > 0.92, 0.55, 1.0)               # notch at the stem
        pts.append(q[np.hypot(q[:, 0], q[:, 1]) < r])
    pts = np.vstack(pts)[:n]
    stem = np.stack([rng.normal(0, 0.02, 12), -rng.uniform(0.1, 0.6, 12)], 1)
    return np.vstack([pts, stem])


class Particles:
    """Free dots: hold still for `hold` seconds, then drift and fade out by `life`."""

    def __init__(self):
        self.pos = np.zeros((0, 2)); self.vel = np.zeros((0, 2)); self.age = np.zeros(0)
        self.hold = np.zeros(0); self.life = np.zeros(0); self.a0 = np.zeros(0)
        self.col = np.zeros((0, 3)); self.size = np.zeros(0); self.grav = np.zeros(0); self.drag = np.zeros(0)

    def add(self, pos, vel, col, alpha, life, hold=0.0, size=1.0, grav=0.0, drag=0.8):
        n = len(pos)
        if n == 0:
            return
        bc = lambda v: np.broadcast_to(np.asarray(v, float), (n,)).copy()
        self.pos = np.vstack([self.pos, pos]); self.vel = np.vstack([self.vel, vel])
        self.age = np.concatenate([self.age, np.zeros(n)]); self.hold = np.concatenate([self.hold, bc(hold)])
        self.life = np.concatenate([self.life, bc(life)]); self.a0 = np.concatenate([self.a0, bc(alpha)])
        self.col = np.vstack([self.col, np.broadcast_to(np.asarray(col, float), (n, 3))])
        self.size = np.concatenate([self.size, bc(size)]); self.grav = np.concatenate([self.grav, bc(grav)])
        self.drag = np.concatenate([self.drag, bc(drag)])

    def step(self, dt, wind=(-0.12, 0.0)):
        if not len(self.age):
            return
        self.age += dt
        moving = self.age > self.hold
        self.vel[moving, 1] -= self.grav[moving] * dt
        self.vel[moving] += np.asarray(wind) * dt * 0.6
        self.vel[moving] *= (1 - self.drag[moving] * dt)[:, None]
        self.pos[moving] += self.vel[moving] * dt
        alive = self.age < self.life
        if (~alive).sum() > 2000 or (not alive.any()):
            for k in ("pos", "vel", "age", "hold", "life", "a0", "col", "size", "grav", "drag"):
                setattr(self, k, getattr(self, k)[alive])

    def points(self):
        if not len(self.age):
            return np.zeros((0, 2)), np.zeros(0), np.zeros((0, 3)), np.zeros(0)
        f = np.clip((self.age - self.hold) / np.maximum(self.life - self.hold, 1e-6), 0, 1)
        a = self.a0 * (1 - f) ** 1.3 * (self.age < self.life)
        return self.pos, a, self.col, self.size


class Leaves:
    def __init__(self, rng, count, heroes=()):
        """heroes = [(target_xy, t_cross), ...]: leaves steered to meet the blade."""
        self.rng = rng
        self.tpl = maple_template(rng)
        n = count
        self.pos = np.stack([rng.uniform(-1.2, 1.3, n), rng.uniform(-1.6, 1.9, n)], 1)
        self.vel = np.stack([-rng.uniform(0.07, 0.17, n), -rng.uniform(0.05, 0.13, n)], 1)
        self.ang = rng.uniform(0, TAU, n); self.spin = rng.normal(0, 1.2, n)
        self.flip = rng.uniform(0, TAU, n); self.flip_w = rng.uniform(1.0, 3.0, n)
        self.size = rng.uniform(0.022, 0.045, n)
        self.near = rng.random(n) < 0.45                              # in front of the figure
        self.size[self.near] *= 1.5
        self.sway_ph = rng.uniform(0, TAU, n); self.sway_w = rng.uniform(0.8, 1.6, n)
        self.col = np.array([P.MAPLE[i] for i in rng.integers(0, len(P.MAPLE), n)], float)
        dark = rng.random(n) < 0.12                                   # a few dry dark leaves
        self.col[dark] = (64, 58, 54)
        self.gone = np.zeros(n)                                       # seconds until a cut leaf respawns
        self.t0 = 0.0
        for i, (target, tc) in enumerate(heroes[:n]):                 # steer heroes onto the cut
            self.vel[i] = (-0.05 - 0.02 * i, -0.06)
            self.size[i] = 0.042
            self.near[i] = True
            self.col[i] = P.MAPLE[i % 3]
            self.pos[i] = np.asarray(target) - self.vel[i] * tc - self._sway(i, tc)
        self.hero = np.zeros(n, bool); self.hero[:len(heroes)] = True

    def _sway(self, i, t):
        return np.array([0.035 * np.sin(self.sway_w[i] * t + self.sway_ph[i]),
                         0.012 * np.sin(2 * self.sway_w[i] * t + self.sway_ph[i])])

    def where(self, t):
        sx = 0.035 * np.sin(self.sway_w * t + self.sway_ph)
        sy = 0.012 * np.sin(2 * self.sway_w * t + self.sway_ph)
        return self.pos + np.stack([sx, sy], 1)

    def step(self, dt, t):
        self.pos += self.vel * dt
        self.ang += self.spin * dt
        self.flip += self.flip_w * dt
        self.gone = np.maximum(self.gone - dt, 0)
        out = (self.pos[:, 0] < -1.35) | (self.pos[:, 1] < -1.95)
        out &= ~self.hero | (t > 12)
        if out.any():                                                 # re-enter from the right / top
            k = int(out.sum())
            r = self.rng
            top = r.random(k) < 0.5
            self.pos[out] = np.stack([np.where(top, r.uniform(-0.6, 1.2, k), 1.3),
                                      np.where(top, 1.95, r.uniform(-1.0, 1.8, k))], 1)

    def dots(self, t, which):
        """Dots of the near (which=True) or far leaves."""
        sel = np.flatnonzero((self.near == which) & (self.gone <= 0))
        if not len(sel):
            return np.zeros((0, 2)), np.zeros(0), np.zeros((0, 3)), np.zeros(0)
        tp = self.tpl
        c, s = np.cos(self.ang[sel]), np.sin(self.ang[sel])
        fx = np.cos(self.flip[sel])                                   # tumbling: squash across
        lx = tp[None, :, 0] * fx[:, None]
        ly = tp[None, :, 1]
        x = (lx * c[:, None] - ly * s[:, None]) * self.size[sel, None]
        y = (lx * s[:, None] + ly * c[:, None]) * self.size[sel, None]
        cen = self.where(t)[sel]
        pos = np.stack([x + cen[:, :1], y + cen[:, 1:]], 2).reshape(-1, 2)
        m = tp.shape[0]
        shade = (0.75 + 0.25 * np.abs(fx))[:, None]
        col = np.repeat(self.col[sel] * shade, m, axis=0)
        al = np.full(len(pos), 0.75)
        size = np.where(np.arange(len(pos)) % 5 == 0, 2.0, 1.0)
        return pos, al, col, size

    def cut(self, i, t, normal, push, particles):
        """Split leaf i along the blade line: two halves fly apart, then crumble into dust."""
        pos, _, col, _ = self._single(i, t)
        side = np.sign((pos - self.where(t)[i]) @ normal + 1e-9)
        n = len(pos)
        r = self.rng
        vel = side[:, None] * normal * r.uniform(0.18, 0.32) + push * 0.45 + r.normal(0, 0.02, (n, 2))
        particles.add(pos, vel, col, 0.85, life=r.uniform(1.6, 2.6, n), hold=0.0,
                      size=np.where(r.random(n) < 0.3, 2.0, 1.0), grav=0.05, drag=0.9)
        # sparks of orange dust from the cut line
        k = 18
        particles.add(np.repeat(self.where(t)[i][None], k, 0), r.normal(0, 0.35, (k, 2)) + push * 0.3,
                      P.EMBER, 1.0, life=r.uniform(0.5, 1.1, k), size=2.0, drag=2.0)
        self.gone[i] = 3.0 if not self.hero[i] else 1e9

    def _single(self, i, t):
        near = self.near.copy()
        gone = self.gone.copy()
        self.near[:] = False; self.near[i] = True; self.gone[:] = 1; self.gone[i] = 0
        out = self.dots(t, True)
        self.near[:] = near; self.gone[:] = gone
        return out
