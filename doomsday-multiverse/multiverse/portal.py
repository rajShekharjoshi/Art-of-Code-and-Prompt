"""Scene 4: flying through the portal between realities.

Technique: a per-pixel procedural shader in C (portal.c), the kind of maths a GPU fragment shader runs:
the screen is mapped onto an endless tube with domain-warped plasma walls, rings and streaks. Windows on
the walls show four other worlds, each painted procedurally here (twin-sun desert, ringed-giant ocean,
aurora ice world, burning city). Then a zoom blur, chromatic aberration and bloom.
"""
import ctypes as C

import cv2
import numpy as np

from .common import H, W, bloom_lin, chroma, grain, lib, seg, to8, vignette

F = C.c_float


class TP(C.Structure):
    _fields_ = [("W", C.c_int), ("H", C.c_int), ("t", F), ("travel", F), ("roll", F), ("cx", F), ("cy", F),
                ("exit_glow", F), ("intro", F), ("tw", C.c_int), ("th", C.c_int), ("ntex", C.c_int)]


def noise2(h, w, scale, rng, octaves=5):
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gh, gw = max(2, int(h / scale * 2 ** o)), max(2, int(w / scale * 2 ** o))
        g = rng.random((gh, gw)).astype(np.float32)
        out += cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC) * amp
        tot += amp
        amp *= 0.5
    return out / tot


