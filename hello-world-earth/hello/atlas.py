"""Every hello rendered once in its own script (with proper shaping) at four mip sizes, packed into one
texture, and the C drawer for affine word sprites."""
import ctypes as C
import hashlib
import os
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .greetings import F, L

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
LEVELS = (96, 48, 24, 12)


def render_word(text, font, height):
    fp = str(FONTS / font)
    f = ImageFont.truetype(fp, 120, index=1 if fp.endswith(".ttc") else 0, layout_engine=ImageFont.Layout.RAQM)
    bb = f.getbbox(text)
    w, h = bb[2] - bb[0] + 16, bb[3] - bb[1] + 16
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).text((8 - bb[0], 8 - bb[1]), text, font=f, fill=255)
    a = np.asarray(im, np.float32) / 255
    k = height / h
    return cv2.resize(a, (max(2, int(round(w * k))), max(2, int(round(h * k)))), interpolation=cv2.INTER_AREA)


class Atlas:
    def __init__(self, extra=()):
        self.keys = list(L) + [k for k, _, _ in extra]
        words = [render_word(L[k][1], F[L[k][2]], LEVELS[0]) for k in L] + [render_word(t, f, LEVELS[0]) for _, t, f in extra]
        tiles = []
        for i, w in enumerate(words):
            for lv, hgt in enumerate(LEVELS):
                img = w if lv == 0 else cv2.resize(w, (max(2, int(round(w.shape[1] * hgt / LEVELS[0]))), hgt), interpolation=cv2.INTER_AREA)
                tiles.append((i, lv, np.pad(img, 1)))
        AW = 4096
        x = y = shelf = 0
        rects = {}
        for i, lv, img in sorted(tiles, key=lambda t: -t[2].shape[0]):
            h, w = img.shape
            if x + w > AW:
                x, y, shelf = 0, y + shelf, 0
            rects[(i, lv)] = (x, y, w, h)
            x += w
            shelf = max(shelf, h)
        atlas = np.zeros((y + shelf, AW), np.float32)
        for i, lv, img in tiles:
            x0, y0, w, h = rects[(i, lv)]
            atlas[y0:y0 + h, x0:x0 + w] = img
        self.atlas = np.ascontiguousarray(atlas)
        self.rect = np.zeros((len(words), len(LEVELS), 4), np.float32)
        for (i, lv), r in rects.items():
            self.rect[i, lv] = r
        self.index = {k: i for i, k in enumerate(self.keys)}
        self._lib = None

    def lib(self):
        if self._lib is None:
            src = Path(__file__).resolve().parent / "c" / "sprites.c"
            tag = hashlib.sha1(src.read_bytes()).hexdigest()[:10]
            cache = Path(os.environ.get("HELLO_CACHE", Path.home() / ".cache" / "hello_earth"))
            cache.mkdir(parents=True, exist_ok=True)
            so = cache / f"sprites_{tag}{'.dll' if os.name == 'nt' else '.so'}"
            if not so.exists():
                cmd = ["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", str(src), "-o", str(so), "-lm"]
                try:
                    subprocess.run(cmd, check=True, capture_output=True)
                except subprocess.CalledProcessError:
                    subprocess.run([c for c in cmd if c not in ("-fopenmp", "-march=native")], check=True)
            lib = C.CDLL(str(so))
            lib.draw.argtypes = [C.c_int, C.c_int, C.c_int, C.c_void_p, C.c_void_p, C.c_int, C.c_int, C.c_void_p]
            self._lib = lib
        return self._lib

    def draw(self, out, x, y, ux, uy, vx, vy, text_px, rgb, word):
        """ux..vy: screen vectors of one unit of text height (along / down the text), in pixels.
        text_px: on-screen text height used to choose the mip level."""
        n = len(x)
        if n == 0:
            return
        lvl = np.zeros(n, np.int32)
        for lv in range(1, len(LEVELS)):
            lvl = np.where(text_px <= LEVELS[lv] * 1.05, lv, lvl)
        per = 1.0 / np.array(LEVELS, np.float32)[lvl]           # text heights per atlas pixel
        r = self.rect[word, lvl]
        spr = np.zeros((n, 14), np.float32)
        spr[:, 0], spr[:, 1] = x, y
        spr[:, 2], spr[:, 3], spr[:, 4], spr[:, 5] = ux * per, uy * per, vx * per, vy * per
        spr[:, 6:9] = rgb
        spr[:, 9:13] = r
        H, W = out.shape[:2]
        self.lib().draw(W, H, n, spr.ctypes.data, self.atlas.ctypes.data, self.atlas.shape[1], self.atlas.shape[0], out.ctypes.data)
