"""The quote: ink dust blows in from the right and gathers into the words, then crisp text settles."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import palette as P

FONT_DIR = Path(__file__).resolve().parents[1] / "fonts"


def load_font(path, size):
    for p in [path, FONT_DIR / "Cardo-Italic.ttf", "georgiai.ttf", "Georgia Italic.ttf", "DejaVuSerif-Italic.ttf"]:
        if not p:
            continue
        try:
            return ImageFont.truetype(str(p), size)
        except OSError:
            continue
    return ImageFont.load_default()


class Quote:
    def __init__(self, cfg, rng):
        W, H = cfg.width, cfg.height
        self.on = bool(cfg.quote.strip())
        self.start = cfg.quote_at
        if not self.on:
            return
        lines = [l.strip() for l in cfg.quote.split("|") if l.strip()]
        size = int(W * 0.076)
        font = load_font(cfg.font, size)
        img = Image.new("RGB", (W, H), (0, 0, 0))
        mask = Image.new("L", (W, H), 0)
        dr, dm = ImageDraw.Draw(img), ImageDraw.Draw(mask)
        right = int(W * 0.84)                    # right-aligned, centre-right of the frame (clear of the trunk)
        lh = int(size * 1.22)
        top = int(H * 0.36) - (len(lines) * lh) // 2
        for i, line in enumerate(lines):
            last = i == len(lines) - 1 and len(lines) > 1
            col = P.SCARF if last else P.INK
            w = dr.textlength(line, font=font)
            xy = (right - w, top + i * lh)
            dr.text(xy, line, font=font, fill=col)
            dm.text(xy, line, font=font, fill=255)
        # thin brush rule under the quote
        ry = top + len(lines) * lh + int(size * 0.25)
        dm.line([(right - int(W * 0.22), ry), (right, ry)], fill=170, width=max(1, W // 540))
        dr.line([(right - int(W * 0.22), ry), (right, ry)], fill=P.INK, width=max(1, W // 540))
        self.col = np.asarray(img, np.float32)
        self.mask = np.asarray(mask, np.float32) / 255.0
        ys, xs = np.nonzero(self.mask > 0.5)
        k = min(len(xs), int(2600 * (W / 540) ** 0.5))
        pick = rng.choice(len(xs), k, replace=False)
        self.tx, self.ty = xs[pick].astype(float), ys[pick].astype(float)
        self.tcol = self.col[ys[pick], xs[pick]]
        self.sx = self.tx + rng.uniform(0.25, 0.75, k) * W
        self.sy = self.ty + rng.normal(0, 0.12, k) * H
        self.delay = rng.uniform(0, 0.9, k) + (self.tx - self.tx.min()) / W * 0.6
        self.orange = rng.random(k) < 0.35
        self.ph = rng.uniform(0, 2 * np.pi, k)

    def draw(self, R, img, t):
        if not self.on or t < self.start:
            return
        s = t - self.start
        # dust gathering
        q = np.clip((s - self.delay) / 1.4, 0, 1)
        e = 1 - (1 - q) ** 3
        x = self.sx + (self.tx - self.sx) * e + 18 * (1 - e) * np.sin(2.0 * t + self.ph) * (R.W / 1080)
        y = self.sy + (self.ty - self.sy) * e + 40 * (1 - e) * np.sin(1.3 * t + self.ph) * (R.W / 1080)
        fade = np.clip(1 - (s - 2.4) / 1.0, 0, 1)
        al = np.clip(s * 2, 0, 1) * fade * (0.35 + 0.5 * q)
        col = np.where(self.orange[:, None] & (q[:, None] < 0.95), np.asarray(P.EMBER, np.float32), self.tcol)
        R.composite(img, x, y, al, col.astype(np.float32), np.where(self.orange, 2.0, 1.0), ink=2.0)
        # crisp words settle in
        a = np.clip((s - 1.7) / 1.0, 0, 1)
        if a > 0:
            m = (self.mask * a)[..., None]
            img += (self.col - img) * m
