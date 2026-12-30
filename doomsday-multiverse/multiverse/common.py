"""Shared constants, C-kernel loading and post-processing (tone map, bloom, grain)."""
import ctypes as C
import hashlib
import os
import subprocess
from pathlib import Path

import cv2
import numpy as np

W, H, FPS = 1080, 1920, 30
ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
CDIR = Path(__file__).resolve().parent / "c"
F = C.c_float


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def seg(t, a, b):
    return float(smooth((t - a) / max(b - a, 1e-6)))


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def look_at(pos, tgt, roll=0.0):
    pos, tgt = np.asarray(pos, float), np.asarray(tgt, float)
    fwd = unit(tgt - pos)
    right = unit(np.cross(fwd, [0, 1, 0]))
    up = np.cross(right, fwd)
    if roll:
        c, s = np.cos(roll), np.sin(roll)
        right, up = right * c + up * s, -right * s + up * c
    return pos, right, up, fwd


# ------------------------------------------------------------------ C kernels
_libs = {}


def lib(name):
    if name in _libs:
        return _libs[name]
    src = CDIR / f"{name}.c"
    code = src.read_bytes() + (CDIR / "noise.h").read_bytes()
    tag = hashlib.sha1(code).hexdigest()[:10]
    cache = Path(os.environ.get("MULTIVERSE_CACHE", Path.home() / ".cache" / "multiverse"))
    cache.mkdir(parents=True, exist_ok=True)
    so = cache / f"{name}_{tag}{'.dll' if os.name == 'nt' else '.so'}"
    if not so.exists():
        cmd = ["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", str(src), "-o", str(so), "-lm"]
        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as e:
            if "fopenmp" in (e.stderr or "") or "march" in (e.stderr or ""):
                cmd = [c for c in cmd if c not in ("-fopenmp", "-march=native")]
                subprocess.run(cmd, check=True)
            else:
                raise RuntimeError(e.stderr)
    _libs[name] = C.CDLL(str(so))
    return _libs[name]


def fptr(a):
    return a.ctypes.data_as(C.POINTER(C.c_float))


def farr(vals):
    vals = np.ascontiguousarray(np.asarray(vals, np.float32).ravel())
    return vals


# ------------------------------------------------------------------ post
def aces(x):
    x = np.maximum(x, 0)
    return np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)


def to8(lin, exposure=1.0):
    """Linear HDR -> sRGB uint8 with an ACES curve."""
    m = aces(lin * exposure)
    return (np.power(m, 1 / 2.2) * 255 + 0.5).astype(np.uint8)


def bloom(img8, thresh=200, strength=0.6, radii=(3, 10, 28)):
    """Soft glow from the bright parts (uint8 in, uint8 out), blurred at quarter size."""
    h, w = img8.shape[:2]
    f = img8.astype(np.float32)
    lum = f.max(axis=2)
    b = f * np.clip((lum - thresh) / (255 - thresh + 1e-6), 0, 1)[..., None]
    small = cv2.resize(b, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    acc = np.zeros_like(small)
    for i, r in enumerate(radii):
        acc += cv2.GaussianBlur(small, (0, 0), r / 4 * (w / 1080) * 4 / 4 + 0.6) * (0.55 ** i)
    acc = cv2.resize(acc, (w, h), interpolation=cv2.INTER_LINEAR)
    return np.clip(f + acc * strength, 0, 255).astype(np.uint8)


def bloom_lin(lin, thresh=1.0, strength=0.5, radii=(4, 14, 40)):
    """Glow on linear HDR before tone mapping."""
    h, w = lin.shape[:2]
    b = np.maximum(lin - thresh, 0)
    small = cv2.resize(b, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    acc = np.zeros_like(small)
    s = w / 1080
    for i, r in enumerate(radii):
        acc += cv2.GaussianBlur(small, (0, 0), max(r * s / 4, 0.6)) * (0.6 ** i)
    return lin + cv2.resize(acc, (w, h), interpolation=cv2.INTER_LINEAR) * strength


_grain = {}


def grain(img8, t, amount=5.0):
    h, w = img8.shape[:2]
    key = (h, w)
    if key not in _grain:
        rng = np.random.default_rng(3)
        _grain[key] = [rng.normal(0, 1, (h // 2, w // 2)).astype(np.float32) for _ in range(6)]
    g = _grain[key][int(t * 24) % 6]
    g = cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR)
    return np.clip(img8.astype(np.float32) + g[..., None] * amount, 0, 255).astype(np.uint8)


_vig = {}


def vignette(img8, k=0.45):
    h, w = img8.shape[:2]
    key = (h, w, k)
    if key not in _vig:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.sqrt(((xx - w / 2) / (w * 0.72)) ** 2 + ((yy - h / 2) / (h * 0.62)) ** 2)
        _vig[key] = (1 - k * np.clip(r - 0.35, 0, 1) ** 1.6)[..., None].astype(np.float32)
    return (img8.astype(np.float32) * _vig[key]).astype(np.uint8)


def chroma(img8, amount=1.5):
    """Lens chromatic aberration: red scaled out, blue scaled in, from the centre."""
    if amount <= 0:
        return img8
    h, w = img8.shape[:2]
    out = img8.copy()
    for ch, s in ((0, 1 + amount / 1000), (2, 1 - amount / 1000)):
        M = np.array([[s, 0, (1 - s) * w / 2], [0, s, (1 - s) * h / 2]], np.float32)
        out[..., ch] = cv2.warpAffine(img8[..., ch], M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return out
