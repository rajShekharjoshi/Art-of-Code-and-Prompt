"""The sea: backdrop (sky, moon, water depth), light shafts, the surface line with ripples,
and a particle pool for the spout, mist, splashes, drips and bubbles."""
import cv2
import numpy as np

from .palette import BACKDROPS, M

TAU = 2 * np.pi
_f = np.float32


class Backdrop:
    def __init__(self, R, cfg, rng):
        self.R, self.cfg = R, cfg
        W, H = R.W, R.H
        sky_top, sky_low, sea_top, abyss = (np.array(c, _f) for c in BACKDROPS[cfg.theme])
        y = np.arange(H, dtype=_f)[:, None]
        ys = R.cy - (cfg.surface - cfg.y_anchor) * R.S                # surface row in pixels
        self.ys = ys
        k_sky = np.clip(y / max(ys, 1), 0, 1) ** 1.6
        k_sea = np.clip((y - ys) / (H - ys), 0, 1) ** 0.7
        sky = sky_top + (sky_low - sky_top) * k_sky[..., None]
        sea = sea_top + (abyss - sea_top) * k_sea[..., None]
        img = np.where((y < ys)[..., None], sky, sea) * np.ones((1, W, 1), _f)
        # moon + halo
        mx, my = W * 0.78, ys * 0.30
        yy, xx = np.mgrid[0:H, 0:W].astype(_f)
        d = np.hypot(xx - mx, yy - my) / W
        img += (np.exp(-(d / 0.20) ** 2) * 30)[..., None] * np.array([0.8, 0.9, 1.0], _f)
        img += (np.clip(1 - d / 0.045, 0, 1) ** 0.3 * 210)[..., None] * np.array([0.95, 0.97, 1.0], _f)
        self.moon_x = (mx - R.cx) / R.S
        self.base = np.clip(img, 0, 255)
        # light shafts: precomputed stripe field at low resolution
        h8, w8 = H // 8, W // 8
        self.ys8 = ys / 8
        self.yy8, self.xx8 = np.mgrid[0:h8, 0:w8].astype(_f)
        self.ray_ph = rng.uniform(0, TAU, 6)
        self.ray_f = rng.uniform(0.02, 0.06, 6)

    def frame(self, t):
        """Backdrop with gently moving light shafts under the surface (uint8)."""
        yy, xx = self.yy8, self.xx8
        depth = yy - self.ys8
        under = depth > 0
        slant = xx + depth * 0.35
        rays = np.zeros_like(xx)
        for ph, fr in zip(self.ray_ph, self.ray_f):
            rays += np.clip(np.sin(slant * fr * 3 + ph + 0.25 * t * (1 + fr * 10)), 0, 1) ** 6
        rays *= under * np.exp(-np.maximum(depth, 0) / (yy.shape[0] * 0.35)) * 14
        img = self.base + cv2.resize(rays, (self.R.W, self.R.H))[..., None] * np.array([0.5, 0.85, 1.0], _f)
        return np.clip(img, 0, 255).astype(np.uint8)


class Surface:
    """The waterline as a band of dots; splashes leave rings that spread and fade."""

    def __init__(self, cfg, rng, density=1.0):
        self.cfg = cfg
        n = int(5200 * density)
        self.x = rng.uniform(-1.15, 1.15, n)
        self.off = np.abs(rng.normal(0, 1, n))                        # 0 = right on the line
        self.al = rng.uniform(0.25, 0.75, n)
        self.size = rng.choice(np.array([1.0, 2.0]), n, p=[0.7, 0.3])
        self.ph = rng.uniform(0, TAU, n)
        self.rings = []                                                # (x0, t0, amplitude)

    def ring(self, x0, t0, amp):
        if not self.rings or abs(self.rings[-1][0] - x0) > 0.08 or t0 - self.rings[-1][1] > 0.4:
            self.rings.append((x0, t0, amp))

    def height(self, x, t):
        y = (self.cfg.surface + 0.010 * np.sin(4.0 * x - 1.3 * t) + 0.007 * np.sin(9.0 * x + 2.1 * t)
             + 0.004 * np.sin(17 * x - 3.1 * t))
        for x0, t0, amp in self.rings:
            dt = t - t0
            if dt <= 0 or dt > 6:
                continue
            d = np.abs(x - x0)
            front = d < 0.35 * dt + 0.05
            y = y + front * amp * np.exp(-dt * 0.8) * np.exp(-d * 1.3) * np.sin(16 * d - 7 * dt)
        return y

    def points(self, t, moon_x):
        y = self.height(self.x, t)
        pos = np.stack([self.x, y - self.off * 0.012], 1)
        glint = np.exp(-((self.x - moon_x) / 0.12) ** 2)              # moon path on the water
        tw = 0.6 + 0.4 * np.sin(3 * t + self.ph)
        al = self.al * np.exp(-self.off * 0.8) * (0.6 + 1.2 * glint * tw)
        mat = np.full(len(self.x), M["glow"]) + 0.12 * glint
        return pos, al, mat, self.size


