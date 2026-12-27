"""The shapes, as clouds of characters.

Every form returns the same number of particles, each with a home position, a character,
a colour and a size, so particles can fly from one form to the next.
Coordinates: the art area, 1080 x 1280 reference pixels; the water line is at HORIZON.
"""
import numpy as np

W, H = 1080, 1280
HORIZON = 1080.0
BASE = np.array([540.0, 860.0])          # where the tail feathers grow from
BODY_C = np.array([540.0, 820.0])

DENSE = ".:-=+*o%#@"                      # light -> heavy ink
DIRS = "-\\|/"                            # strokes by direction (0, 45, 90, 135 degrees)


def dir_char(angle):
    """Character for a stroke running at `angle` (radians, screen space, y down)."""
    a = (np.degrees(angle) % 180.0)
    idx = np.select([(a < 22.5) | (a >= 157.5), a < 67.5, a < 112.5], [0, 1, 2], 3)
    return np.array(list(DIRS))[idx]


def dense_char(v):
    v = np.clip(v, 0, 0.999)
    return np.array(list(DENSE))[(v * len(DENSE)).astype(int)]


class Cloud:
    def __init__(self):
        self.xy, self.ch, self.rgb, self.size, self.part = [], [], [], [], []

    def add(self, xy, ch, rgb, size, part):
        n = len(xy)
        self.xy.append(np.asarray(xy, float))
        self.ch.append(np.broadcast_to(np.asarray(ch), (n,)).astype("<U1"))
        self.rgb.append(np.broadcast_to(np.asarray(rgb, float), (n, 3)))
        self.size.append(np.broadcast_to(np.asarray(size), (n,)).astype(int))
        self.part.append(np.broadcast_to(np.asarray(part), (n,)).astype(int))

    def done(self):
        return {k: np.concatenate(getattr(self, k)) for k in ("xy", "ch", "rgb", "size", "part")}


# ----------------------------------------------------------------------------- the peacock
FEATHER_LAYERS = [  # radius, count, angle spread (deg either side of up), layer index
    (470.0, 38, 100.0, 0),
    (405.0, 32, 92.0, 1),
    (335.0, 26, 84.0, 2),
]


def feathers():
    """Feather list: (radius, open angle (rad, 0 = up), layer, index-in-layer fraction)."""
    out = []
    for R, n, spread, layer in FEATHER_LAYERS:
        offs = 0.5 / n if layer % 2 else 0.0
        for i in range(n):
            f = (i + 0.5) / n + offs * 0.5
            out.append((R, np.radians(-spread + 2 * spread * min(f, 1.0)), layer, f))
    return out


