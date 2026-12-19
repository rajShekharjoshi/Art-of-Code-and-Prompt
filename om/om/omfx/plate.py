"""2D artwork drawn into fine masks, turned into embossed metal plates of dots.

Two plates make the medallion:
  OM   - the Devanagari ॐ, set in Noto Sans Devanagari Black and centred
  SUN  - a thick ring with 24 curling flame tongues round it (one piece, like a cut-out)

From each mask's distance field we read:
  - the outline                  (bright edge dots, normals pointing outward)
  - engraved inner contours      (filigree lines following the shape)
  - the medial ridge             (the raised spine of every stroke and flame)
  - a bevel height and normals   (so the plate shades like beaten metal when it turns)
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .geometry import smooth

RES = 0.001                              # model units per mask pixel
EXT = 1.32                               # the masks cover [-EXT, EXT] in x and y
FONT = Path(__file__).resolve().parents[1] / "fonts" / "NotoSansDevanagari-900.ttf"

RING_IN, RING_OUT = 0.80, 0.905          # the solid ring
FLAME_BASE, FLAME_TIP = 0.89, 1.27       # flame tongues grow from the ring out to here
N_FLAMES = 24
OM_HEIGHT = 1.16                         # height of the glyph in model units
OM_CENTRE = (0.0, -0.01)


def size_px():
    n = int(round(2 * EXT / RES))
    return n, n


def to_px(x, y):
    return (x + EXT) / RES, (EXT - y) / RES


def to_model(cols, rows):
    return cols * RES - EXT, EXT - rows * RES


def om_mask():
    W, H = size_px()
    probe = ImageFont.truetype(str(FONT), 1000)
    bb = ImageDraw.Draw(Image.new("L", (10, 10))).textbbox((0, 0), "\u0950", font=probe)
    scale = OM_HEIGHT / RES / (bb[3] - bb[1])
    ft = ImageFont.truetype(str(FONT), int(1000 * scale))
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    bb = d.textbbox((0, 0), "\u0950", font=ft)
    cx, cy = to_px(*OM_CENTRE)
    d.text((cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2), "\u0950", font=ft, fill=255)
    return (np.asarray(img) > 127).astype(np.uint8)


def flame_polygon(k):
    """One flame tongue: a wavy, swirling teardrop from the ring out to its tip."""
    th = k / N_FLAMES * 2 * np.pi
    w = np.pi / N_FLAMES * 0.92                      # half-width of the base (radians)
    t = np.linspace(0, 1, 90)
    swirl = 0.20 * t ** 1.6                          # the tip leans clockwise
    r = FLAME_BASE + (FLAME_TIP - FLAME_BASE) * t
    lead = th - swirl + w * (1 - t) ** 1.25 + 0.035 * np.sin(np.pi * t * 1.6) * (1 - t)
    trail = th - swirl - w * (1 - t) ** 0.7 - 0.07 * np.sin(np.pi * t) * (1 - t) + 0.02 * np.sin(np.pi * t * 2.4) * (1 - t)
    a = np.concatenate([lead, trail[::-1]])
    rr = np.concatenate([r, r[::-1]])
    return np.stack([rr * np.cos(a), rr * np.sin(a)], 1)


def sun_mask():
    W, H = size_px()
    m = np.zeros((H, W), np.uint8)
    c = (int(round(EXT / RES)), int(round(EXT / RES)))
    cv2.circle(m, c, int(RING_OUT / RES), 255, -1, cv2.LINE_AA)
    cv2.circle(m, c, int(RING_IN / RES), 0, -1, cv2.LINE_AA)
    for k in range(N_FLAMES):
        p = flame_polygon(k)
        px = np.stack(to_px(p[:, 0], p[:, 1]), 1)
        cv2.fillPoly(m, [np.round(px * 16).astype(np.int32)], 255, cv2.LINE_AA, shift=4)
    return (m > 127).astype(np.uint8)


class Plate:
    """Distance-field analysis of one mask."""

    def __init__(self, mask, bevel=18.0):
        self.mask = mask
        self.dist = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
        self.h = smooth(self.dist / bevel)
        hb = cv2.GaussianBlur(self.h.astype(np.float32), (0, 0), 3)
        self.gx = cv2.Sobel(hb, cv2.CV_32F, 1, 0, ksize=3) / 8.0
        self.gy = cv2.Sobel(hb, cv2.CV_32F, 0, 1, ksize=3) / 8.0
        dil = cv2.dilate(self.dist, np.ones((5, 5), np.uint8))
        self.ridge = (self.dist >= dil - 1e-3) & (self.dist > 9)
        cs, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        self.contour = np.vstack([c[:, 0, :] for c in cs]).astype(float)      # (col, row)

    def sample(self, rows, cols):
        r = np.clip(np.round(rows).astype(int), 0, self.mask.shape[0] - 1)
        c = np.clip(np.round(cols).astype(int), 0, self.mask.shape[1] - 1)
        return r, c

    def normals(self, rows, cols, side):
        r, c = self.sample(rows, cols)
        k = 9.0
        n = np.stack([-self.gx[r, c] * k * side, self.gy[r, c] * k, np.ones_like(rows) * side], 1)
        return n / np.linalg.norm(n, axis=1, keepdims=True)

    def outward(self, rows, cols):
        r, c = self.sample(rows, cols)
        out = np.stack([-self.gx[r, c], self.gy[r, c], np.zeros(len(r))], 1)
        out[np.linalg.norm(out, axis=1) < 1e-6] = [0, 1, 0]
        return out

    def pick(self, sel, k, rng):
        rows, cols = np.nonzero(sel)
        i = rng.integers(0, len(rows), k)
        return rows[i] + rng.uniform(-0.5, 0.5, k), cols[i] + rng.uniform(-0.5, 0.5, k)
