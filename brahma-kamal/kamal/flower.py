"""The Brahma Kamal as a 3D cloud of characters.

Every particle stores how it is attached to the flower (which petal layer, which petal, where along it and across it),
so the 3D position can be rebuilt every frame from the opening angle of its layer: that is the bloom.
Units: flower units (the inner petals are about 0.65 long). The film projects them with a perspective camera.
"""
import numpy as np

DENSE = ".:-=+*o%#@"
DIRS = "-\\|/"

# layer: count, length, width, base radius, closed angle, open angle (deg from the flower's axis), colour base -> tip
LAYERS = {
    "sepal":  dict(n=18, L=1.25, w=0.045, r0=0.10, closed=8, open=112, curl=0.35, base=(170, 70, 50), tip=(235, 140, 70)),
    "outer":  dict(n=14, L=1.00, w=0.13,  r0=0.09, closed=6, open=84,  curl=0.22, base=(250, 225, 215), tip=(250, 250, 255)),
    "middle": dict(n=12, L=0.86, w=0.15,  r0=0.07, closed=4, open=62,  curl=0.12, base=(255, 245, 230), tip=(255, 255, 255)),
    "inner":  dict(n=10, L=0.66, w=0.16,  r0=0.05, closed=3, open=40,  curl=0.05, base=(255, 240, 205), tip=(255, 252, 240)),
}
ORDER = ["sepal", "outer", "middle", "inner"]


def dir_char(angle):
    a = np.degrees(angle) % 180.0
    idx = np.select([(a < 22.5) | (a >= 157.5), a < 67.5, a < 112.5], [0, 1, 2], 3)
    return np.array(list(DIRS))[idx]


def dense_char(v):
    v = np.clip(v, 0, 0.999)
    return np.array(list(DENSE))[(v * len(DENSE)).astype(int)]


def build(rng, density=1.0):
    """Particles and their attachment data."""
    P = {k: [] for k in ("layer", "phi", "u", "v", "kind", "base", "tip", "seed")}
    def add(layer, phi, u, v, kind, base, tip):
        n = len(u)
        P["layer"] += [layer] * n; P["phi"] += list(np.broadcast_to(phi, (n,)))
        P["u"] += list(u); P["v"] += list(v); P["kind"] += [kind] * n
        P["base"] += [base] * n; P["tip"] += [tip] * n; P["seed"] += list(rng.random(n))
    for li, name in enumerate(ORDER):
        Ld = LAYERS[name]
        per = int((900 if name != "sepal" else 260) * density * Ld["L"])
        for i in range(Ld["n"]):
            phi = 2 * np.pi * (i + 0.5 * (li % 2)) / Ld["n"] + rng.normal(0, 0.03)
            u = np.sqrt(rng.uniform(0.0, 1.0, per))
            v = rng.uniform(-1, 1, per)
            add(li, phi, u, v, 0, Ld["base"], Ld["tip"])
    # stamens: thin filaments with pollen tips (kind 1 = filament, 2 = anther)
    for i in range(70):
        phi = rng.uniform(0, 2 * np.pi); tilt = rng.uniform(0.25, 0.55)
        u = np.linspace(0.05, 1, 22)
        add(4, phi, u, np.full(22, tilt), 1, (245, 235, 205), (250, 240, 210))
        add(4, phi, np.full(4, 1.02), np.full(4, tilt), 2, (255, 205, 80), (255, 215, 90))
    # the style and its star-shaped stigma (kind 3 = style, 4 = stigma ray)
    add(5, 0.0, np.linspace(0, 1, 70), np.zeros(70), 3, (250, 250, 245), (255, 255, 250))
    for j in range(9):
        a = 2 * np.pi * j / 9
        add(5, a, np.linspace(0, 1, 9), np.ones(9), 4, (255, 255, 240), (255, 255, 255))
    # the long floral tube behind the flower (kind 5) and the leaf it hangs from (kind 6)
    u = rng.uniform(0, 1, int(2600 * density)); v = rng.uniform(-1, 1, len(u))
    add(6, 0.0, u, v, 5, (150, 55, 55), (210, 110, 80))
    u = rng.uniform(0, 1, int(5200 * density)); v = rng.uniform(-1, 1, len(u))
    add(7, 0.0, u, v, 6, (25, 85, 45), (55, 140, 70))
    out = {k: np.array(v) for k, v in P.items()}
    out["base"] = out["base"].astype(float); out["tip"] = out["tip"].astype(float)
    return out


