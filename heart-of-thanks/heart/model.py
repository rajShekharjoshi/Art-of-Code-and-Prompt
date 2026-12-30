"""An anatomical human heart (anterior view) whose surface is written in 'thank you'.

Chambers are ellipsoids joined as a union surface (left and right ventricles, both atria and their
auricles). Great vessels are tubes swept along curves: the aortic arch with its three branches, the
pulmonary trunk splitting left and right, the superior and inferior venae cavae and four pulmonary veins.
Coronary arteries are traced over the surface in the grooves between the chambers.

Each surface sample can carry a word: it knows its part, position, normal, text direction, the centre
line it belongs to (for vessels) and its build time. The beat is a deformation field: atria squeeze first,
then the ventricles contract toward their long axis while the arteries swell."""
import numpy as np

T_BUILD = 1.0


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def rot(ax, ay, az):
    cx, sx, cy, sy, cz, sz = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay), np.cos(az), np.sin(az)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


# part ids
LV, RV, RA, LA, AUR, AORTA, PULM, CAVA, PVEIN, CORON = range(10)
PART_NAMES = ["left ventricle", "right ventricle", "right atrium", "left atrium", "auricles", "aorta",
              "pulmonary artery", "venae cavae", "pulmonary veins", "coronary arteries"]

#                 part  centre                 radii                rotation (x, y, z)
ELLIPSOIDS = [
    (LV, (0.07, -0.10, -0.03), (0.235, 0.375, 0.235), (0.15, 0.10, 0.50)),
    (RV, (-0.07, -0.05, 0.085), (0.235, 0.300, 0.175), (0.20, 0.25, 0.40)),
    (RA, (-0.25, 0.12, 0.00), (0.150, 0.175, 0.150), (0.0, 0.0, 0.10)),
    (LA, (0.09, 0.19, -0.15), (0.170, 0.115, 0.135), (0.0, 0.2, 0.0)),
    (AUR, (-0.19, 0.24, 0.13), (0.085, 0.050, 0.060), (0.3, 0.0, -0.4)),
    (AUR, (0.235, 0.19, 0.05), (0.080, 0.045, 0.055), (0.3, 0.0, 0.5)),
]


