"""Static misty forest (built once) and drifting fog (every frame)."""
import cv2
import numpy as np

from . import palette as P


def _gradient(W, H):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ny, nx = yy / H, (xx - W / 2) / (W / 2)
    top, low = P.arr(P.PAPER_TOP), P.arr(P.PAPER_LOW)
    t = np.clip(0.15 + 0.55 * ny ** 1.4 + 0.35 * nx ** 2, 0, 1)[..., None]
    return top * (1 - t) + low * t


def _blob_dots(rng, centers, spread, counts, cols, alpha):
    pos, col, al = [], [], []
    for (cx, cy), s, n, c in zip(centers, spread, counts, cols):
        p = rng.normal(0, 1, (n, 2)) * np.array(s) + np.array([cx, cy])
        pos.append(p)
        col.append(np.asarray(c, float) + rng.normal(0, 8, (n, 3)))
        al.append(rng.uniform(*alpha, n))
    return np.vstack(pos), np.vstack(col), np.concatenate(al)


def build(R, rng, density=1.0):
    """Paper, far pagoda, trees and ground; returns float32 (H, W, 3)."""
    W, H, S = R.W, R.H, R.S
    img = _gradient(W, H)
    d = density

    # far pagoda in the mist (soft, very light)
    sil = np.zeros((H, W), np.float32)
    def poly(pts):
        q = np.array([[R.cx + x * S, R.cy - y * S] for x, y in pts], np.int32)
        cv2.fillPoly(sil, [q], 1.0, lineType=cv2.LINE_AA)
    cx = -0.08
    for i, (y, w) in enumerate([(0.05, 0.36), (0.30, 0.30), (0.53, 0.24), (0.73, 0.17)]):
        poly([(cx - w * 0.55, y - 0.16), (cx + w * 0.55, y - 0.16), (cx + w * 0.5, y), (cx - w * 0.5, y)])   # body
        poly([(cx - w, y), (cx + w, y), (cx + w * 0.5, y + 0.06), (cx - w * 0.5, y + 0.06)])                 # roof
        poly([(cx - w - 0.04, y + 0.025), (cx - w, y), (cx - w + 0.05, y + 0.005)])                          # upturned eaves
        poly([(cx + w + 0.04, y + 0.025), (cx + w, y), (cx + w - 0.05, y + 0.005)])
    poly([(cx - 0.01, 0.79), (cx + 0.01, 0.79), (cx, 0.93)])
    sil = cv2.GaussianBlur(sil, (0, 0), 4.0 * R.k)
    img += (P.arr(P.TREE_FAR) - img) * (sil * 0.30)[..., None]

    # distant tree line (stipple, faint)
    pos, col, al = [], [], []
    for x in np.linspace(-1.1, 1.1, 22):
        h = rng.uniform(0.25, 0.6)
        p, c, a = _blob_dots(rng, [(x + rng.normal(0, 0.03), -0.55 + h * 0.5)], [(0.09, h * 0.5)],
                             [int(900 * d)], [P.TREE_FAR], (0.05, 0.25))
        pos.append(p); col.append(c); al.append(a)
    _draw(R, img, np.vstack(pos), np.vstack(col), np.concatenate(al), ink=1.2)

    # left foliage: dark clusters climbing the left edge
    centers, spreads, counts, cols = [], [], [], []
    for i in range(26):
        y = rng.uniform(-0.6, 1.9)
        x = -1.02 + rng.uniform(0, 0.38) * (1 - 0.3 * np.clip(y, 0, 1))
        centers.append((x, y)); spreads.append((rng.uniform(0.06, 0.14), rng.uniform(0.04, 0.09)))
        counts.append(int(rng.integers(700, 1700) * d)); cols.append(P.TREE_DARK if rng.random() < 0.6 else P.TREE_MID)
    p, c, a = _blob_dots(rng, centers, spreads, counts, cols, (0.15, 0.6))
    _draw(R, img, p, c, a, ink=1.4)

    # right tree: trunk rising from the bottom right, fading into the mist
    n = int(60000 * d)
    u = rng.random(n) ** 0.8
    yv = -1.9 + 3.9 * u
    xc = 1.06 - 0.10 * np.sin(u * 2.4)
    half = 0.26 - 0.13 * u
    x = xc + rng.uniform(-1, 1, n) * half
    streak = np.sin((x - xc) / half * 11 + yv * 2.5 + 0.6 * np.sin(yv * 7))     # bark streaks
    edge_dark = 1 - np.abs((x - xc) / half) ** 3
    a = (0.35 + 0.55 * (streak > 0.0)) * np.clip(1.35 - u * 1.15, 0.08, 1) * (0.6 + 0.4 * edge_dark)
    c = np.tile(np.asarray(P.TREE_DARK, float), (n, 1)) + rng.normal(0, 10, (n, 3))
    _draw(R, img, np.stack([x, yv], 1), c, a, ink=2.0)

    # bare branches reaching into the sky from the trunk (dot lines)
    pts, ca = [], []
    def branch(p, ang, ln, depth):
        if depth == 0 or ln < 0.04:
            return
        e = p + ln * np.array([np.cos(ang), np.sin(ang)])
        k = int(ln * 900 * d) + 4
        s = rng.random(k)
        q = p + np.outer(s, e - p) + rng.normal(0, 0.004 * depth, (k, 2))
        pts.append(q); ca.append(np.full(k, 0.25 + 0.12 * depth))
        for da in (-0.5, 0.45):
            branch(e, ang + da + rng.normal(0, 0.15), ln * rng.uniform(0.6, 0.78), depth - 1)
    branch(np.array([0.92, 0.95]), np.radians(145), 0.36, 6)
    branch(np.array([0.92, 1.45]), np.radians(115), 0.28, 5)
    q = np.vstack(pts)
    _draw(R, img, q, np.tile(np.asarray(P.TREE_MID, float), (len(q), 1)), np.concatenate(ca), ink=1.3)

    # ground
    n = int(9000 * d)
    gx = rng.uniform(-1.1, 1.1, n)
    gy = -1.20 - rng.exponential(0.08, n) + 0.015 * np.sin(gx * 9)
    _draw(R, img, np.stack([gx, gy], 1), np.tile(np.asarray(P.TREE_MID, float), (n, 1)),
          rng.uniform(0.1, 0.4, n), ink=1.2)
    noise = rng.normal(0, 2.0, (H, W, 1)).astype(np.float32)         # paper grain
    return np.clip(img + noise, 0, 255)