def tube_curve(s, lift):
    """Centre line of the floral tube in flower space: from the flower (s=0) back, down and up to the leaf (s=1).
    `lift` (0..1) raises the flower's head as the bud wakes."""
    x = -0.9 * s ** 1.2
    y = 0.55 * s - 1.6 * s ** 2 * (1 - 0.35 * lift) + 1.9 * s ** 3
    z = -1.4 * s
    return np.stack([x, y, z], -1)


def leaf_points(u, v):
    """A broad, gently notched leaf (cladode) the stem hangs from, in flower space."""
    base = tube_curve(np.ones_like(u), 1.0)
    L = 1.9
    x = base[:, 0] - 0.2 - u * L * 0.95
    y = base[:, 1] - 0.2 - u * L * 0.55
    w = 0.32 * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.7 * (1 + 0.08 * np.sin(u * 40))
    z = base[:, 2] - 0.2 + v * w
    y = y + v * w * 0.35
    return np.stack([x, y, z], -1)


def pose(P, open_by_layer, t, lift):
    """3D position, surface normal and 'brightness hint' for every particle."""
    n = len(P["u"])
    xyz = np.zeros((n, 3)); nrm = np.zeros((n, 3)); nrm[:, 2] = 1
    lay, phi, u, v, kind = P["layer"], P["phi"], P["u"], P["v"], P["kind"]
    for li, name in enumerate(ORDER):
        m = lay == li
        if not m.any():
            continue
        Ld = LAYERS[name]
        o = open_by_layer[li]
        th = np.radians(Ld["closed"] + (Ld["open"] - Ld["closed"]) * o)
        th_u = th + np.radians(Ld["curl"] * 60) * o * u[m] ** 2             # tips curl back as they open
        ph = phi[m]
        d = np.stack([np.sin(th_u) * np.cos(ph), np.sin(th_u) * np.sin(ph), np.cos(th_u)], 1)
        side = np.stack([-np.sin(ph), np.cos(ph), np.zeros_like(ph)], 1)
        r0 = Ld["r0"] * (0.4 + 0.6 * o)
        base = np.stack([r0 * np.cos(ph), r0 * np.sin(ph), np.zeros_like(ph)], 1)
        width = Ld["w"] * (0.35 + 0.65 * o) * np.sin(np.pi * np.clip(u[m], 0, 1) * 0.92 + 0.12) ** 0.7
        # petals are boat-shaped: the middle dips toward the axis
        dip = 0.04 * Ld["L"] * (1 - v[m] ** 2) * o
        pts = base + d * (u[m] * Ld["L"])[:, None] + side * (v[m] * width)[:, None] - d * 0 + \
            np.stack([np.cos(ph), np.sin(ph), np.zeros_like(ph)], 1) * 0 - np.array([0, 0, 1.0]) * dip[:, None] * 0
        pts[:, 2] += -dip
        xyz[m] = pts
        nr = np.cross(side, d)
        nrm[m] = nr / (np.linalg.norm(nr, axis=1, keepdims=True) + 1e-9)
    # stamens: filaments fan out with the bloom
    m = lay == 4
    if m.any():
        o = open_by_layer[2]
        tilt = v[m] * (0.25 + 0.75 * o)
        L = 0.55 * (0.5 + 0.5 * o)
        uu = np.minimum(u[m], 1.0)
        bend = tilt * uu + 0.25 * o * uu ** 2
        xyz[m] = np.stack([np.sin(bend) * np.cos(phi[m]) * L * uu * 1.4, np.sin(bend) * np.sin(phi[m]) * L * uu * 1.4,
                           np.cos(bend) * L * uu], 1)
        xyz[m & (kind == 2)] += 0                                          # anthers sit at u = 1.02
    m = lay == 5
    if m.any():
        o = open_by_layer[3]
        Ls = 0.75 * (0.55 + 0.45 * o)
        star = kind[m] == 4
        uu = u[m]
        p = np.stack([np.zeros_like(uu), -0.04 * uu, uu * Ls], 1)
        tip = np.array([0, -0.04, Ls])
        ray = np.stack([np.cos(phi[m]) * uu * 0.07 * o, np.sin(phi[m]) * uu * 0.07 * o, uu * 0.02], 1)
        xyz[m] = np.where(star[:, None], tip + ray, p)
    m = lay == 6
    if m.any():
        c = tube_curve(u[m], lift)
        r = 0.035 + 0.05 * (1 - u[m]) ** 3
        ang = v[m] * np.pi
        xyz[m] = c + np.stack([np.zeros_like(ang), np.cos(ang) * r, np.sin(ang) * r], 1)
    m = lay == 7
    if m.any():
        xyz[m] = leaf_points(u[m], v[m])
        nrm[m] = np.array([0.2, 0.9, 0.3]) / np.linalg.norm([0.2, 0.9, 0.3])
    return xyz, nrm
