"""Skin detail baked into each surfel: overlapping dorsal scales, ventral plates, head shields,
and gold inlay that follows the scales. Returns colour, material and the bumped normal."""
import numpy as np

f32 = np.float32
GOLD_RGB = np.array([1.00, 0.74, 0.30])
PEARL_RGB = np.array([0.93, 0.90, 0.84])
IVORY_RGB = np.array([0.97, 0.93, 0.83])
GROOVE_RGB = np.array([0.42, 0.37, 0.30])

PEARL = np.array([0.35, 38.0, 0.0, 0.0])
IVORY = np.array([0.30, 30.0, 0.0, 0.0])
GOLD = np.array([1.00, 90.0, 1.0, 0.0])


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def hash2(a, b):
    h = np.sin(a * 127.1 + b * 311.7) * 43758.5453
    return h - np.floor(h)


def _diamond(u, v):
    """Diamond (rotated square) scale lattice. Returns height in [0,1], edge distance, cell hash."""
    a, b = u + v, u - v
    ia, ib = np.floor(a), np.floor(b)
    fa, fb = a - ia - 0.5, b - ib - 0.5
    d = np.maximum(np.abs(fa), np.abs(fb)) * 2          # 0 centre .. 1 edge
    r = np.sqrt(fa * fa + fb * fb) * 1.6
    h = (1 - np.clip(r, 0, 1) ** 2.2) * 0.75 + 0.25 * (1 - d)
    h = h + 0.30 * (fa + fb)                           # shingle: rear edge stands proud
    return h, d, hash2(ia, ib)


def _grad(fn, u, v, eps=0.03):
    hu = (fn(u + eps, v)[0] - fn(u - eps, v)[0]) / (2 * eps)
    hv = (fn(u, v + eps)[0] - fn(u, v - eps)[0]) / (2 * eps)
    return np.clip(hu, -4, 4), np.clip(hv, -4, 4)


def _plates(u):
    f = u - np.floor(u)
    h = f ** 0.6                                        # each plate overlaps the next
    return h, f, hash2(np.floor(u), 3.0)