def _draw(R, img, pos, col, al, ink):
    x, y = R.to_px(pos)
    sz = np.where(np.random.default_rng(1).random(len(x)) < 0.3, 2.0, 1.0)
    R.composite(img, x, y, al, col.astype(np.float32), sz, ink=ink)


class Fog:
    """Two layers of soft noise drifting sideways, thick at the ground, thin in the middle."""

    def __init__(self, R, rng):
        self.R = R
        w, h = max(64, R.W // 4), max(64, R.H // 4)
        self.layers = []
        for scale, speed in ((0.10, 0.030), (0.05, 0.055)):
            base = np.zeros((h, w), np.float32)
            for octave in range(4):
                gw, gh = max(2, int(w * scale * 2 ** octave)), max(2, int(h * scale * 2 ** octave))
                g = rng.random((gh, gw)).astype(np.float32)
                g = np.concatenate([g, g[:, :1]], 1)                              # wrap horizontally
                up = cv2.resize(g, (w + w // gw + 1, h), interpolation=cv2.INTER_CUBIC)[:, :w]
                base += up / 2 ** octave
            base = (base - base.min()) / (base.max() - base.min())
            self.layers.append((base, speed))
        yy = np.linspace(0, 1, h)[:, None]
        self.mask = (np.clip((yy - 0.70) / 0.20, 0, 1) ** 1.3 * 0.95
                     + 0.22 * np.exp(-((yy - 0.60) / 0.07) ** 2)).astype(np.float32)

    def alpha(self, t, strength=1.0):
        h, w = self.layers[0][0].shape
        acc = np.zeros((h, w), np.float32)
        for base, speed in self.layers:
            shift = int(-t * speed * w) % w                                       # drifts left with the wind
            acc += np.roll(base, shift, axis=1)
        acc = np.clip((acc / len(self.layers) - 0.25) * 1.6, 0, 1)
        a = np.clip(acc * self.mask * strength, 0, 0.97)
        return cv2.resize(a, (self.R.W, self.R.H), interpolation=cv2.INTER_LINEAR)
