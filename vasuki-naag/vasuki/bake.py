"""Light that does not change while the reel plays, worked out once per particle:
ambient occlusion (how buried a point is between coils and hoods) and the key light's shadow."""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def ambient_occlusion(P, N, cell=10.0, k=0.020):
    lo = P.min(0) - 120
    hi = P.max(0) + 120
    shape = np.ceil((hi - lo) / cell).astype(int) + 1
    idx = ((P - lo) / cell).astype(int)
    grid = np.zeros(shape, np.float32)
    np.add.at(grid, (idx[:, 0], idx[:, 1], idx[:, 2]), 1.0)
    grid *= 1.0 / grid.max() * 40
    g1 = gaussian_filter(grid, 1.6)
    g2 = gaussian_filter(grid, 4.0)

    def sample(g, Q):
        c = ((Q - lo) / cell).T
        return map_coordinates(g, c, order=1, mode="constant")

    o1 = sample(g1, P + N * 26)
    o2 = sample(g2, P + N * 70)
    ao = 1 - k * (o1 * 1.0 + o2 * 3.0)
    # the floor: coils are darker where they meet the stone
    floor = np.exp(-np.maximum(P[:, 1], 0) / 55.0) * np.clip(0.4 - N[:, 1], 0, 1)
    ao = ao * (1 - 0.75 * floor)
    return np.clip(ao, 0.18, 1.0).astype(np.float32)


def shadow(P, L, cell=3.0, bias=7.0, soft=2):
    L = unit(np.asarray(L, float))
    a = unit(np.cross(L, [0, 0, 1.0]) if abs(L[2]) < 0.9 else np.cross(L, [1.0, 0, 0]))
    b = np.cross(L, a)
    u, v, d = P @ a, P @ b, P @ L
    iu = ((u - u.min()) / cell).astype(int) + soft + 1
    iv = ((v - v.min()) / cell).astype(int) + soft + 1
    sm = np.full((iu.max() + soft + 2, iv.max() + soft + 2), -1e9, np.float32)
    np.maximum.at(sm, (iu, iv), d.astype(np.float32))
    lit = np.zeros(len(P), np.float32)
    cnt = 0
    for du in range(-soft, soft + 1):
        for dv in range(-soft, soft + 1):
            lit += (d >= sm[iu + du, iv + dv] - bias - 0.6 * cell * np.hypot(du, dv)).astype(np.float32)
            cnt += 1
    s = lit / cnt
    return np.clip(s * 1.15 - 0.15, 0, 1).astype(np.float32)


def smooth_field(P, val, cell=6.0, sigma=1.0):
    """Average a per-particle value over its 3D neighbourhood (removes salt-and-pepper edges)."""
    lo = P.min(0) - 3 * cell
    idx = ((P - lo) / cell).astype(int)
    shape = idx.max(0) + 3
    s = np.zeros(shape, np.float32)
    c = np.zeros(shape, np.float32)
    np.add.at(s, (idx[:, 0], idx[:, 1], idx[:, 2]), val)
    np.add.at(c, (idx[:, 0], idx[:, 1], idx[:, 2]), 1.0)
    s = gaussian_filter(s, sigma)
    c = gaussian_filter(c, sigma)
    q = ((P - lo) / cell - 0.5).T
    a = map_coordinates(s, q, order=1, mode="nearest")
    b = map_coordinates(c, q, order=1, mode="nearest")
    return np.clip(a / np.maximum(b, 1e-6), 0, 1).astype(np.float32)


def bake(d, L1):
    d["ao"] = ambient_occlusion(d["P1"], d["N"])
    sh = shadow(d["P1"], L1)
    # smooth only within each part so thin hoods don't borrow light from the other side
    out = sh.copy()
    for pid in np.unique(d["part"]):
        m = d["part"] == pid
        if m.sum() > 200:
            out[m] = smooth_field(d["P1"][m], sh[m], cell=5.0, sigma=0.9)
    d["sh"] = out
    return d
