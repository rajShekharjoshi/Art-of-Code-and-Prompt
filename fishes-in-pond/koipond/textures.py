"""Procedural textures: the pebble floor of the pond and the koi skin patterns."""
import cv2
import numpy as np

_f = np.float32


def blurred_noise(rng, h, w, sigma):
    n = rng.random((h, w)).astype(_f)
    n = cv2.GaussianBlur(n, (0, 0), sigma)
    return (n - n.min()) / (n.max() - n.min() + 1e-9)


def pond_floor(rng, W, H):
    """Sand + thousands of shaded pebbles + dark algae patches.  float32 RGB 0..255."""
    sand = np.empty((H, W, 3), _f)
    sand[:] = (92, 104, 88)
    sand *= (0.75 + 0.5 * blurred_noise(rng, H, W, W * 0.06))[..., None]
    img = sand.copy()
    k = W / 1080
    cols = np.array([(108, 112, 104), (82, 92, 86), (128, 124, 112), (70, 78, 74), (118, 110, 96), (96, 106, 100)], _f)
    n = int(2600 * (W * H) / (1080 * 1920))
    for _ in range(n):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        a = rng.uniform(10, 34) * k
        b = a * rng.uniform(0.55, 0.95)
        ang = rng.uniform(0, 180)
        c = cols[rng.integers(0, len(cols))] * rng.uniform(0.8, 1.15)
        ctr = (int(x), int(y))
        cv2.ellipse(img, ctr, (int(a), int(b)), ang, 0, 360, tuple(float(v) * 0.55 for v in c), -1, cv2.LINE_AA)  # rim/shadow
        cv2.ellipse(img, (int(x - a * 0.08), int(y - b * 0.08)), (int(a * 0.9), int(b * 0.88)), ang, 0, 360,
                    tuple(float(v) for v in c), -1, cv2.LINE_AA)
        cv2.ellipse(img, (int(x - a * 0.25), int(y - b * 0.3)), (max(1, int(a * 0.35)), max(1, int(b * 0.25))), ang, 0, 360,
                    tuple(min(255.0, float(v) * 1.25) for v in c), -1, cv2.LINE_AA)                             # soft highlight
    img = cv2.GaussianBlur(img, (0, 0), 1.6 * k)
    algae = blurred_noise(rng, H // 4, W // 4, 9)
    algae = cv2.resize(algae, (W, H))
    m = np.clip((algae - 0.55) / 0.2, 0, 1)[..., None] * 0.6
    img = img * (1 - m) + np.array((40, 66, 46), _f) * m
    grain = rng.normal(0, 4, (H, W, 1)).astype(_f)
    return np.clip(img + grain, 0, 255)


VARIETIES = ("kohaku", "showa", "ogon", "tancho", "asagi")
WHITE = np.array((236, 236, 230), _f)
RED = np.array((226, 78, 28), _f)
BLACK = np.array((26, 26, 30), _f)
GOLD = np.array((236, 176, 58), _f)
BLUE = np.array((96, 118, 140), _f)


def koi_texture(rng, kind, tw=640, th=200):
    """Skin in straightened fish coordinates: x = along the body (0 head .. tw tail), y = across (0 left .. th right)."""
    u = np.linspace(0, 1, tw, dtype=_f)[None, :]
    v = np.linspace(-1, 1, th, dtype=_f)[:, None]
    blobs = lambda s, th_: (blurred_noise(rng, th, tw, s) > th_).astype(_f)
    soft = lambda m: cv2.GaussianBlur(m, (0, 0), 2.0)[..., None]
    if kind == "kohaku":
        img = np.broadcast_to(WHITE, (th, tw, 3)).copy()
        m = soft(blobs(14, 0.42) * (u < 0.92))
        img = img * (1 - m) + RED * m
    elif kind == "showa":
        img = np.broadcast_to(BLACK, (th, tw, 3)).copy()
        mr = soft(blobs(12, 0.45))
        mw = soft(blobs(10, 0.62) * (1 - (mr[..., 0] > 0.5)))
        img = img * (1 - mr) + RED * mr
        img = img * (1 - mw) + WHITE * mw
    elif kind == "ogon":
        sheen = 0.85 + 0.25 * np.cos(v * 1.6)
        img = np.broadcast_to(GOLD, (th, tw, 3)) * sheen[..., None]
    elif kind == "tancho":
        img = np.broadcast_to(WHITE, (th, tw, 3)).copy()
        d = np.sqrt(((u - 0.09) / 0.055) ** 2 + (v / 0.55) ** 2)
        m = cv2.GaussianBlur((d < 1).astype(_f), (0, 0), 2.0)[..., None]
        img = img * (1 - m) + RED * m
    else:                                                               # asagi: blue-grey back, orange flanks
        k = np.clip((np.abs(v) - 0.55) / 0.3, 0, 1)[..., None] * np.ones_like(u)[..., None]
        img = BLUE * (1 - k) + RED * 0.95 * k
        img = np.broadcast_to(img, (th, tw, 3)).copy()
    img = np.array(img, _f)
    # scales: a faint diamond net, strongest along the back, that catches the light
    a1 = np.sin((u * tw / 9.0 + (v + 1) * th / 9.0) * np.pi)
    a2 = np.sin((u * tw / 9.0 - (v + 1) * th / 9.0) * np.pi)
    net = np.clip(1 - np.minimum(np.abs(a1), np.abs(a2)) * 3, 0, 1)
    img *= (1 - 0.07 * net * (np.abs(v) < 0.85) * (u > 0.12))[..., None]
    return np.clip(img, 0, 255)