def peacock_parts(rng):
    """Points of the peacock in its fanned pose, plus per-point feather info for animating the fan."""
    c = Cloud()
    fid, fu, fv = [], [], []                 # feather id, distance along shaft (0..1), offset across (px at full open)

    # ---- tail feathers (part 0)
    for k, (R, th, layer, f) in enumerate(feathers()):
        s = R / 470.0
        # shaft
        u = np.linspace(0.04, 1.0, int(60 * s))
        v = np.zeros_like(u)
        # barbs: fine strokes either side, wider toward the tip
        nb = int(240 * s)
        ub = np.sqrt(rng.uniform(0.05, 1.0, nb))
        wb = 4 + 26 * ub ** 1.3
        vb = rng.uniform(-1, 1, nb) * wb
        # the eye: rings around a point near the tip
        ne = int(150 * s)
        ue, ve = [], []
        a = 36 * s; b = 27 * s
        r = np.sqrt(rng.uniform(0, 1, ne)); phi = rng.uniform(0, 2 * np.pi, ne)
        ue = 0.86 + (r * np.cos(phi) * a) / R
        ve = r * np.sin(phi) * b
        U = np.concatenate([u, ub, ue]); V = np.concatenate([v, vb, ve])
        kind = np.concatenate([np.zeros(len(u)), np.ones(nb), 2 * np.ones(ne)])
        rr = np.concatenate([np.ones(len(u)), np.ones(nb), r])
        # colours
        rgb = np.zeros((len(U), 3))
        shaft = kind == 0
        rgb[shaft] = [200, 170, 90]
        barb = kind == 1
        t = np.clip(U[barb], 0, 1)
        rgb[barb] = np.outer(1 - t, [150, 120, 60]) + np.outer(t, [70, 185, 95])     # bronze -> iridescent green
        eye = kind == 2
        re = rr[eye]
        ring = np.select([re < 0.32, re < 0.52, re < 0.7, re < 0.86], [0, 1, 2, 3], 4)
        pal = np.array([[30, 45, 150], [25, 150, 215], [40, 175, 110], [215, 165, 60], [170, 95, 45]], float)
        rgb[eye] = pal[ring]
        # characters
        ch = np.where(shaft, "|", "")
        ch = np.where(barb, dir_char(th + np.sign(V) * 0.55), ch)
        eye_ch = np.array(["@", "O", "o", "*", "+"])[ring]
        ch = ch.astype("<U1"); ch[eye] = eye_ch
        size = np.where(eye, 1, np.where(barb, 0, 1))
        # positions in the open pose (used for sorting; the film recomputes them every frame)
        d = np.array([np.sin(th), -np.cos(th)]); p = np.array([np.cos(th), np.sin(th)])
        xy = BASE + np.outer(U * R, d) + np.outer(V, p)
        c.add(xy, ch, rgb, size, 0)
        fid += [k] * len(U); fu += list(U); fv += list(V)

    # ---- wings at the base of the fan (part 1): barred brown coverts
    for sx in (-1, 1):
        n = 900
        r = np.sqrt(rng.uniform(0, 1, n)); phi = rng.uniform(0, 2 * np.pi, n)
        x = BODY_C[0] + sx * 62 + r * np.cos(phi) * 58; y = BODY_C[1] + 20 + r * np.sin(phi) * 105
        bar = (np.sin(y * 0.22) > 0.2)
        rgb = np.where(bar[:, None], [[190, 150, 95]], [[95, 70, 45]])
        c.add(np.stack([x, y], 1), np.where(bar, "=", "-"), rgb, 0, 1)
        fid += [-1] * n; fu += [0] * n; fv += [0] * n

    # ---- body, neck, head (part 2): iridescent cobalt and teal
    n = 3600
    y = rng.uniform(530, 945, n)
    k = (y - 530) / 415
    half = np.where(y < 700, 15 + 10 * (y - 530) / 170, 25 + 62 * np.sin(np.clip((y - 700) / 245, 0, 1) * np.pi * 0.62))
    x = BODY_C[0] + rng.uniform(-1, 1, n) * half
    head = (y < 575)
    x = np.where(head, BODY_C[0] + rng.uniform(-1, 1, n) * 24, x)
    shade = np.clip(0.55 + 0.45 * np.cos((x - BODY_C[0]) / np.maximum(half, 1) * 1.4 + 0.6), 0, 1)
    teal = 0.5 + 0.5 * np.sin(y * 0.03 + x * 0.04)
    rgb = (np.outer(1 - teal, [35, 85, 230]) + np.outer(teal, [25, 180, 200])) * (0.45 + 0.7 * shade[:, None])
    c.add(np.stack([x, y], 1), dense_char(shade * 0.9 + 0.1), rgb, 1, 2)
    fid += [-1] * n; fu += [0] * n; fv += [0] * n
    # eyes: white patches and a dark pupil
    for sx in (-1, 1):
        c.add(np.array([[540 + sx * 11, 548], [540 + sx * 13, 552]]), ["@", "."], [[250, 250, 250], [20, 20, 30]], 1, 2)
        fid += [-1] * 2; fu += [0] * 2; fv += [0] * 2
    c.add(np.array([[540, 575], [540, 582]]), ["v", "."], [[230, 200, 140], [200, 170, 110]], 1, 2)
    fid += [-1] * 2; fu += [0] * 2; fv += [0] * 2

    # ---- crest (part 3): thin stalks tipped with tiny fans
    for a in np.radians(np.linspace(-32, 32, 7)):
        t = np.linspace(0, 1, 14)
        x = 540 + np.sin(a) * 58 * t; y = 525 - np.cos(a) * 58 * t
        c.add(np.stack([x, y], 1), dir_char(np.full(14, a + np.pi / 2)), [180, 190, 210], 0, 3)
        tip = np.array([540 + np.sin(a) * 62, 525 - np.cos(a) * 62])
        c.add(tip + rng.normal(0, 4, (10, 2)), "*", [40, 170, 220], 0, 3)
        fid += [-1] * 24; fu += [0] * 24; fv += [0] * 24

    # ---- legs (part 4)
    for sx in (-1, 1):
        t = np.linspace(0, 1, 18)
        x = 540 + sx * (14 + 6 * t); y = 940 + t * (HORIZON - 940)
        c.add(np.stack([x, y], 1), "|", [150, 135, 120], 0, 4)
        toes = np.array([[540 + sx * 20 + d, HORIZON - 2] for d in (-14, -7, 0, 7, 14)])
        c.add(toes, "_", [150, 135, 120], 0, 4)
        fid += [-1] * 23; fu += [0] * 23; fv += [0] * 23

    out = c.done()
    out["fid"] = np.array(fid); out["fu"] = np.array(fu, float); out["fv"] = np.array(fv, float)
    return out


