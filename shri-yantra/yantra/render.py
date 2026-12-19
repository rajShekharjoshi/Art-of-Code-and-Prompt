"""Clean dot renderer: every dot is a small round soft disc; nothing is smeared or accumulated
into blobs, because the dots were placed with even spacing in the first place.

Dots are splatted with bilinear weights (sub-pixel exact), a light Gaussian makes them round,
a soft tone curve keeps colours from clipping, and a quarter-size bloom adds a gentle glow.
"""
import cv2
import numpy as np


class Renderer:
    def __init__(self, width, height, theme, glow=0.6):
        self.W, self.H = width, height
        self.glow = glow
        self.set_theme(theme)

    def set_theme(self, theme):
        W, H = self.W, self.H
        top, mid = (np.array(c, np.float32) for c in theme["bg"])
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.hypot((xx - W / 2) / (W * 0.65), (yy - H * 0.47) / (W * 0.65))
        k = np.clip(1 - r, 0, 1)[..., None] ** 1.6
        self.bg = top + (mid - top) * k                                     # a soft radial pool of light
        self.bg *= (1 - 0.25 * np.clip(r - 0.6, 0, 1))[..., None]

    def splat(self, xy, rgb, alpha, size):
        """xy pixels (N,2), rgb 0..255 (N,3), alpha (N,), size ~1 (N,). Returns float image."""
        W, H = self.W, self.H
        acc = np.zeros((H * W, 3), np.float32)
        big = size > 1.35
        for sel, spread in ((~big, 0.0), (big, 0.6)):                       # big dots: a 2x2 cluster of splats
            if not sel.any():
                continue
            P, C, A = xy[sel], rgb[sel], alpha[sel]
            offs = [(0, 0)] if spread == 0 else [(-spread, -spread), (spread, -spread), (-spread, spread), (spread, spread)]
            for ox, oy in offs:
                x, y = P[:, 0] + ox, P[:, 1] + oy
                x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
                fx, fy = x - x0, y - y0
                for dx, dy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
                    xi, yi = x0 + dx, y0 + dy
                    ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
                    idx = yi[ok] * W + xi[ok]
                    wt = (w * A / len(offs))[ok]
                    for ch in range(3):
                        acc[:, ch] += np.bincount(idx, wt * C[ok, ch], minlength=H * W)
        return acc.reshape(H, W, 3)

    def render(self, xy, rgb, alpha, size, flash=0.0):
        img = self.splat(xy, rgb, alpha, size)
        img = cv2.GaussianBlur(img, (0, 0), 0.75) * 2.6                      # round, soft dots
        lit = 255.0 * (1.0 - np.exp(-img / 255.0 * 1.15))                     # gentle tone curve, no clipping
        if self.glow > 0:
            small = cv2.resize(lit, (self.W // 4, self.H // 4), interpolation=cv2.INTER_AREA)
            small = cv2.GaussianBlur(small, (0, 0), 5.0) + 0.6 * cv2.GaussianBlur(small, (0, 0), 14.0)
            lit = lit + self.glow * (1 + flash) * cv2.resize(small, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        out = self.bg + lit * (1 - np.clip(lit / 900.0, 0, 0.3))
        return np.clip(out, 0, 255).astype(np.uint8)
