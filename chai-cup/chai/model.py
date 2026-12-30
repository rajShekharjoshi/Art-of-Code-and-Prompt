"""A porcelain tea cup on its saucer, written in the word for tea.

Static surfaces (saucer, foot, outer and inner wall, gilded rim, handle) are sampled once; each sample has a
position, normal, text direction (words run around the cup like painted bands) and a build time. The tea
itself is animated: a pour stream falls from above, the level rises, the surface slowly swirls, and steam
rises in curling wisps."""
import numpy as np

T_SAUCER = 1.0
T_CUP = 3.0
T_POUR = (7.2, 11.4)
LEVEL0, LEVEL1 = 0.045, 0.335
POUR_TOP = 1.45

SAUCER, FOOT, OUTER, INNER, RIM, HANDLE, LIQUID, STREAM, STEAM = range(9)
PART_NAMES = ["saucer", "foot", "outer wall", "inner wall", "rim", "handle", "tea", "pour", "steam"]


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def r_in(y):
    """Inner radius of the bowl at height y (a tulip curve that flares toward the rim)."""
    u = np.clip((y - 0.035) / 0.385, 0, 1)
    return 0.175 + 0.20 * u ** 0.62 - 0.02 * np.sin(np.pi * u) * 0


def r_out(y):
    return r_in(y) + 0.016


def saucer_y(r):
    return 0.012 * (r < 0.24) + (0.012 + 0.055 * smooth((r - 0.24) / 0.36)) * (r >= 0.24)


def level(t):
    return LEVEL0 + (LEVEL1 - LEVEL0) * smooth((t - T_POUR[0] - 0.3) / (T_POUR[1] - T_POUR[0] - 0.3))


