"""Garden layout, the camera walk, and the ground / path / pond / sky seen per character cell."""
import numpy as np

from .flowers import Garden, codes

TAU = 2 * np.pi
POND = (np.array([2.05, 1.15]), 0.95)          # centre (x, z), radius


def path_x(z):
    return 0.9 * np.sin(0.45 * z)


def build_garden(rng, cfg):
    g = Garden(rng, cfg.stem_text)

    def near_path(x, z, w=0.62):
        return np.abs(x - path_x(z)) < w

    def in_pond(x, z, pad=0.1):
        return np.hypot(x - POND[0][0], z - POND[0][1]) < POND[1] + pad

    # marigold borders along both edges of the path
    for z in np.arange(-6.8, 7.0, 0.33):
        for side in (-1, 1):
            x = path_x(z) + side * (0.55 + rng.normal(0, 0.03))
            if not in_pond(x, z):
                g.marigold((x, 0, z + rng.normal(0, 0.05)))

    # tulip bed (left, front)
    cols = [(235, 45, 60), (255, 200, 40), (240, 90, 170), (255, 120, 40)]
    for i in range(150):
        z = rng.uniform(-6.6, -2.2); x = path_x(z) - rng.uniform(0.85, 3.0)
        g.tulip((x, 0, z), cols[i % 4])

    # lavender field (right, front)
    for i in range(520):
        z = rng.uniform(-6.6, -1.3); x = path_x(z) + rng.uniform(0.85, 3.4)
        g.lavender((x, 0, z))

    # rose bushes (left, middle)
    for c in range(14):
        cz = rng.uniform(-1.6, 2.6); cx = path_x(cz) - rng.uniform(1.0, 2.6)
        for k in range(int(rng.integers(3, 6))):
            col = [(215, 30, 55), (240, 110, 150), (190, 20, 40)][c % 3]
            g.rose((cx + rng.normal(0, 0.15), 0, cz + rng.normal(0, 0.15)), col)

    # jasmine bushes (left, back)
    for i in range(9):
        z = rng.uniform(2.6, 5.0); x = path_x(z) - rng.uniform(1.0, 2.4)
        g.jasmine((x, 0, z))

    # water lilies on the pond (right, middle)
    for i in range(11):
        a = rng.uniform(0, TAU); rr = np.sqrt(rng.random()) * (POND[1] - 0.2)
        g.lily((POND[0][0] + rr * np.cos(a), 0, POND[0][1] + rr * np.sin(a)),
               [(255, 160, 200), (250, 245, 240)][i % 2])

    # sunflowers at the back, faces turned towards the visitor
    for i in range(20):
        z = rng.uniform(3.4, 7.0); side = 1 if i % 2 else -1
        x = path_x(z) + side * rng.uniform(0.85, 2.4)
        face = np.array([-x * 0.25 + rng.normal(0, 0.2), 0.15, -1.0])
        g.sunflower((x, 0, z), face)

    # daisies everywhere there is room
    for i in range(700):
        x, z = rng.uniform(-3.6, 3.6), rng.uniform(-7, 7)
        if not near_path(x, z, 0.7) and not in_pond(x, z):
            g.daisy((x, 0, z))

    # grass
    n = int(26000)
    xz = np.stack([rng.uniform(-4.5, 4.5, n), rng.uniform(-7.5, 7.8, n)], 1)
    keep = ~near_path(xz[:, 0], xz[:, 1], 0.42) & ~in_pond(xz[:, 0], xz[:, 1], 0.02)
    g.grass(xz[keep], int(keep.sum()))
    g.scale(1.6)
    return g


# ----------------------------------------------------------------- camera
# (time, x, y, z, yaw, pitch)   yaw 0 = looking along +z, +yaw turns right; pitch + = up
def _p(z):
    return float(path_x(z))


KEYS = np.array([
    (0.0, 0.0, 4.6, -10.5, 0, -30),
    (3.8, 0.2, 1.5, -8.6, 0, -14),
    (6.2, _p(-6.3), 0.85, -6.3, -38, -10),       # look left: tulips
    (8.8, _p(-3.8), 0.80, -3.8, 42, -11),        # look right: lavender
    (11.2, _p(-1.4), 0.90, -1.4, -48, -9),       # left: roses
    (13.8, _p(0.9), 0.95, 0.9, 62, -20),         # right: the pond and its lilies
    (16.2, _p(2.9), 0.85, 2.9, -10, 14),         # ahead and up: sunflowers
    (19.4, _p(4.9) + 1.3, 1.25, 4.6, -70, 6),    # step aside, walk round the sunflowers
    (22.4, 0.2, 2.6, 8.4, 180, -24),             # turn back to face the whole garden
    (26.0, 0.0, 4.6, 8.2, 180, -40),             # rise: the garden from above
])


def camera(t):
    """Catmull-Rom through the keys -> (pos xyz, yaw rad, pitch rad)."""
    T = KEYS[:, 0]
    t = float(np.clip(t, T[0], T[-1] - 1e-6))
    i = int(np.searchsorted(T, t, side="right") - 1)
    i = min(i, len(T) - 2)
    p0, p1, p2, p3 = (KEYS[max(i - 1, 0), 1:], KEYS[i, 1:], KEYS[i + 1, 1:], KEYS[min(i + 2, len(T) - 1), 1:])
    u = (t - T[i]) / (T[i + 1] - T[i])
    u = u * u * (3 - 2 * u) * 0.35 + u * 0.65                     # slight ease at each stop
    v = 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    return v[:3], np.radians(v[3]), np.radians(v[4])