def skin(smp, rng, kind="body", hood=None, central=False, gold_region=None):
    s, th, per, N = smp["s"], smp["th"], smp["per"], smp["N"]
    Ts, Tth = smp["Ts"], smp["Tth"]
    n = len(s)
    rows = 27 if kind == "body" else 23
    vent = np.sin(th)
    # dorsal angle: 0 on the spine
    phd = np.angle(np.exp(1j * (th + np.pi / 2)))
    base_per = np.percentile(per, 10) if kind != "body" else 2 * np.pi * 86
    sw = per / rows                                     # scale width (world) - stretches on the hood
    sl = base_per / rows * 0.92                         # scale length along the body
    u = s / sl
    v = th / (2 * np.pi) * rows
    h, d, hs = _diamond(u, v)
    gu, gv = _grad(_diamond, u, v)
    amp = 0.55
    Nb = unit(N - Ts * (amp * gu / 1.0)[:, None] * 0.18 - Tth * (amp * gv)[:, None] * 0.18 * (sl / np.maximum(sw, 1e-3))[:, None])
    groove = np.clip((d - 0.80) / 0.2, 0, 1) ** 1.5
    tone = 0.93 + 0.07 * hs + 0.05 * h
    alb = PEARL_RGB[None] * tone[:, None]
    alb = alb * (1 - groove[:, None]) + GROOVE_RGB[None] * groove[:, None]
    mat = np.tile(PEARL, (n, 1))
    mat[:, 0] *= (0.7 + 0.5 * h)                        # scale centres catch the light
    # ---- ventral plates (belly; the front of the hood on the necks)
    vt = 0.55 if kind == "body" else 0.5
    bel = vent > vt
    if bel.any():
        pl = sl * 1.35
        up = s / pl
        ph, pf, phs = _plates(up)
        side = np.clip((vent - vt) / 0.12, 0, 1)        # soft rim where plates meet the scales
        gpu = (_plates(up + 0.02)[0] - _plates(up - 0.02)[0]) / 0.04
        gpu = np.clip(gpu, -3, 3)
        Np = unit(N - Ts * (gpu * 0.10)[:, None])
        pgroove = np.clip((0.07 - pf) / 0.07, 0, 1) + np.clip((pf - 0.97) / 0.03, 0, 1)
        pcol = IVORY_RGB[None] * (0.94 + 0.06 * phs + 0.04 * ph)[:, None]
        pcol = pcol * (1 - (0.55 if central else 0.30) * pgroove[:, None])
        m = bel
        w = side[m][:, None]
        alb[m] = alb[m] * (1 - w) + pcol[m] * w
        Nb[m] = unit(Nb[m] * (1 - w) + Np[m] * w)
        mat[m] = mat[m] * (1 - w) + IVORY[None] * w
        if central and hood is not None:
            # thin gold seams between the plates of the royal hood
            seam = m & (pgroove > 0.35) & (side > 0.6)
            alb[seam] = GOLD_RGB * 0.95
            mat[seam] = GOLD
    # ---- gold inlay
    gold = np.zeros(n, bool)
    if kind == "body":
        lam = 210.0
        x = s / lam
        wv = 0.55 * np.sin(2 * np.pi * x)
        gold |= (np.abs(phd - wv) < 0.050) & (vent < 0.3)
        gold |= (np.abs(phd + wv) < 0.050) & (vent < 0.3)
        # curls hanging off the vines
        for k0, sgn in ((0.25, 1), (0.75, -1)):
            cx = (np.floor(x - k0 + 0.5) + k0)
            ds = (x - cx) * lam
            dphi = (phd - sgn * 0.95) * 86
            r = np.sqrt(ds ** 2 + dphi ** 2)
            ang = np.arctan2(dphi, ds) * sgn
            spiral = np.abs(((ang / (2 * np.pi) + r / 11.0) % 1.0) - 0.5) < 0.12
            gold |= spiral & (r < 30) & (r > 3)
        # rings of beads around the coils
        ring = np.abs(((x + 0.5) % 1.0) - 0.5) * lam < 3.2
        gold |= ring & (vent < 0.5) & (np.abs(np.sin(th * 40)) > 0.35)
    else:
        hv = np.zeros(n) if hood is None else hood
        edge = (np.abs(np.cos(th)) > 0.86) & (hv > 0.25)
        lam = 120.0
        x = s / lam
        wv = 0.45 * np.sin(2 * np.pi * x)
        vine = ((np.abs(phd - wv) < 0.09) | (np.abs(phd + wv) < 0.09)) & (vent < 0.2)
        gold |= edge & (d < 0.86)
        gold |= vine
        # spectacle-like ornament on the back of each hood
        back = (vent < -0.2) & (hv > 0.45)
        xb = np.cos(th) * 2.2
        yb = (hv - 0.75) * 3.0
        rr = np.sqrt((np.abs(xb) - 0.8) ** 2 + yb ** 2)
        gold |= back & (np.abs(rr - 0.45) < 0.08)
    if gold.any():
        gv_ = (0.88 + 0.12 * hs[gold] + 0.08 * h[gold])
        alb[gold] = GOLD_RGB[None] * gv_[:, None] * np.where(d[gold] > 0.85, 0.75, 1.0)[:, None]
        mat[gold] = GOLD
    return np.clip(alb, 0, 1).astype(f32), mat.astype(f32), Nb.astype(f32)


# ------------------------------------------------------------------ head
_BOUND_Z = (0.15, 0.45, 0.68, 0.82, 0.92)


def _shield_dist(X, Z):
    """Distance (normalised units) to the nearest seam between the big head shields."""
    d = np.full(X.shape, 9.0)
    for zb in _BOUND_Z:
        d = np.minimum(d, np.abs(Z - zb))
    mid = (Z < 0.45)
    d = np.where(mid, np.minimum(d, np.abs(X) * 0.9), d)
    fr = (Z >= 0.45) & (Z <= 0.68)
    d = np.where(fr, np.minimum(d, np.abs(np.abs(X) - 0.27) * 0.9), d)
    d = np.where((Z > 0.15) & (Z < 0.45), np.minimum(d, np.abs(np.abs(X) - 0.62) * 0.9), d)
    return d