def catmull(P, n=80):
    P = np.asarray(P, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for s in np.linspace(0, 1, n // (len(P) - 3), endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s * s + (-p0 + 3 * p1 - 3 * p2 + p3) * s ** 3))
    out.append(P[-2])
    pts = np.array(out)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    u = np.linspace(0, L[-1], n)
    return np.stack([np.interp(u, L, pts[:, k]) for k in range(3)], 1)


HANDLE_PTS = [(0.365, 0.355, 0), (0.47, 0.385, 0), (0.565, 0.33, 0), (0.575, 0.22, 0), (0.50, 0.135, 0), (0.33, 0.12, 0)]


def build(n_words=18000, n_fill=100000, seed=11):
    rng = np.random.default_rng(seed)
    rows = []

    def add(part, P, N, A, tb, extra=None):
        d = dict(P=P, N=N, A=A, tb=tb, part=np.full(len(P), part), r=np.zeros(len(P)), th=np.zeros(len(P)),
                 ph=np.zeros(len(P)))
        if extra:
            d.update(extra)
        rows.append(d)

    total = n_words + n_fill
    share = dict(saucer=0.18, foot=0.02, outer=0.25, inner=0.15, rim=0.04, handle=0.05, liquid=0.15)
    # saucer: top surface, area-uniform in r
    n = int(total * share["saucer"])
    r = 0.62 * np.sqrt(rng.random(n))
    th = rng.uniform(0, 2 * np.pi, n)
    y = saucer_y(r)
    P = np.stack([r * np.cos(th), y, r * np.sin(th)], 1)
    slope = np.gradient(saucer_y(np.linspace(0, 0.62, 200)), np.linspace(0, 0.62, 200))
    sl = np.interp(r, np.linspace(0, 0.62, 200), slope)
    N = unit(np.stack([-sl * np.cos(th), np.ones(n), -sl * np.sin(th)], 1))
    A = np.stack([-np.sin(th), np.zeros(n), np.cos(th)], 1)
    hidden = r < 0.17                                          # under the cup's foot
    add(SAUCER, P[~hidden], N[~hidden], A[~hidden], (T_SAUCER + 1.6 * r / 0.62 + rng.uniform(0, 0.3, n))[~hidden],
        dict(r=r[~hidden]))
    # foot ring
    n = int(total * share["foot"])
    th = rng.uniform(0, 2 * np.pi, n)
    y = rng.uniform(0.012, 0.04, n)
    rr = 0.165 + (y - 0.012) * 0.3
    P = np.stack([rr * np.cos(th), y, rr * np.sin(th)], 1)
    N = np.stack([np.cos(th), np.zeros(n), np.sin(th)], 1)
    A = np.stack([-np.sin(th), np.zeros(n), np.cos(th)], 1)
    add(FOOT, P, N, A, T_CUP + rng.uniform(0, 0.3, n))
    # walls: area-uniform in y using the profile
    for part, key, rf in ((OUTER, "outer", r_out), (INNER, "inner", r_in)):
        n = int(total * share[key])
        y = rng.uniform(0.035, 0.42, n * 2)
        y = y[rng.random(n * 2) < rf(y) / rf(0.42)][:n]
        n = len(y)
        th = rng.uniform(0, 2 * np.pi, n)
        R = rf(y)
        dRdy = (rf(y + 1e-3) - rf(y - 1e-3)) / 2e-3
        P = np.stack([R * np.cos(th), y, R * np.sin(th)], 1)
        N = unit(np.stack([np.cos(th), -dRdy, np.sin(th)], 1)) * (1 if part == OUTER else -1)
        A = np.stack([-np.sin(th), np.zeros(n), np.cos(th)], 1)
        tb = T_CUP + 0.3 + 3.0 * (y - 0.035) / 0.385 + (0.35 if part == INNER else 0) + rng.uniform(-0.1, 0.25, n)
        if part == OUTER:
            # the handle's roots go into the wall: leave a small gap there
            near = (np.cos(th) > 0.93) & (y > 0.1) & (y < 0.37)
            keep = ~near | (rng.random(n) < 0.5)
            P, N, A, tb, y = P[keep], N[keep], A[keep], tb[keep], y[keep]
        add(part, P, N, A, tb)
    # rim: a rounded lip
    n = int(total * share["rim"])
    th = rng.uniform(0, 2 * np.pi, n)
    a = rng.uniform(-np.pi / 2, np.pi / 2, n)
    rc = (r_in(0.42) + r_out(0.42)) / 2
    P = np.stack([(rc + 0.009 * np.sin(a)) * np.cos(th), 0.42 + 0.009 * np.cos(a), (rc + 0.009 * np.sin(a)) * np.sin(th)], 1)
    N = unit(np.stack([np.sin(a) * np.cos(th), np.cos(a), np.sin(a) * np.sin(th)], 1))
    A = np.stack([-np.sin(th), np.zeros(n), np.cos(th)], 1)
    add(RIM, P, N, A, T_CUP + 3.4 + th / (2 * np.pi) * 0.6 + rng.uniform(0, 0.15, n))
    # handle: a tube along an ear-shaped curve
    n = int(total * share["handle"])
    C = catmull(HANDLE_PTS, 120)
    T = unit(np.gradient(C, axis=0))
    s = rng.random(n)
    i = (s * (len(C) - 1)).astype(int)
    b1 = np.tile([0, 0, 1.0], (n, 1))
    b2 = unit(np.cross(T[i], b1))
    ang = rng.uniform(0, 2 * np.pi, n)
    rad = 0.026 + 0.004 * np.sin(np.pi * s)
    N = np.cos(ang)[:, None] * b2 + np.sin(ang)[:, None] * b1
    P = C[i] + N * rad[:, None]
    P[:, 2] *= 0.75
    keep = np.hypot(P[:, 0], P[:, 2]) > r_out(P[:, 1]) - 0.002
    add(HANDLE, P[keep], N[keep], T[i][keep], (T_CUP + 3.0 + 0.9 * s + rng.uniform(0, 0.2, n))[keep])
    # tea surface (position depends on the level): polar coordinates, area-uniform
    n = int(total * share["liquid"])
    rr = np.sqrt(rng.random(n)) * 0.985
    th = rng.uniform(0, 2 * np.pi, n)
    add(LIQUID, np.zeros((n, 3)), np.tile([0, 1.0, 0], (n, 1)), np.zeros((n, 3)),
        T_POUR[0] + 0.4 + (T_POUR[1] - T_POUR[0] - 0.4) * rng.random(n) ** 1.2, dict(r=rr, th=th))
    D = {k: np.concatenate([row[k] for row in rows]) for k in rows[0]}
    n = len(D["P"])
    pick = rng.choice(n, min(n_words - 3400, n), replace=False)
    is_word = np.zeros(n, bool)
    is_word[pick] = True
    words = {k: v[is_word] for k, v in D.items()}
    fill = {k: v[~is_word] for k, v in D.items()}
    # pour stream and steam: words only, born over time
    ns = 900
    sw = dict(P=np.zeros((ns, 3)), N=np.zeros((ns, 3)), A=np.zeros((ns, 3)), part=np.full(ns, STREAM),
              r=rng.uniform(0, 1, ns), th=rng.uniform(0, 2 * np.pi, ns), ph=rng.random(ns))
    sw["tb"] = T_POUR[0] + sw["ph"] * 0.45
    nt = 2500
    st = dict(P=np.zeros((nt, 3)), N=np.zeros((nt, 3)), A=np.zeros((nt, 3)), part=np.full(nt, STEAM),
              r=np.sqrt(rng.random(nt)) * 0.8, th=rng.uniform(0, 2 * np.pi, nt), ph=rng.random(nt))
    st["tb"] = T_POUR[1] - 1.0 + st["ph"] * 3.5
    words = {k: np.concatenate([words[k], sw[k], st[k]]) for k in words}
    return words, fill


# ------------------------------------------------------------------ animation of the tea
STEAM_LIFE = 3.5
STREAM_FALL = 0.45


def tea_surface(r, th, t):
    """Positions of points on the tea's surface: they swirl, faster near the middle."""
    h = level(t)
    R = r_in(h) - 0.004
    spin = 0.35 * t / (0.35 + r) + th
    wob = 0.0025 * np.sin(18 * r - 5 * t) * smooth((t - T_POUR[0]) / 1.0) * (1 - 0.7 * smooth((t - T_POUR[1]) / 3))
    P = np.stack([r * R * np.cos(spin), h + wob, r * R * np.sin(spin)], 1)
    A = np.stack([-np.sin(spin), np.zeros(len(r)), np.cos(spin)], 1)
    return P, A


def pour_active(t):
    return smooth((t - T_POUR[0]) / 0.25) * (1 - smooth((t - T_POUR[1] + 0.6) / 0.5))


def stream(ph, th, rr, t):
    """A falling column of words from the spout above to the tea: position, direction, visibility."""
    h = level(t)
    L = POUR_TOP - h
    u = np.mod((t - T_POUR[0]) / STREAM_FALL + ph, 1.0)          # 0 at the top, 1 at the surface
    y = POUR_TOP - L * u ** 1.6
    rad = 0.012 + 0.006 * u + 0.004 * np.sin(20 * u + 4 * t)
    x = 0.02 + rad * rr * np.cos(th) + 0.008 * np.sin(3 * t + 6 * u)
    z = rad * rr * np.sin(th)
    P = np.stack([x, y, z], 1)
    A = np.tile([0.0, -1.0, 0.0], (len(ph), 1))
    # the column is cut off at the top when the pour ends and drains out of sight
    end = T_POUR[1] - 0.4
    cut = np.where(t > end, (t - end) / STREAM_FALL, 0.0)
    vis = pour_active(t) * (u > np.clip(cut, 0, 1) ** 0.6) + (t > end) * (u > np.clip(cut, 0, 1) ** 0.6) * (t < end + STREAM_FALL)
    return P, A, np.clip(vis, 0, 1)


def steam(ph, th, rr, t, wind=0.0):
    """Six curling wisps rising from the tea. Each word belongs to one wisp (from th) and flows up it,
    looping through its life; the wisps sway and drift as a whole."""
    h = level(t)
    j = np.floor(th / (2 * np.pi) * 6).astype(int) % 6
    base_a = j * 2 * np.pi / 6 + 0.4
    rad0 = r_in(h) * (0.25 + 0.5 * ((j * 0.37) % 1))
    start = T_POUR[1] - 1.0 + ph * 3.5
    age_total = np.maximum(t - start, 0)
    a = np.mod(age_total, STEAM_LIFE) / STEAM_LIFE
    x0, z0 = rad0 * np.cos(base_a), rad0 * np.sin(base_a)
    # the wisp's centre line: an irregular curve that drifts and wavers with time
    g = np.random.default_rng(5)
    F1, F2, AM, SP, PH = g.uniform(3.5, 7.5, 6), g.uniform(2.0, 5.0, 6), g.uniform(0.6, 1.4, 6), g.uniform(0.6, 1.8, 6), g.uniform(0, 6.28, 6)
    f1, f2, am, sp, p0 = F1[j], F2[j], AM[j], SP[j], PH[j]
    lean = np.sin(t * 0.3 + p0) * 0.12 * a * a
    cx = (x0 * (1 - 0.5 * a) + am * (0.03 + 0.09 * a) * np.sin(a * f1 - t * sp + p0)
          + am * 0.03 * a * np.sin(a * f2 * 2.3 + t * 0.7 + 1.7 * p0) + wind * a * a + lean)
    cz = z0 * (1 - 0.5 * a) + am * (0.03 + 0.07 * a) * np.cos(a * f2 - t * sp * 0.8 + 2 * p0)
    y = h + 0.02 + a * (0.75 + 0.25 * am)
    # ribbon width grows as it rises; words spread across it
    off = (rr - 0.4) * (0.020 + 0.07 * a)
    nx = np.cos(a * 4 + j)
    P = np.stack([cx + off * nx, y, cz + off * np.sin(a * 4 + j)], 1)
    dx = am * 0.1 * f1 * np.cos(a * f1 - t * sp + p0)
    A = unit(np.stack([dx * 0.3, np.ones(len(a)), np.zeros(len(a))], 1))
    vis = (np.sin(np.pi * np.clip(a, 0, 1)) ** 1.5 * (t >= start) * smooth((t - T_POUR[1] + 1.2) / 1.5)
           * (0.6 + 0.4 * np.sin(a * 11 + t * 2 + rr * 6) ** 2))
    grow = 1 + 0.9 * a
    return P, A, vis, grow