# ----------------------------------------------------------------- background cells
def background(cfg, cols, rows, f_px, cam, t):
    """Sky (a slow sentence wrapped round the horizon), moon, ground, path text and pond, per cell."""
    pos, yaw, pitch = cam
    cw, ch = cfg.cell_w, cfg.cell_h
    cx = (np.arange(cols) + 0.5) * cw - cfg.width / 2
    cy = cfg.height / 2 - (np.arange(rows) + 0.5) * ch
    X, Y = np.meshgrid(cx / f_px, cy / f_px)                          # camera-space ray (x, y, 1)
    Z = np.ones_like(X)
    # camera -> world (undo pitch, then yaw)
    cp, sp = np.cos(pitch), np.sin(pitch)
    y1 = Y * cp + Z * sp
    z1 = -Y * sp + Z * cp
    cyw, syw = np.cos(yaw), np.sin(yaw)
    xw = X * cyw + z1 * syw
    zw = -X * syw + z1 * cyw
    yw = y1
    chars = np.full((rows, cols), 32, np.uint8)
    col = np.zeros((rows, cols, 3))
    depth = np.full((rows, cols), np.inf)

    # sky
    sky = yw > -0.002
    az = np.arctan2(xw, zw)
    el = np.arctan2(yw, np.hypot(xw, zw))
    txt = codes(cfg.sky_text)
    step_x, step_y = cw / f_px, ch / f_px                              # one letter per cell
    line = np.floor(el / step_y).astype(int)
    idx = (np.floor((az + 0.004 * t) / step_x).astype(int) + line * 17) % len(txt)
    sc = txt[idx]
    k = np.clip(el / 0.9, 0, 1)
    tw = 0.55 + 0.45 * np.sin(t * 1.3 + idx * 0.7 + line)
    skycol = (np.array([40, 52, 110.0]) * (1 - k[..., None]) + np.array([22, 24, 70.0]) * k[..., None]) * tw[..., None]
    word = np.floor((np.floor((az + 0.004 * t) / step_x) + line * 17) / 9)                  # whole words on/off
    sparse = ((np.sin(word * 12.9898 + line * 78.233) * 43758.5) % 1.0) < 0.30
    sk = sky & sparse
    chars[sk] = sc[sk]
    col[sk] = skycol[sk] * 0.8
    # moon
    mdir = np.array([np.sin(np.radians(200)) * np.cos(0.42), np.sin(0.42), np.cos(np.radians(200)) * np.cos(0.42)])
    d = np.stack([xw, yw, zw], -1)
    d = d / np.linalg.norm(d, axis=-1, keepdims=True)
    cosang = d @ mdir
    moon = cosang > np.cos(0.085)
    halo = (cosang > np.cos(0.16)) & ~moon & sky
    ring = np.arccos(np.clip(cosang, -1, 1)) / 0.085
    chars[moon] = np.where(ring[moon] < 0.55, codes("@")[0], np.where(ring[moon] < 0.85, codes("O")[0], codes("o")[0]))
    col[moon] = (250, 245, 215)
    chars[halo] = codes(".")[0]
    col[halo] = (150, 150, 140)

    # ground
    gnd = (yw < -0.002)
    tg = np.where(gnd, -pos[1] / np.minimum(yw, -1e-6), np.inf)
    gx = pos[0] + xw * tg
    gz = pos[2] + zw * tg
    dist = tg * np.sqrt(xw ** 2 + yw ** 2 + zw ** 2)
    fog = np.exp(-dist / 13.0)[..., None]
    # soil speckle
    hash_ = (np.floor(gx / 0.07) * 73.1 + np.floor(gz / 0.07) * 19.7)
    speck = (np.sin(hash_) * 43758.5) % 1.0
    soil_c = codes(" .  , . `  ")
    chars[gnd] = soil_c[(speck[gnd] * len(soil_c)).astype(int) % len(soil_c)]
    col[gnd] = (np.array([60, 75, 50.0]) * fog)[gnd]
    # path: the sentence written on the stones, three lanes
    off = gx - path_x(gz)
    onp = gnd & (np.abs(off) < 0.34)
    ptxt = codes(cfg.path_text)
    lane = np.floor((off + 0.34) / 0.23).astype(int)
    pidx = (np.floor((gz + 8) / 0.085).astype(int) + lane * 23) % len(ptxt)
    pch = ptxt[pidx]
    pch = np.where(pch == 32, codes(".")[0], pch)
    chars[onp] = pch[onp]
    col[onp] = (np.array([170, 156, 120.0]) * fog)[onp]
    # pond: rippling ~ and -, with the moon's reflection
    rp = np.hypot(gx - POND[0][0], gz - POND[0][1])
    pond = gnd & (rp < POND[1])
    rip = np.sin(rp * 22 - t * 2.4) + 0.5 * np.sin(gx * 9 + t * 1.3)
    chars[pond] = np.where(rip[pond] > 0.3, codes("~")[0], np.where(rip[pond] > -0.6, codes("-")[0], codes(" ")[0]))
    wcol = np.array([50, 110, 190.0]) * (0.7 + 0.3 * np.clip(rip, -1, 1))[..., None] * fog
    col[pond] = wcol[pond]
    depth[gnd] = dist[gnd]
    return chars, col, depth