# ----------------------------------------------------------------------------- the lotus
LOTUS_C = np.array([540.0, 1000.0])


def lotus_points(rng, n):
    """n points of a lotus resting on the water, with its leaf."""
    c = Cloud()
    rings = [(10, 300, 0.0, 88), (8, 245, 0.5, 80), (6, 185, 0.0, 64), (5, 125, 0.5, 42)]   # petals, length, phase, spread
    weights = [0.33, 0.27, 0.18, 0.09]
    budget = {"pad": int(n * 0.09), "seed": int(n * 0.04)}
    left = n - sum(budget.values())
    for (k, L, ph, spread), wgt in zip(rings, weights):
        m = int(left * wgt / sum(weights))
        idx = rng.integers(0, k, m)
        ang = np.radians(-spread + 2 * spread * (idx + ph) / max(k - 1 + ph, 1)) if k > 1 else np.zeros(m)
        u = np.sqrt(rng.uniform(0, 1, m)); v = rng.uniform(-1, 1, m)
        wid = L * 0.26 * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.8
        d = np.stack([np.sin(ang), -np.cos(ang) * 0.92], 1)
        p = np.stack([np.cos(ang), np.sin(ang)], 1)
        xy = LOTUS_C + (u * L)[:, None] * d + (v * wid)[:, None] * p
        tip = u
        rgb = np.outer(1 - tip, [255, 225, 235]) + np.outer(tip, [255, 95, 160])
        ch = np.where(np.abs(v) > 0.8, dir_char(ang + np.pi / 2 * np.sign(v)), dense_char(0.5 + 0.5 * (1 - np.abs(v))))
        c.add(xy, ch, rgb, np.where(u > 0.6, 1, 0), 5)
    m = budget["seed"]
    r = np.sqrt(rng.uniform(0, 1, m)) * 30; a = rng.uniform(0, 2 * np.pi, m)
    c.add(LOTUS_C + np.stack([r * np.cos(a), r * np.sin(a) * 0.6 - 18], 1), np.where(rng.random(m) > 0.5, "o", "*"), [245, 195, 70], 1, 6)
    m = budget["pad"]
    r = np.sqrt(rng.uniform(0.15, 1, m)); a = rng.uniform(0, 2 * np.pi, m)
    xy = LOTUS_C + np.stack([r * np.cos(a) * 360, r * np.sin(a) * 46 + 24], 1)
    c.add(xy, dir_char(a + np.pi / 2), [60, 160, 95], 0, 7)
    out = c.done()
    k = len(out["xy"])
    if k < n:                                            # top up with glints on the water
        extra = n - k
        xy = np.stack([rng.uniform(150, 930, extra), rng.uniform(HORIZON + 4, HORIZON + 40, extra)], 1)
        for key, val in (("xy", xy), ("ch", np.full(extra, "-")), ("rgb", np.tile([[255, 200, 150]], (extra, 1))),
                         ("size", np.zeros(extra, int)), ("part", np.full(extra, 8))):
            out[key] = np.concatenate([out[key], val])
    return {k_: v[:n] for k_, v in out.items()}
