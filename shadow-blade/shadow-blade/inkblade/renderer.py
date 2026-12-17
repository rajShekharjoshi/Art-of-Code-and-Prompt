"""Colour stipple renderer on paper.

Dots are splatted (bilinear, scaled with resolution) into an alpha buffer and a colour
buffer.  Coverage = 1 - exp(-ink * alpha), and the paper underneath is mixed towards the
dots' average colour by that coverage.  Each layer is composited over the previous one,
so the sword arm really passes in front of the coat.  Only the bounding box of each
layer is touched, which keeps 1080x1920 fast.
"""
import numpy as np

_f = np.float32


class Renderer:
    def __init__(self, cfg):
        self.cfg = cfg
        self.W, self.H = cfg.width, cfg.height
        self.S = self.W / 2.0                                  # pixels per world unit (width = 2 units)
        self.cx, self.cy = self.W / 2.0, self.H / 2.0
        self.k = max(1, int(round(self.W / 540)))              # dot unit in pixels

    # world -> pixels (with camera zoom and shake)
    def to_px(self, pos, cam=(1.0, 0.0, 0.0)):
        z, dx, dy = cam
        return self.cx + pos[:, 0] * self.S * z + dx, self.cy - pos[:, 1] * self.S * z + dy

    def composite(self, img, x, y, alpha, col, size, ink=None):
        """Splat dots at pixel coords (x, y) and composite them over img (H, W, 3 float32)."""
        if len(x) == 0:
            return
        ink = self.cfg.ink if ink is None else ink
        k = self.k
        pad = 3 * k + 2
        keep = (alpha > 0.004) & (x > -pad) & (x < self.W + pad) & (y > -pad) & (y < self.H + pad)
        if not keep.any():
            return
        x, y, alpha, col, size = x[keep], y[keep], alpha[keep], col[keep], size[keep]
        x0 = max(0, int(x.min()) - pad); x1 = min(self.W, int(x.max()) + pad + 1)
        y0 = max(0, int(y.min()) - pad); y1 = min(self.H, int(y.max()) + pad + 1)
        tw, th = x1 - x0 + 2 * pad, y1 - y0 + 2 * pad
        X = np.clip(x - x0 + pad, 3 * k, tw - 3 * k - 2)
        Y = np.clip(y - y0 + pad, 3 * k, th - 3 * k - 2)
        xi, yi = np.floor(X), np.floor(Y)
        fx, fy = (X - xi).astype(_f), (Y - yi).astype(_f)
        base = yi.astype(np.int64) * tw + xi.astype(np.int64)
        a = alpha.astype(_f)

        idx, w = [], []
        for oy in range(k):
            for ox in range(k):
                o = oy * tw + ox
                idx += [base + o, base + o + 1, base + o + tw, base + o + tw + 1]
                w += [a * (1 - fx) * (1 - fy), a * fx * (1 - fy), a * (1 - fx) * fy, a * fx * fy]
        cols = [col] * len(idx)
        big = size >= 1.5
        if big.any():
            ib, ab, cb = base[big], a[big] * 0.5, col[big]
            for off in (k, -k, k * tw, -k * tw):
                idx.append(ib + off); w.append(ab); cols.append(cb)
        huge = size >= 2.5
        if huge.any():
            ib, ab, cb = base[huge], a[huge] * 0.35, col[huge]
            for off in (k + k * tw, k - k * tw, -k + k * tw, -k - k * tw):
                idx.append(ib + off); w.append(ab); cols.append(cb)

        idx = np.concatenate(idx); w = np.concatenate(w); cols = np.concatenate(cols).astype(_f)
        n = tw * th
        A = np.bincount(idx, weights=w, minlength=n)
        sl = (slice(pad, pad + y1 - y0), slice(pad, pad + x1 - x0))
        A2 = A.reshape(th, tw)[sl].astype(_f)
        cov = 1.0 - np.exp(-ink * A2)
        tile = img[y0:y1, x0:x1]
        inv = 1.0 / np.maximum(A2, 1e-6)
        for c in range(3):
            C = np.bincount(idx, weights=w * cols[:, c], minlength=n).reshape(th, tw)[sl]
            tile[..., c] += (C * inv - tile[..., c]) * cov
