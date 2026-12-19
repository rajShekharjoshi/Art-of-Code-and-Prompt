"""Energy effects: lightning (midpoint displacement), shock rings, sound rings, sparks, sky."""
import numpy as np

from .geometry import TAU
from .palette import M

_f = np.float32


# ------------------------------------------------------------------ lightning
def bolt_path(p0, p1, rng, rough=0.25, depth=6):
    """Jagged polyline between p0 and p1 (2D or 3D) by recursive midpoint displacement."""
    pts = np.array([p0, p1], float)
    dim = pts.shape[1]
    amp = rough * np.linalg.norm(pts[1] - pts[0])
    for _ in range(depth):
        mid = (pts[:-1] + pts[1:]) / 2
        seg = pts[1:] - pts[:-1]
        if dim == 2:
            perp = np.stack([-seg[:, 1], seg[:, 0]], 1)
            perp /= np.linalg.norm(perp, axis=1, keepdims=True) + 1e-9
            mid += perp * rng.normal(0, amp, (len(mid), 1))
        else:
            mid += rng.normal(0, amp, mid.shape)
        out = np.empty((len(pts) + len(mid), dim))
        out[0::2], out[1::2] = pts, mid
        pts, amp = out, amp * 0.52
    return pts


def sample_path(pts, spacing, rng, width=0.0):
    seg = np.diff(pts, axis=0)
    L = np.linalg.norm(seg, axis=1)
    cum = np.concatenate([[0], np.cumsum(L)])
    k = max(2, int(cum[-1] / spacing))
    s = np.sort(rng.random(k)) * cum[-1]
    i = np.clip(np.searchsorted(cum, s) - 1, 0, len(seg) - 1)
    f = ((s - cum[i]) / np.maximum(L[i], 1e-9))[:, None]
    p = pts[i] + seg[i] * f
    if width:
        p = p + rng.normal(0, width, p.shape)
    return p, s / cum[-1]


