"""The Earth underneath the words: an equirectangular surface (oceans with shallow shelves, deserts, forests,
tundra, ice, faint borders), a cloud layer, and a per-pixel shaded globe with sun glint, night side,
atmosphere and the golden wave of hellos."""
from pathlib import Path

import cv2
import numpy as np

from .geo import country_map, decode_topojson  # noqa: F401

CACHE = Path(__file__).resolve().parent.parent / "data" / "country_map.npz"


def load_map():
    if CACHE.exists():
        z = np.load(CACHE, allow_pickle=True)
        return z["lab"], list(z["names"])
    lab, names = country_map()
    np.savez_compressed(CACHE, lab=lab.astype(np.uint8), names=np.array(names, object))
    return lab, names


def wrap_noise(h, w, cells, rng, octaves=6):
    """Fractal noise that wraps around in longitude."""
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gw = max(4, int(cells * 2 ** o))
        gh = max(3, gw // 2)
        g = rng.random((gh, gw)).astype(np.float32)
        g = np.pad(g, ((0, 0), (2, 2)), mode="wrap")
        r = cv2.resize(g, (int(w * (gw + 4) / gw), h), interpolation=cv2.INTER_CUBIC)
        x0 = int(w * 2 / gw)
        out += r[:, x0:x0 + w] * amp
        tot += amp
        amp *= 0.55
    return out / tot


def box(lat, lon, la0, la1, lo0, lo1, soft=4.0):
    a = np.clip((lat - la0) / soft, 0, 1) * np.clip((la1 - lat) / soft, 0, 1)
    b = np.clip((lon - lo0) / soft, 0, 1) * np.clip((lo1 - lon) / soft, 0, 1)
    return a * b


def textures(W=2048, H=1024, seed=4):
    lab, names = load_map()
    rng = np.random.default_rng(seed)
    land = cv2.resize((lab > 0).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
    labs = cv2.resize(lab, (W, H), interpolation=cv2.INTER_NEAREST)
    lat = (90 - (np.arange(H) + 0.5) / H * 180)[:, None] * np.ones((1, W))
    lon = ((np.arange(W) + 0.5) / W * 360 - 180)[None, :] * np.ones((H, 1))
    n1 = wrap_noise(H, W, 24, rng)
    n2 = wrap_noise(H, W, 80, rng)
    # deserts
    arid = np.zeros((H, W), np.float32)
    for la0, la1, lo0, lo1 in ((15, 32, -17, 35), (14, 32, 35, 60), (24, 36, 55, 75), (37, 47, 90, 118), (-32, -18, 115, 145),
                               (-28, -19, 15, 26), (-28, -17, -71, -67), (28, 38, -118, -103), (36, 45, 55, 70)):
        arid = np.maximum(arid, box(lat, lon, la0 - 4, la1 + 4, lo0 - 4, lo1 + 4, 9))
    arid = np.clip((arid * (0.4 + 1.2 * n1) - 0.25) * 1.8, 0, 1)
    forest = np.clip(1 - np.abs(lat) / 25, 0, 1) * 0.9 + box(lat, lon, 48, 66, -170, 180, 6) * 0.7
    forest = np.clip(forest * (1 - arid) * (0.6 + 0.8 * n2), 0, 1)
    sand = np.array([0.42, 0.30, 0.17])
    green = np.array([0.035, 0.075, 0.030])
    grass = np.array([0.14, 0.15, 0.075])
    tundra = np.array([0.28, 0.27, 0.22])
    ice = np.array([0.78, 0.83, 0.90])
    col = grass * (1 - forest[..., None]) + green * forest[..., None]
    col = col * (1 - arid[..., None]) + sand * arid[..., None]
    tun = np.clip((np.abs(lat) - 52 + 8 * (n1 - 0.5)) / 10, 0, 1)[..., None]
    col = col * (1 - tun) + (col * 0.5 + tundra * 0.5) * tun
    icy = np.clip((np.abs(lat) - 70 + 10 * (n2 - 0.5)) / 6, 0, 1) * 0.8
    gl = np.zeros((H, W), bool)
    for i, nm in enumerate(names):
        if nm in ("Greenland", "Antarctica"):
            gl |= labs == i
    icy = np.maximum(icy, gl * 0.95)
    col = col * (1 - icy[..., None]) + ice * icy[..., None]
    ridge = 1 - np.abs(2 * wrap_noise(H, W, 40, rng, 6) - 1)
    col *= (0.55 + 0.6 * n2 + 0.35 * ridge ** 3)[..., None]
    # oceans: deep blue, lighter over the shelves near coasts
    shelf = cv2.GaussianBlur(land, (0, 0), 6)
    deep = np.array([0.003, 0.010, 0.032]) * (0.85 + 0.3 * n1[..., None])
    ocean = deep * (1 - shelf[..., None]) + np.array([0.008, 0.045, 0.070]) * shelf[..., None]
    alb = ocean * (1 - land[..., None]) + col * land[..., None]
    # borders: where neighbouring labels differ on land
    e = np.zeros((H, W), np.float32)
    e[:, 1:] += (labs[:, 1:] != labs[:, :-1]) & (labs[:, 1:] > 0) & (labs[:, :-1] > 0)
    e[1:, :] += (labs[1:, :] != labs[:-1, :]) & (labs[1:, :] > 0) & (labs[:-1, :] > 0)
    borders = cv2.GaussianBlur(np.clip(e, 0, 1), (0, 0), 0.7)
    # clouds: banded fractal noise
    c = wrap_noise(H, W, 22, rng, 7)
    c2 = wrap_noise(H, W, 90, rng, 5)
    # warp along latitude so clouds stretch into streaks like real weather bands
    sh = (cv2.GaussianBlur(c2, (0, 0), 3) - 0.5) * W * 0.03
    xs = (np.arange(W)[None, :] + sh).astype(np.float32) % W
    ys = np.repeat(np.arange(H)[:, None], W, 1).astype(np.float32)
    c = cv2.remap(c * 0.7 + c2 * 0.3, xs, ys, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    band = 0.55 + 0.25 * np.cos(np.radians(lat) * 6) + 0.2 * np.cos(np.radians(lat) * 2)
    clouds = np.clip((c * band - 0.36) / 0.20, 0, 1) ** 1.6 * 0.9
    return dict(alb=alb.astype(np.float32), land=land.astype(np.float32), borders=borders.astype(np.float32),
                clouds=clouds.astype(np.float32), W=W, H=H)


def rot(lat_c, lon_c, roll=0.0):
    """World <- local rotation that turns (lat_c, lon_c) to face the camera (+z)."""
    a, b = np.radians(lat_c), np.radians(-lon_c)
    Ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    Rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    c, s = np.cos(roll), np.sin(roll)
    Rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    return Rz @ Rx @ Ry


def local_xyz(lat, lon):
    la, lo = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(la) * np.sin(lo), np.sin(la), np.cos(la) * np.cos(lo)], -1)