def worlds(tw=384, th=256, seed=5):
    """Four other realities, painted with gradients, noise ridgelines, glows and reflections."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:th, 0:tw].astype(np.float32)
    v = yy / th
    u = xx / tw
    imgs = []

    def glow(cx, cy, r):
        return np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r)))

    # 1. desert under twin suns
    sky = np.stack([1.0 - 0.3 * v, 0.55 - 0.25 * v, 0.35 - 0.2 * v], -1) * (0.6 + 0.4 * v[..., None])
    img = sky.copy()
    for cx, cy, r, c in ((tw * 0.32, th * 0.30, 14, (1.0, 0.9, 0.6)), (tw * 0.62, th * 0.22, 9, (1.0, 0.7, 0.5))):
        img += glow(cx, cy, r)[..., None] * 4 * np.array(c) + glow(cx, cy, r * 5)[..., None] * 0.5 * np.array(c)
    n = noise2(th, tw, 60, rng)
    for k, base in enumerate((0.62, 0.72, 0.84)):
        ridge = base + 0.08 * np.sin(u * (6 + k * 3) + k) + 0.05 * (n - 0.5)
        m = v > ridge
        shade = 0.25 + 0.5 * (1 - k * 0.25) * (0.6 + 0.4 * np.sin(u * 40 + v * 30 * (k + 1)) ** 2)
        img[m] = np.array([0.85, 0.48, 0.25]) * shade[m][:, None] * (0.6 + 0.2 * k)
    imgs.append(img)
    # 2. ocean world under a ringed giant
    img = np.stack([0.02 + 0.1 * v, 0.04 + 0.15 * v, 0.12 + 0.25 * v], -1)
    stars = (rng.random((th, tw)) > 0.996) * (v < 0.5)
    img += stars[..., None] * 1.5
    px, py, pr = tw * 0.55, th * 0.18, th * 0.42
    d = np.sqrt((xx - px) ** 2 + (yy - py) ** 2)
    planet = d < pr
    lit = np.clip(((xx - px) * -0.6 + (yy - py) * 0.5) / pr + 0.6, 0, 1)
    bands = 0.6 + 0.4 * np.sin((yy - py) / pr * 14 + noise2(th, tw, 30, rng) * 3)
    img[planet] = (np.array([0.75, 0.55, 0.38]) * (bands * lit)[..., None])[planet]
    ring = np.abs((yy - py) - (xx - px) * 0.18) < (2.5 + 0.004 * np.abs(xx - px)) * (np.abs(xx - px) < pr * 1.9) * 3
    ring &= ~(planet & ((yy - py) - (xx - px) * 0.18 < 0))
    img[ring] = np.array([0.9, 0.8, 0.65]) * 0.9
    sea = v > 0.62
    refl = img[np.clip((2 * 0.62 * th - yy).astype(int), 0, th - 1), xx.astype(int)]
    wave = 0.6 + 0.4 * np.sin(yy * 1.7 + noise2(th, tw, 8, rng) * 6)
    img[sea] = (refl * 0.55 * wave[..., None] + np.array([0.0, 0.05, 0.1]))[sea]
    imgs.append(img)
    # 3. ice world under the aurora
    img = np.stack([0.01 + 0.02 * v, 0.03 + 0.06 * v, 0.08 + 0.12 * v], -1)
    curtain = (np.sin(u * 9 + np.sin(u * 3) * 2 + v * 3) * 0.5 + 0.5) ** 3 * np.exp(-((v - 0.3) / 0.18) ** 2)
    rays = 0.6 + 0.4 * np.sin(u * 140) ** 2
    img += (curtain * rays)[..., None] * np.array([0.2, 1.4, 0.7])
    img += (rng.random((th, tw)) > 0.997)[..., None] * 1.2
    n = noise2(th, tw, 25, rng)
    spires = v > 0.55 + 0.25 * (np.abs(np.sin(u * 23 + n * 4)) ** 0.3) * (n > 0.45)
    base = v > 0.78 + 0.03 * np.sin(u * 12)
    ice = spires | base
    img[ice] = (np.array([0.45, 0.65, 0.8]) * (0.4 + 0.6 * n[..., None]) * (0.5 + 0.5 * (1 - v[..., None])))[ice]
    imgs.append(img)
    # 4. a city burning under a red sky
    img = np.stack([0.9 - 0.4 * v, 0.18 - 0.1 * v, 0.06 + 0.0 * v], -1) * 0.8
    smoke = noise2(th, tw, 40, rng)
    img *= (0.5 + 0.7 * smoke)[..., None]
    sky_line = np.zeros(tw)
    x = 0
    while x < tw:
        bw = rng.integers(10, 34)
        sky_line[x:x + bw] = rng.uniform(0.35, 0.8)
        x += bw
    bld = v > sky_line[None, :]
    img[bld] = 0.04
    win = bld & ((xx % 6) < 2) & ((yy % 8) < 3) & (rng.random((th, tw)) > 0.55)
    img[win] = np.array([1.0, 0.55, 0.2]) * 1.2
    fire = np.exp(-((v - 0.85) / 0.08) ** 2) * (noise2(th, tw, 12, rng) > 0.5)
    img += fire[..., None] * np.array([2.0, 0.7, 0.1])
    imgs.append(img)
    return np.ascontiguousarray(np.clip(np.stack(imgs), 0, 6).astype(np.float32))


class Portal:
    DUR = 6.6

    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.s = w / 1080
        self.lib = lib("portal")
        self.lib.render.argtypes = [C.POINTER(TP), C.c_void_p, C.c_void_p]
        self.tex = worlds()
        self.out = np.zeros((h, w, 3), np.float32)

    def raw(self, t):
        """Linear render at scene time t (t < 0: seen through the opening clock)."""
        p = TP()
        p.W, p.H, p.t = self.w, self.h, t
        tt = t + 4.0
        p.travel = 0.9 * tt + 0.12 * max(tt, 0) ** 2.2
        p.roll = 0.18 * np.sin(t * 0.6) + 0.06 * t
        p.cx = self.w / 2 + np.sin(t * 0.9) * 45 * self.s
        p.cy = self.h * 0.5 + np.cos(t * 0.7) * 60 * self.s
        p.exit_glow = seg(t, self.DUR - 0.9, self.DUR)
        p.intro = 1.0
        p.tw, p.th, p.ntex = self.tex.shape[2], self.tex.shape[1], self.tex.shape[0]
        self.lib.render(C.byref(p), self.tex.ctypes.data, self.out.ctypes.data)
        img = self.out.copy()
        # zoom blur: speed
        k = 0.003 + 0.006 * seg(t, 0, self.DUR)
        acc = img.copy()
        for i, s in enumerate((1 + k, 1 + 2 * k, 1 + 3 * k)):
            M = np.array([[s, 0, (1 - s) * p.cx], [0, s, (1 - s) * p.cy]], np.float32)
            acc += cv2.warpAffine(img, M, (self.w, self.h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * (0.8 - 0.2 * i)
        return acc / (1 + 0.8 + 0.6 + 0.4)

    def frame8(self, t):
        img = bloom_lin(self.raw(t), thresh=1.2, strength=0.45)
        out = to8(img, 0.95)
        return out

    def frame(self, t):
        out = chroma(self.frame8(t), 3.0)
        out = vignette(out, 0.4)
        return grain(out, t, 4.0)