def head_skin(loc, N, zz, th, hw, hh, Lh, rng):
    n = len(zz)
    x, y = loc[:, 0], loc[:, 1]
    X = x / hw
    Z = zz
    top = np.sin(th) > 0.25
    alb = np.tile(PEARL_RGB, (n, 1)).astype(float)
    mat = np.tile(PEARL, (n, 1)).astype(float)
    Nn = N.copy()
    # small scales everywhere (cheeks, chin, nape)
    u = Z * Lh / 9.0
    v = th / (2 * np.pi) * 34
    h, d, hs = _diamond(u, v)
    gu, gv = _grad(_diamond, u, v)
    Nn = unit(Nn - np.array([0, 0, 1.0])[None] * (gu * 0.06)[:, None])
    groove = np.clip((d - 0.82) / 0.18, 0, 1)
    alb *= (0.93 + 0.07 * hs)[:, None]
    alb = alb * (1 - groove[:, None]) + GROOVE_RGB * groove[:, None]
    # big shields on top
    ds = _shield_dist(X, Z)
    e = 0.01
    gx = (_shield_dist(X + e, Z) - _shield_dist(X - e, Z)) / (2 * e)
    gz = (_shield_dist(X, Z + e) - _shield_dist(X, Z - e)) / (2 * e)
    dome = np.clip(ds / 0.05, 0, 1)
    tilt = (1 - dome) * 0.35
    m = top
    Nt = unit(N + (np.stack([gx, np.zeros(n), gz], 1) * tilt[:, None] * 0.6))
    Nn[m] = Nt[m]
    sg = np.clip((0.008 - ds) / 0.008, 0, 1) * 0.55
    shield = PEARL_RGB * (0.97 + 0.04 * hash2(np.floor(Z * 12), np.floor(X * 3)))[:, None]
    alb[m] = shield[m] * (1 - sg[m][:, None]) + GROOVE_RGB * sg[m][:, None] * 0.9
    # gold on the brow shields (supraoculars) and an outline on the frontal shield
    supra = m & (Z > 0.46) & (Z < 0.67) & (np.abs(X) > 0.30) & (np.abs(X) < 0.8)
    frontal_line = m & (Z > 0.45) & (Z < 0.69) & (np.abs(X) < 0.29) & (ds < 0.022) & (ds > 0.010)
    tilak = m & (Z > 0.53) & (Z < 0.64) & (np.abs(np.abs(X) - (0.64 - Z) * 0.9) < 0.025)
    g = supra & (ds > 0.012) | frontal_line | tilak
    alb[g] = GOLD_RGB * 0.95
    mat[g] = GOLD
    # mouth line and lip scales
    side = ~top & (zz > 0.12)
    mouth = side & (np.abs(y + 0.14 * hh - (zz - 0.5) * 0.10 * hh) < 1.1) & (zz < 0.975)
    alb[mouth] = [0.10, 0.07, 0.05]
    lip = side & (y > -0.16 * hh) & (y < 0.22 * hh) & (np.abs(((zz * 14) % 1.0) - 0.5) > 0.44)
    alb[lip] = alb[lip] * 0.72
    chin = (y < -0.2 * hh)
    alb[chin] = IVORY_RGB * (0.95 + 0.05 * hs[chin])[:, None]
    # nostrils
    for sx in (-1, 1):
        nos = ((X - sx * 0.40) / 0.06) ** 2 + ((Z - 0.945) / 0.016) ** 2 < 1
        nos &= np.sin(th) > -0.1
        alb[nos] = [0.06, 0.04, 0.03]
    return np.clip(alb, 0, 1).astype(f32), mat.astype(f32), unit(Nn).astype(f32)