def branched(p0, p1, rng, rough=0.26, depth=7, branches=4, blen=0.35):
    """Main bolt plus forks that split off and die out."""
    main = bolt_path(p0, p1, rng, rough, depth)
    paths = [(main, 1.0)]
    for _ in range(branches):
        j = rng.integers(len(main) // 6, len(main) * 3 // 4)
        a = main[j]
        d = main[min(j + 8, len(main) - 1)] - a
        d = d / (np.linalg.norm(d) + 1e-9)
        ang = rng.choice([-1, 1]) * rng.uniform(0.4, 0.9)
        c, s = np.cos(ang), np.sin(ang)
        d = np.array([d[0] * c - d[1] * s, d[0] * s + d[1] * c])
        L = np.linalg.norm(p1 - p0) * blen * rng.uniform(0.5, 1.0)
        paths.append((bolt_path(a, a + d * L, rng, rough, depth - 2), 0.5))
    return paths


def bolt_dots(paths, rng, spacing=0.005, bright=1.0):
    """Turn bolt polylines into dots: a hot white core and a blue glow round it."""
    P, A, Mt, S = [], [], [], []
    for path, w in paths:
        p, u = sample_path(path, spacing / max(w, 0.3), rng)
        fade = w * (1 - 0.35 * u)
        P.append(p); A.append(1.1 * fade * bright); Mt.append(np.full(len(p), M["core"])); S.append(np.full(len(p), 2.0))
        g, u2 = sample_path(path, spacing * 1.6, rng, 0.012 * w + 0.004)
        P.append(g); A.append(0.35 * w * bright * (1 - 0.35 * u2)); Mt.append(np.full(len(g), M["bolt"])); S.append(np.full(len(g), 1.0))
    return np.vstack(P), np.concatenate(A), np.concatenate(Mt), np.concatenate(S)


class Arcs:
    """Short-lived arcs that crawl over the prongs (model space, so they turn with the trishul)."""

    def __init__(self, rng):
        self.rng = rng
        self.items = []          # dicts: a, b, born, life, path, next

    def step(self, t, anchors, tips, want):
        r = self.rng
        self.items = [a for a in self.items if t - a["born"] < a["life"]]
        while len(self.items) < want:
            a = anchors[r.integers(len(anchors))]
            if r.random() < 0.45:                                       # jump to a tip or across the gap
                b = tips[r.integers(len(tips))] + r.normal(0, 0.03, 3)
            else:                                                       # discharge into the air
                out = np.array([np.sign(a[0] + 1e-6) * r.uniform(0.05, 0.25), r.uniform(0.0, 0.25), r.normal(0, 0.05)])
                b = a + out
            self.items.append(dict(a=a, b=b, born=t, life=r.uniform(0.12, 0.35), next=-1))
        for it in self.items:
            if t >= it["next"]:                                          # re-jag for a flicker
                it["path"] = bolt_path(it["a"], it["b"], r, 0.22, 5)
                it["next"] = t + 0.05

    def paths(self):
        return [it["path"] for it in self.items]


# -------------------------------------------------------------------- rings
def ring_dots(centre, radius, k, rng, squash=0.22, width=0.01):
    a = rng.uniform(0, TAU, k)
    rr = radius + rng.normal(0, width, k)
    return np.stack([centre[0] + rr * np.cos(a), centre[1] + rr * np.sin(a) * squash], 1)


class Rings:
    """Expanding rings in world space: the shockwave of the strike and the damaru's sound waves."""

    def __init__(self, rng):
        self.rng = rng
        self.items = []          # (centre, born, life, r0, r1, squash, k, alpha, mat)

    def add(self, centre, born, life, r0, r1, squash, k, alpha, mat):
        self.items.append((np.asarray(centre, float), born, life, r0, r1, squash, k, alpha, mat))

    def dots(self, t):
        self.items = [i for i in self.items if t - i[1] < i[2]]
        P, A, Mt, S = [], [], [], []
        for c, born, life, r0, r1, sq, k, al, mat in self.items:
            f = np.clip((t - born) / life, 0, 1)
            if t < born:
                continue
            e = 1 - (1 - f) ** 2.4
            p = ring_dots(c, r0 + (r1 - r0) * e, k, self.rng, sq, 0.006 + 0.03 * f)
            P.append(p); A.append(np.full(k, al * (1 - f) ** 1.6)); Mt.append(np.full(k, mat)); S.append(np.full(k, 2.0))
        if not P:
            return None
        return np.vstack(P), np.concatenate(A), np.concatenate(Mt), np.concatenate(S)


# ------------------------------------------------------------------- sparks
class Sparks:
    """Spark pool: bursts at the strike and blue motes rising off the blades."""

    def __init__(self, n, seed=3):
        self.rng = np.random.default_rng(seed + 1000)
        self.n = n
        self.pos = np.zeros((n, 2), _f)
        self.vel = np.zeros((n, 2), _f)
        self.age = np.full(n, 99.0, _f)
        self.life = np.ones(n, _f)
        self.grav = np.zeros(n, _f)

    def _free(self, k):
        return np.flatnonzero(self.age >= self.life)[:k]

    def emit(self, origins, vels, life=(0.6, 1.4), grav=0.0, jitter=0.05):
        ids = self._free(len(origins))
        n = len(ids)
        if n == 0:
            return
        r = self.rng
        self.pos[ids] = origins[:n] + r.normal(0, 0.004, (n, 2))
        self.vel[ids] = vels[:n] * r.uniform(0.7, 1.3, (n, 1)) + r.normal(0, jitter, (n, 2))
        self.life[ids] = r.uniform(*life, n)
        self.grav[ids] = grav
        self.age[ids] = 0.0

    def burst(self, centre, count=600, speed=(0.6, 2.6), grav=0.6):
        ids = self._free(count)
        r, k = self.rng, len(ids)
        a = r.uniform(0, TAU, k)
        sp = r.uniform(*speed, k) ** 1.0
        self.pos[ids] = np.asarray(centre) + r.normal(0, 0.02, (k, 2))
        self.vel[ids] = np.stack([np.cos(a) * sp, np.sin(a) * sp * 0.8], 1)
        self.life[ids] = r.uniform(0.8, 2.2, k)
        self.grav[ids] = grav
        self.age[ids] = 0.0

    def step(self, dt):
        self.age += dt
        self.vel[:, 1] -= self.grav * dt
        self.vel *= 1 - 0.9 * dt
        self.pos += self.vel * dt

    def dots(self):
        alive = self.age < self.life
        frac = np.clip(self.age / self.life, 0, 1)
        a = (1 - frac) ** 1.3 * 1.2 * alive
        mat = M["glow"] + (M["core"] - M["glow"]) * (1 - frac) ** 2
        size = np.where(((self.age * 7.0 + self.pos[:, 0] * 9.0) % 1.0) < 0.4, 4.0, 2.0)
        return self.pos, a.astype(_f), mat.astype(_f), size.astype(_f)


# --------------------------------------------------------------------- sky
class Sky:
    """Faint stars and slow drifting ash in the background."""

    def __init__(self, rng, density=1.0):
        ns = int(800 * density)
        self.star = np.stack([rng.uniform(-1.4, 1.4, ns), rng.uniform(-2.4, 2.4, ns)], 1)
        self.sa = rng.uniform(0.05, 0.4, ns)
        self.stw = rng.uniform(0, TAU, ns)
        self.ss = rng.choice([1.0, 2.0, 4.0], ns, p=[0.86, 0.12, 0.02])
        na = int(1400 * density)
        self.ash = np.stack([rng.uniform(-1.4, 1.4, na), rng.uniform(-2.4, 2.4, na)], 1)
        self.av = rng.uniform(0.02, 0.08, na)
        self.aph = rng.uniform(0, TAU, na)

    def dots(self, t, intro, awake):
        sa = self.sa * intro * (0.6 + 0.4 * np.sin(t * 1.7 + self.stw))
        ay = (self.ash[:, 1] + self.av * t + 2.4) % 4.8 - 2.4
        ax = self.ash[:, 0] + 0.03 * np.sin(t * 0.5 + self.aph)
        ash = np.stack([ax, ay], 1)
        aa = np.full(len(ash), 0.07 * intro)
        am = np.full(len(ash), M["ash"] + (M["glow"] - M["ash"]) * 0.6 * awake)
        return (np.vstack([self.star, ash]), np.concatenate([sa, aa]).astype(_f),
                np.concatenate([np.full(len(sa), M["star"]), am]).astype(_f),
                np.concatenate([self.ss, np.ones(len(ash))]).astype(_f))