def catmull(P, n=90):
    P = np.asarray(P, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for s in np.linspace(0, 1, n // (len(P) - 3), endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s * s + (-p0 + 3 * p1 - 3 * p2 + p3) * s ** 3))
    out.append(P[-2])
    pts = np.array(out)
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    L = np.concatenate([[0], np.cumsum(seg)])
    u = np.linspace(0, L[-1], n)
    pts = np.stack([np.interp(u, L, pts[:, k]) for k in range(3)], 1)
    return pts, L[-1]


#            part   radius (start, end)  points
TUBES = [
    (AORTA, (0.068, 0.060), [(-0.01, 0.12, 0.02), (-0.02, 0.32, 0.04), (0.00, 0.52, 0.00), (0.10, 0.60, -0.08),
                             (0.19, 0.50, -0.17), (0.20, 0.25, -0.22), (0.19, -0.10, -0.24)]),
    (AORTA, (0.030, 0.024), [(-0.03, 0.55, 0.00), (-0.08, 0.68, 0.01), (-0.11, 0.84, 0.02)]),   # brachiocephalic
    (AORTA, (0.024, 0.020), [(0.05, 0.60, -0.04), (0.06, 0.72, -0.05), (0.06, 0.86, -0.05)]),   # left common carotid
    (AORTA, (0.025, 0.021), [(0.12, 0.59, -0.09), (0.17, 0.70, -0.11), (0.23, 0.82, -0.12)]),   # left subclavian
    (PULM, (0.060, 0.055), [(0.02, 0.08, 0.16), (0.05, 0.24, 0.13), (0.06, 0.36, 0.02)]),       # pulmonary trunk
    (PULM, (0.042, 0.034), [(0.06, 0.36, 0.02), (0.18, 0.41, -0.02), (0.33, 0.39, -0.05)]),     # left PA
    (PULM, (0.042, 0.034), [(0.06, 0.36, 0.02), (-0.04, 0.37, -0.10), (-0.20, 0.37, -0.14), (-0.34, 0.35, -0.12)]),
    (CAVA, (0.055, 0.050), [(-0.26, 0.20, -0.01), (-0.26, 0.42, -0.01), (-0.25, 0.64, 0.00)]),  # superior vena cava
    (CAVA, (0.058, 0.055), [(-0.25, -0.02, -0.06), (-0.24, -0.20, -0.08), (-0.23, -0.34, -0.09)]),
    (PVEIN, (0.026, 0.022), [(-0.03, 0.20, -0.22), (-0.13, 0.25, -0.25), (-0.22, 0.27, -0.27)]),
    (PVEIN, (0.026, 0.022), [(-0.02, 0.13, -0.24), (-0.12, 0.12, -0.28), (-0.21, 0.10, -0.30)]),
    (PVEIN, (0.026, 0.022), [(0.21, 0.22, -0.20), (0.30, 0.26, -0.22), (0.39, 0.28, -0.22)]),
    (PVEIN, (0.026, 0.022), [(0.22, 0.14, -0.22), (0.31, 0.12, -0.25), (0.40, 0.10, -0.26)]),
]

# coronary arteries: rough paths, projected onto the surface
CORONARIES = [
    [(0.04, 0.12, 0.12), (0.07, 0.04, 0.24), (0.10, -0.12, 0.27), (0.14, -0.28, 0.22), (0.17, -0.42, 0.10)],   # LAD
    [(0.09, -0.04, 0.26), (0.20, -0.12, 0.22), (0.28, -0.24, 0.10)],                                           # diagonal
    [(0.06, 0.12, 0.06), (0.20, 0.09, 0.06), (0.30, 0.00, -0.08), (0.24, -0.08, -0.24)],                        # circumflex
    [(-0.04, 0.11, 0.12), (-0.18, 0.04, 0.18), (-0.30, -0.10, 0.08), (-0.20, -0.24, -0.12)],                    # RCA
    [(-0.22, -0.04, 0.17), (-0.12, -0.20, 0.20), (-0.02, -0.33, 0.16)],                                         # marginal
]

CENTRE = np.array([0.0, 0.0, 0.0])
SA_NODE = np.array([-0.24, 0.27, 0.05])
APEX = np.array([0.17, -0.46, 0.08])
BASE = np.array([-0.02, 0.10, 0.0])


class Ell:
    def __init__(self, part, c, r, a):
        self.part, self.c, self.r, self.R = part, np.array(c), np.array(r), rot(*a)

    def inside(self, P, shrink=0.985):
        q = (P - self.c) @ self.R
        return ((q / self.r) ** 2).sum(-1) < shrink ** 2

    def area(self):
        a, b, c = self.r
        p = 1.6075
        return 4 * np.pi * (((a * b) ** p + (a * c) ** p + (b * c) ** p) / 3) ** (1 / p)

    def sample(self, n, rng):
        out = []
        m = (self.r.max() / self.r.min()) ** 2
        while sum(len(o) for o in out) < n:
            d = unit(rng.normal(0, 1, (n * 3, 3)))
            dens = np.linalg.norm(d / self.r, axis=1) * np.prod(self.r)
            dens /= dens.max() if m > 0 else 1
            keep = rng.random(len(d)) < dens
            out.append(d[keep])
        d = np.concatenate(out)[:n]
        q = d * self.r
        P = self.c + q @ self.R.T
        N = unit((d / self.r) @ self.R.T)
        axis = self.R[:, 1]
        return P, N, axis


class Tube:
    def __init__(self, part, rad, pts):
        self.part = part
        self.pts, self.length = catmull(pts)
        self.r0, self.r1 = rad
        t = np.gradient(self.pts, axis=0)
        self.tan = unit(t)
        # rotation-minimising frames
        b = unit(np.cross(self.tan[0], [0.3, 0.2, 0.93]))
        B = [b]
        for i in range(1, len(self.pts)):
            b = B[-1] - (B[-1] @ self.tan[i]) * self.tan[i]
            B.append(unit(b))
        self.B1 = np.array(B)
        self.B2 = np.cross(self.tan, self.B1)

    def rad(self, s):
        return self.r0 + (self.r1 - self.r0) * s

    def at(self, s):
        i = np.clip(s, 0, 1) * (len(self.pts) - 1)
        j = np.minimum(i.astype(int), len(self.pts) - 2)
        f = (i - j)[..., None]
        lerp = lambda A: A[j] * (1 - f) + A[j + 1] * f
        return lerp(self.pts), unit(lerp(self.tan)), unit(lerp(self.B1)), unit(lerp(self.B2))

    def inside(self, P, shrink=0.97):
        d = np.linalg.norm(P[:, None, :] - self.pts[None, ::3, :], axis=2)
        k = d.argmin(1)
        s = k * 3 / (len(self.pts) - 1)
        return d[np.arange(len(P)), k] < self.rad(s) * shrink

    def area(self):
        return 2 * np.pi * 0.5 * (self.r0 + self.r1) * self.length

    def sample(self, n, rng):
        s = rng.random(n)
        th = rng.uniform(0, 2 * np.pi, n)
        C, T, B1, B2 = self.at(s)
        N = np.cos(th)[:, None] * B1 + np.sin(th)[:, None] * B2
        return C + N * self.rad(s)[:, None], N, T, C, s


def inside_any(P, shapes, skip):
    m = np.zeros(len(P), bool)
    for k, sh in enumerate(shapes):
        if k != skip:
            m |= sh.inside(P)
    return m


def project_to_surface(P, ells, lift=0.006):
    """March outward from the heart's centre until the point leaves every chamber."""
    out = []
    for p in P:
        d = unit(p - CENTRE)
        r = 0.02
        while r < 0.8 and any(e.inside(CENTRE + d * r, 1.0) for e in ells):
            r += 0.002
        out.append(CENTRE + d * (r + lift))
    return np.array(out)


def build(n_words=20000, n_fill=110000, seed=7):
    rng = np.random.default_rng(seed)
    ells = [Ell(*e) for e in ELLIPSOIDS]
    tubes = [Tube(*t) for t in TUBES]
    shapes = ells + tubes
    area = np.array([s.area() for s in shapes])
    total = n_words + n_fill
    budget_coronary = int(total * 0.035)
    per = area / area.sum() * (total - budget_coronary) * 1.45   # oversample: hidden parts get removed
    rows = []
    for k, sh in enumerate(shapes):
        n = int(per[k])
        if isinstance(sh, Ell):
            P, N, axis = sh.sample(n, rng)
            # muscle fibres spiral around the long axis
            around = unit(np.cross(axis, N))
            along = unit(np.cross(N, around))
            beta = 0.55 if sh.part in (LV, RV) else 0.15
            A = unit(around * np.cos(beta) + along * np.sin(beta))
            core = np.full_like(P, np.nan)
            s = np.zeros(n)
        else:
            P, N, A, core, s = sh.sample(n, rng)
        hide = inside_any(P, shapes, k)
        keep = ~hide
        rows.append(dict(P=P[keep], N=N[keep], A=A[keep], core=core[keep], s=s[keep],
                         part=np.full(keep.sum(), sh.part), shape=np.full(keep.sum(), k)))
    # coronaries
    for ci, path in enumerate(CORONARIES):
        pts, L = catmull(path, 60)
        pts = project_to_surface(pts, ells)
        n = int(budget_coronary * L / 2.2) + 60
        s = rng.random(n)
        i = s * (len(pts) - 1)
        j = np.minimum(i.astype(int), len(pts) - 2)
        f = (i - j)[:, None]
        P = pts[j] * (1 - f) + pts[j + 1] * f
        T = unit(pts[j + 1] - pts[j])
        N = unit(P - CENTRE)
        N = unit(N - (N * T).sum(1, keepdims=True) * T)
        b = unit(np.cross(T, N))
        th = rng.uniform(-1.2, 1.2, n)
        P = P + (N * np.cos(th)[:, None] + b * np.sin(th)[:, None]) * 0.007
        rows.append(dict(P=P, N=N, A=T, core=np.full_like(P, np.nan), s=s, part=np.full(n, CORON),
                         shape=np.full(n, 100 + ci)))
    D = {k: np.concatenate([r[k] for r in rows]) for k in rows[0]}
    n = len(D["P"])
    order = rng.permutation(n)
    D = {k: v[order] for k, v in D.items()}
    # build times
    part, P, s = D["part"], D["P"], D["s"]
    tb = np.zeros(n)
    yv = (P[:, 1] + 0.5) / 0.65
    m = np.isin(part, (LV, RV))
    tb[m] = T_BUILD + 0.2 + 2.9 * np.clip(yv[m], 0, 1) ** 0.9
    m = np.isin(part, (RA, LA, AUR))
    tb[m] = T_BUILD + 2.6 + 1.9 * np.clip((P[m, 1] + 0.05) / 0.35, 0, 1)
    m = np.isin(part, (AORTA, PULM, CAVA, PVEIN))
    tb[m] = T_BUILD + 3.9 + 2.6 * s[m] + 0.6 * (np.linalg.norm(P[m] - BASE, axis=1) > 0.55)
    m = part == CORON
    tb[m] = T_BUILD + 6.6 + 1.3 * s[m]
    tb += rng.uniform(-0.12, 0.25, n)
    D["tb"] = tb
    # words: an even subset; coronaries keep a higher share so they read as lines of text
    w = np.where(part == CORON, 2.5, 1.0)
    pick = rng.choice(n, n_words, replace=False, p=w / w.sum())
    is_word = np.zeros(n, bool)
    is_word[pick] = True
    words = {k: v[is_word] for k, v in D.items()}
    rest = {k: v[~is_word] for k, v in D.items()}
    if len(rest["P"]) > n_fill:
        sel = rng.choice(len(rest["P"]), n_fill, replace=False)
        rest = {k: v[sel] for k, v in rest.items()}
    return words, rest


# ------------------------------------------------------------------ the beat
PERIOD = 60.0 / 68.0


def phase(t, t0):
    return np.mod(t - t0, PERIOD) / PERIOD if t >= t0 else -1.0


def beat_curves(ph):
    """Atrial squeeze, ventricular systole and arterial swell for a cycle phase in [0, 1)."""
    if ph < 0:
        return 0.0, 0.0, 0.0
    atr = np.exp(-((ph - 0.08) / 0.05) ** 2)
    sys = smooth((ph - 0.14) / 0.08) * (1 - smooth((ph - 0.38) / 0.14))
    art = smooth((ph - 0.18) / 0.06) * (1 - smooth((ph - 0.45) / 0.2))
    return float(atr), float(sys), float(art)


def deform(P, part, core, ph, strength=1.0):
    atr, sys, art = beat_curves(ph)
    if atr == sys == art == 0:
        return P
    Q = P.copy()
    axis = unit(APEX - BASE)
    rel = P - BASE
    along = rel @ axis
    perp = rel - along[:, None] * axis
    wv = smooth((0.16 - P[:, 1]) / 0.12)                       # below the atrioventricular groove
    Q -= perp * (0.085 * sys * strength * wv)[:, None]
    Q -= axis * (0.035 * sys * strength * wv * np.clip(along / 0.6, 0, 1))[:, None]
    wa = np.isin(part, (RA, LA, AUR)) * (1 - wv)
    ca = np.where((P[:, 0] < -0.05)[:, None], np.array([-0.25, 0.12, 0.0]), np.array([0.09, 0.19, -0.15]))
    Q -= (P - ca) * (0.07 * atr * strength * wa)[:, None]
    m = np.isin(part, (AORTA, PULM)) & ~np.isnan(core[:, 0])
    Q[m] += (P[m] - core[m]) * 0.10 * art * strength
    return Q


def activation(P, part):
    """When, within a cycle, the electrical wave reaches each point (fraction of the period)."""
    a = np.full(len(P), 9.0)
    atria = np.isin(part, (RA, LA, AUR))
    a[atria] = 0.01 + np.linalg.norm(P[atria] - SA_NODE, axis=1) * 0.16
    vent = np.isin(part, (LV, RV, CORON))
    a[vent] = 0.13 + np.clip((P[vent, 1] + 0.46) / 0.62, 0, 1.2) * 0.07
    return a