class Particles:
    """Free dots with velocity, gravity, drag, growth and a lifetime."""

    def __init__(self):
        self.pos = np.zeros((0, 2)); self.vel = np.zeros((0, 2)); self.age = np.zeros(0)
        self.life = np.zeros(0); self.a0 = np.zeros(0); self.mat = np.zeros(0)
        self.size = np.zeros(0); self.grav = np.zeros(0); self.drag = np.zeros(0)
        self.kind = np.zeros(0, int)                                   # 0 spray, 1 mist, 2 bubble

    def add(self, pos, vel, life, alpha, mat, size, grav, drag, kind=0):
        n = len(pos)
        if n == 0:
            return
        bc = lambda v, dt=float: np.broadcast_to(np.asarray(v, dt), (n,)).copy()
        self.pos = np.vstack([self.pos, pos]); self.vel = np.vstack([self.vel, vel])
        self.age = np.concatenate([self.age, np.zeros(n)]); self.life = np.concatenate([self.life, bc(life)])
        self.a0 = np.concatenate([self.a0, bc(alpha)]); self.mat = np.concatenate([self.mat, bc(mat)])
        self.size = np.concatenate([self.size, bc(size)]); self.grav = np.concatenate([self.grav, bc(grav)])
        self.drag = np.concatenate([self.drag, bc(drag)]); self.kind = np.concatenate([self.kind, bc(kind, int)])

    def step(self, dt, t, surface, on_pop=None):
        if not len(self.age):
            return
        self.age += dt
        self.vel[:, 1] -= self.grav * dt
        self.vel *= (1 - self.drag * dt)[:, None]
        bub = self.kind == 2                                           # bubbles wobble as they rise
        self.vel[bub, 0] += np.sin(self.age[bub] * 7 + self.pos[bub, 1] * 20) * 0.25 * dt
        self.pos += self.vel * dt
        mist = self.kind == 1
        self.vel[mist, 0] += 0.04 * dt                                 # a light breeze carries the mist
        # spray that falls back into the sea, and bubbles reaching the top, end there
        sy = surface.height(self.pos[:, 0], t)
        ended = ((self.kind == 0) & (self.vel[:, 1] < 0) & (self.pos[:, 1] < sy - 0.005)) | (bub & (self.pos[:, 1] > sy))
        popped = self.pos[ended & bub].copy()
        self.age[ended] = self.life[ended] + 1
        alive = self.age < self.life
        if (~alive).sum() > 1500 or not alive.any():
            for k in ("pos", "vel", "age", "life", "a0", "mat", "size", "grav", "drag", "kind"):
                setattr(self, k, getattr(self, k)[alive])
        if len(popped) and on_pop is not None:                        # bubbles burst into a little spray
            on_pop(popped)

    def points(self):
        if not len(self.age):
            return np.zeros((0, 2)), np.zeros(0), np.zeros(0), np.zeros(0)
        f = np.clip(self.age / self.life, 0, 1)
        a = self.a0 * np.where(self.kind == 1, np.sin(np.pi * np.sqrt(f)), (1 - f) ** 1.2) * (self.age < self.life)
        return self.pos, a, self.mat, self.size


class Ambient:
    """Stars above the water, marine snow drifting below it."""

    def __init__(self, cfg, rng, density=1.0):
        n = int(700 * density)
        self.star = np.stack([rng.uniform(-1.1, 1.1, n), rng.uniform(cfg.surface + 0.06, 1.85, n)], 1)
        self.star_al = rng.uniform(0.05, 0.45, n) ** 1.5
        self.star_tw = rng.uniform(0, TAU, n)
        m = int(1800 * density)
        self.snow = np.stack([rng.uniform(-1.1, 1.1, m), rng.uniform(-1.85, cfg.surface - 0.03, m)], 1)
        self.snow_v = rng.uniform(0.004, 0.02, m)
        self.snow_al = rng.uniform(0.04, 0.3, m)
        self.top = cfg.surface

    def points(self, t):
        sa = self.star_al * (0.6 + 0.4 * np.sin(1.5 * t + self.star_tw))
        snow = self.snow.copy()
        snow[:, 1] = (snow[:, 1] - self.snow_v * t + 1.85) % (self.top - 0.03 + 1.85) - 1.85
        snow[:, 0] += 0.01 * np.sin(0.5 * t + self.snow_v * 300)
        depth = np.clip((self.top - snow[:, 1]) / 2.4, 0, 1)
        pos = np.vstack([self.star, snow])
        al = np.concatenate([sa, self.snow_al * (1 - 0.6 * depth)])
        mat = np.concatenate([np.full(len(sa), M["white"]), np.full(len(snow), M["light"])])
        size = np.concatenate([np.where(self.star_al > 0.3, 2.0, 1.0), np.ones(len(snow))])
        return pos, al, mat, size
