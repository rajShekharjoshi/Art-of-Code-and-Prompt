"""Particle-assemble Reel engine.

Any image becomes a vertical Reel in four acts:

  1. ASSEMBLE  - particles swirl in from off-screen and lock into the picture, building
                 outward from a focus point (e.g. a glowing window).
  2. RESOLVE   - the particle mosaic melts into the crisp image, with a light sweep.
  3. JOURNEY   - the camera glides across the image; petals drift, light twinkles.
  4. DISSOLVE  - the picture breaks back into particles that blow away on the wind,
                 ending on the same dark frame it started from, so the Reel loops.

The picture is scaled to cover the frame; if it is wider than the frame the camera pans
across it from `start` to `end` (0 = left edge, 1 = right edge).
"""
from dataclasses import dataclass, field

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

_f = np.float32


@dataclass
class Config:
    width: int = 1080
    height: int = 1920
    fps: int = 30
    step: int = 3                       # one particle per step x step pixels
    start: float = 0.066                # camera position at the start of the pan (0..1)
    end: float = 1.0                    # camera position at the end of the pan
    zoom: float = 1.0                   # camera zoom reached at the end of the journey (1.1 = 10% closer)
    focus: tuple = (0.59, 0.28)         # where assembly begins (fraction of the frame)
    background: tuple = (16, 14, 38)    # dark frame before / after
    tint: tuple = (255, 170, 235)       # colour of particles in flight
    petals: tuple = (255, 150, 215)     # petal colour ('' to disable via count=0)
    petal_count: int = 90
    sun: tuple = (0.735, 0.165)         # light source in image fractions (twinkles + glow), or None
    quote: str = ""                     # optional text, '|' = new line
    font: str = ""
    seed: int = 3
    # timeline (seconds)
    t_assemble: float = 0.4
    t_resolve: float = 5.6
    t_pan: float = 6.6
    t_pan_end: float = 12.4
    t_dissolve: float = 12.6
    duration: float = 16.5
    timeline: dict = field(default_factory=dict)


def ease_out(x):
    x = np.clip(x, 0, 1)
    return 1 - (1 - x) ** 3


def ease_io(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


class Reel:
    def __init__(self, image_path, cfg):
        self.cfg = c = cfg
        W, H = c.width, c.height
        src = np.asarray(Image.open(image_path).convert("RGB"), _f)
        sh, sw = src.shape[:2]
        s = max(W / sw, H / sh)
        self.img = cv2.resize(src, (int(round(sw * s)), int(round(sh * s))), interpolation=cv2.INTER_AREA)
        self.ih, self.iw = self.img.shape[:2]
        self.span_x = max(0, self.iw - W)
        self.span_y = max(0, self.ih - H)
        self.scale = s
        self.rng = np.random.default_rng(c.seed)
        self.bg = np.empty((H, W, 3), _f); self.bg[:] = c.background
        yy = np.linspace(0, 1, H)[:, None, None]
        self.bg = self.bg * (0.75 + 0.5 * yy)                          # slightly lighter towards the bottom

        self.view_a = self.view(c.start)
        self.view_b = self.view(c.end, c.zoom)
        self._assembly()
        self._dissolve()
        self._petals()
        self._quote()

    # ----------------------------------------------------------------- views
    def offset(self, p):
        return p * self.span_x, p * self.span_y

    def _M(self, p, z=1.0):
        ox, oy = self.offset(p)
        cx, cy = self.cfg.width / 2, self.cfg.height / 2
        return np.float32([[z, 0, -z * ox + (1 - z) * cx], [0, z, -z * oy + (1 - z) * cy]])

    def view(self, p, z=1.0):
        M = self._M(p, z)
        return cv2.warpAffine(self.img, M, (self.cfg.width, self.cfg.height), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_REFLECT)

    def _grid(self, frame):
        c, st = self.cfg, self.cfg.step
        ys, xs = np.mgrid[st // 2:c.height:st, st // 2:c.width:st]
        xs = xs.ravel().astype(_f) + self.rng.uniform(-0.6, 0.6, xs.size).astype(_f)
        ys = ys.ravel().astype(_f) + self.rng.uniform(-0.6, 0.6, ys.size).astype(_f)
        col = frame[np.clip(ys.astype(int), 0, c.height - 1), np.clip(xs.astype(int), 0, c.width - 1)]
        return xs, ys, col

    # --------------------------------------------------------------- act 1
    def _assembly(self):
        c, r = self.cfg, self.rng
        W, H = c.width, c.height
        tx, ty, col = self._grid(self.view_a)
        n = len(tx)
        fx, fy = c.focus[0] * W, c.focus[1] * H
        dist = np.hypot(tx - fx, ty - fy) / np.hypot(W, H)
        lum = col.mean(1) / 255
        # bright, close-to-focus particles arrive first
        self.a_delay = (c.t_assemble + 2.9 * dist / dist.max() + r.uniform(0, 0.5, n) - 0.3 * lum).astype(_f)
        self.a_delay = np.maximum(self.a_delay, c.t_assemble)
        self.a_dur = r.uniform(1.1, 1.8, n).astype(_f)
        ang = r.uniform(0, 2 * np.pi, n)
        rad = np.hypot(W, H) * r.uniform(0.55, 0.85, n)
        sx, sy = W / 2 + np.cos(ang) * rad, H / 2 + np.sin(ang) * rad
        # curved path: control point pushed sideways -> a swirl
        mx, my = (sx + tx) / 2, (sy + ty) / 2
        dx, dy = tx - sx, ty - sy
        swirl = r.uniform(0.25, 0.55, n)
        self.a_p0 = np.stack([sx, sy], 1).astype(_f)
        self.a_p1 = np.stack([mx - dy * swirl, my + dx * swirl], 1).astype(_f)
        self.a_p2 = np.stack([tx, ty], 1).astype(_f)
        self.a_col = col.astype(_f)
        self.a_size = r.choice([1.0, 2.0], n, p=[0.45, 0.55]).astype(_f)

    def _bezier(self, e, p0, p1, p2):
        q = 1 - e
        return (q * q)[:, None] * p0 + (2 * q * e)[:, None] * p1 + (e * e)[:, None] * p2

    # --------------------------------------------------------------- act 4
    def _dissolve(self):
        c, r = self.cfg, self.rng
        W, H = c.width, c.height
        tx, ty, col = self._grid(self.view_b)
        n = len(tx)
        noise = cv2.GaussianBlur(r.random((H // 8, W // 8)).astype(_f), (0, 0), 3)
        noise = (noise - noise.min()) / (noise.max() - noise.min())
        span = c.duration - c.t_dissolve - 1.2
        rel = (tx / W) * 0.75 + (1 - ty / H) * 0.1 + cv2.resize(noise, (W, H))[ty.astype(int).clip(0, H - 1),
                                                                                   tx.astype(int).clip(0, W - 1)] * 0.35
        rel = (rel - rel.min()) / (rel.max() - rel.min())
        self.d_t0 = (c.t_dissolve + rel * span).astype(_f)
        self.d_pos = np.stack([tx, ty], 1).astype(_f)
        self.d_col = col.astype(_f)
        self.d_vel = np.stack([r.uniform(140, 460, n), -r.uniform(80, 360, n)], 1).astype(_f) * (W / 1080)
        self.d_curl = r.uniform(-1, 1, n).astype(_f)
        self.d_size = r.choice([1.0, 2.0], n, p=[0.45, 0.55]).astype(_f)
        # per-pixel release time (cell-wise), used to cut holes in the crisp picture
        st = c.step
        gw, gh = len(range(st // 2, W, st)), len(range(st // 2, H, st))
        cell = self.d_t0.reshape(gh, gw)
        self.d_map = cv2.resize(cell, (W, H), interpolation=cv2.INTER_NEAREST)

    # --------------------------------------------------------------- petals
    def _petals(self):
        c, r = self.cfg, self.rng
        n = c.petal_count
        W, H = c.width, c.height
        self.p_pos = np.stack([r.uniform(-0.2, 1.0, n) * W, r.uniform(-0.1, 1.0, n) * H], 1).astype(_f)
        self.p_vel = np.stack([r.uniform(40, 120, n), r.uniform(30, 90, n)], 1).astype(_f) * (W / 1080)
        self.p_ph = r.uniform(0, 2 * np.pi, n).astype(_f)
        self.p_size = r.uniform(7, 14, n).astype(_f) * (W / 1080)
        self.p_depth = r.uniform(0.5, 1.0, n).astype(_f)

    def _quote(self):
        c = self.cfg
        self.q_rgba = None
        if not c.quote.strip():
            return
        W, H = c.width, c.height
        size = int(W * 0.066)
        font = None
        for p in [c.font, "georgiai.ttf", "Georgia Italic.ttf", "DejaVuSerif-Italic.ttf"]:
            if not p:
                continue
            try:
                font = ImageFont.truetype(p, size); break
            except OSError:
                pass
        font = font or ImageFont.load_default()
        lines = [l.strip() for l in c.quote.split("|") if l.strip()]
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        lh = int(size * 1.25)
        top = int(H * 0.42) - len(lines) * lh // 2
        right = int(W * 0.92)
        for i, line in enumerate(lines):
            w = d.textlength(line, font=font)
            d.text((right - w + 2, top + i * lh + 2), line, font=font, fill=(10, 10, 30, 140))
            d.text((right - w, top + i * lh), line, font=font, fill=(255, 250, 252, 255))
        self.q_rgba = np.asarray(im, _f)

    # ------------------------------------------------------------- drawing
    def splat(self, canvas, x, y, col, alpha, size, gain=1.0):
        """Bilinear dots (2px plus-shape for size 2) composited over canvas."""
        H, W = canvas.shape[:2]
        keep = (x > 1) & (x < W - 3) & (y > 1) & (y < H - 3) & (alpha > 0.003)
        if not keep.any():
            return
        x, y, col, a, size = x[keep], y[keep], col[keep], alpha[keep], size[keep]
        x0, y0 = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
        fx, fy = (x - x0).astype(_f), (y - y0).astype(_f)
        base = y0 * W + x0
        idx = [base, base + 1, base + W, base + W + 1]
        w = [a * (1 - fx) * (1 - fy), a * fx * (1 - fy), a * (1 - fx) * fy, a * fx * fy]
        big = size > 1.5
        if big.any():
            b, ab = base[big], a[big] * 0.6
            for o in (-1, 2, -W, 2 * W):
                idx.append(b + o); w.append(ab)
        cols = [col] * 4 + [col[big]] * (len(idx) - 4)
        idx = np.concatenate(idx); w = np.concatenate(w); cols = np.concatenate(cols)
        idx = np.clip(idx, 0, W * H - 1)
        A = np.bincount(idx, weights=w, minlength=W * H).astype(_f)
        cov = np.clip(A * gain, 0, 1).reshape(H, W, 1)
        inv = 1.0 / np.maximum(A, 1e-6)
        mean = np.stack([np.bincount(idx, weights=w * cols[:, k], minlength=W * H) * inv for k in range(3)], 1)
        canvas += (mean.reshape(H, W, 3).astype(_f) - canvas) * cov

    @staticmethod
    def bloom(frame, strength=0.35, thresh=190):
        small = cv2.resize(frame, (frame.shape[1] // 4, frame.shape[0] // 4), interpolation=cv2.INTER_AREA)
        bright = np.maximum(small - thresh, 0)
        g = cv2.GaussianBlur(bright, (0, 0), 6) + cv2.GaussianBlur(bright, (0, 0), 18) * 0.6
        return frame + cv2.resize(g, (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_LINEAR) * strength

    # -------------------------------------------------------------- frames
    def frame(self, t):
        c = self.cfg
        if t < c.t_resolve + 1.0:
            out = self.bloom(self._act_assemble(t), 0.35 * (1 - ease_io((t - c.t_resolve) / 1.0)) + 0.06)
        elif t < c.t_dissolve:
            out = self.bloom(self._act_journey(t), 0.06)
        else:
            out = self.bloom(self._act_dissolve(t), 0.06 + 0.25 * ease_io((t - c.t_dissolve) / 1.0))
        return np.clip(out, 0, 255).astype(np.uint8)

    def _pan(self, t):
        c = self.cfg
        e = ease_io((t - c.t_pan) / (c.t_pan_end - c.t_pan))
        return c.start + (c.end - c.start) * e

    def _act_assemble(self, t):
        c = self.cfg
        canvas = self.bg.copy()
        e_lin = np.clip((t - self.a_delay) / self.a_dur, 0, 1)
        e = ease_out(e_lin).astype(_f)
        vis = (t > self.a_delay - 0.05)
        flying = (e_lin > 0) & (e_lin < 1)
        tint = np.asarray(c.tint, _f)
        heat = (1 - e)[:, None]
        col = self.a_col * (0.55 + 0.45 * e)[:, None] + tint * heat * 0.75
        # streaks: draw the flying particles a few times along their recent path
        for k, back in enumerate((0.0, 0.035, 0.07)):
            eb = ease_out(np.clip((t - back - self.a_delay) / self.a_dur, 0, 1)).astype(_f)
            pos = self._bezier(eb, self.a_p0, self.a_p1, self.a_p2)
            sel = vis if k == 0 else (flying & vis)
            al = np.where(sel, (0.9 if k == 0 else 0.45 / k) * np.where(flying, 0.85, 1.0), 0).astype(_f)
            self.splat(canvas, pos[:, 0], pos[:, 1], col, al, self.a_size, gain=1.6)
        # flying particles glow
        glow = np.zeros_like(canvas)
        if flying.any():
            pos = self._bezier(e, self.a_p0, self.a_p1, self.a_p2)
            gx, gy = pos[flying, 0], pos[flying, 1]
            ok = (gx > 0) & (gx < c.width - 1) & (gy > 0) & (gy < c.height - 1)
            hist = np.zeros((c.height // 4, c.width // 4), _f)
            np.add.at(hist, (np.minimum((gy[ok] / 4).astype(int), hist.shape[0] - 1),
                             np.minimum((gx[ok] / 4).astype(int), hist.shape[1] - 1)), 1.0)
            hist = cv2.GaussianBlur(hist, (0, 0), 2.5)
            glow = cv2.resize(hist, (c.width, c.height))[..., None] * tint * 0.10
        canvas += glow
        # resolve: mosaic -> crisp picture, with a light sweep
        f = ease_io((t - c.t_resolve) / 1.0)
        if f > 0:
            canvas += (self.view_a - canvas) * f
            sweep = self._sweep(t - c.t_resolve)
            canvas += sweep
        return canvas

    def _sweep(self, s):
        """A soft diagonal band of light that crosses the frame once."""
        c = self.cfg
        if not 0 <= s <= 1.2:
            return 0.0
        yy, xx = np.mgrid[0:c.height // 8, 0:c.width // 8].astype(_f)
        d = (xx * 8 / c.width + yy * 8 / c.height * 0.5) - (s / 1.2) * 1.8 + 0.2
        band = np.exp(-(d / 0.06) ** 2) * 55
        return cv2.resize(band, (c.width, c.height))[..., None]

    def _zoom(self, t):
        c = self.cfg
        return 1 + (c.zoom - 1) * ease_io((t - c.t_pan) / (c.t_pan_end - c.t_pan))

    def _act_journey(self, t):
        c = self.cfg
        p, z = self._pan(t), self._zoom(t)
        canvas = self.view(p, z)
        M = self._M(p, z)
        # light source: soft pulsing glow + twinkles on its reflection
        if c.sun is not None:
            sx = M[0, 0] * c.sun[0] * self.iw + M[0, 2]
            sy = M[1, 1] * c.sun[1] * self.ih + M[1, 2]
            if -300 < sx < c.width + 300:
                yy, xx = np.mgrid[0:c.height // 8, 0:c.width // 8].astype(_f)
                d = np.hypot(xx * 8 - sx, yy * 8 - sy) / c.width
                g = np.exp(-(d / 0.16) ** 2) * (10 + 6 * np.sin(2.2 * t))
                canvas += cv2.resize(g, (c.width, c.height))[..., None] * np.asarray([1.0, 0.92, 0.95], _f)
                r = np.random.default_rng(int(t * 30))
                k = 60
                tw_x = sx + r.normal(0, 8.5, k) * self.scale * z
                tw_y = sy + r.uniform(0.10, 0.48, k) * self.ih * z               # down the reflection on the water
                al = r.uniform(0.3, 1.0, k).astype(_f)
                self.splat(canvas, tw_x.astype(_f), tw_y.astype(_f), np.full((k, 3), 255, _f), al,
                           np.full(k, 2.0, _f), gain=1.2)
        self._draw_petals(canvas, t, fade=ease_io((t - c.t_pan + 0.3) / 1.0) * ease_io((c.duration - 1.0 - t) / 1.5))
        if self.q_rgba is not None:
            a = ease_io((t - (c.t_pan_end - 3.2)) / 1.0) * ease_io((c.t_dissolve + 0.6 - t) / 0.8)
            if a > 0:
                m = self.q_rgba[..., 3:] / 255 * a
                canvas += (self.q_rgba[..., :3] - canvas) * m
        return canvas

    def _draw_petals(self, canvas, t, fade):
        if fade <= 0 or not self.cfg.petal_count:
            return
        c = self.cfg
        W, H = c.width, c.height
        pos = self.p_pos + self.p_vel * t
        pos[:, 0] += np.sin(1.3 * t + self.p_ph) * 18 * (W / 1080)
        pos[:, 0] = (pos[:, 0] + 0.2 * W) % (1.3 * W) - 0.2 * W
        pos[:, 1] = (pos[:, 1] + 0.1 * H) % (1.2 * H) - 0.1 * H
        n = len(pos)
        m = 40                                                      # dots per petal (a filled ellipse)
        a = np.linspace(0, 2 * np.pi * 7, m, endpoint=False)
        rr = np.sqrt(np.linspace(0.05, 1, m))                       # spiral fill
        rot = 2.0 * t + self.p_ph * 3
        flip = 0.25 + 0.75 * np.abs(np.cos(1.7 * t + self.p_ph))
        ex = (np.cos(a) * rr)[None, :] * self.p_size[:, None]
        ey = (np.sin(a) * rr)[None, :] * self.p_size[:, None] * 0.5 * flip[:, None]
        cr, sr = np.cos(rot)[:, None], np.sin(rot)[:, None]
        X = pos[:, :1] + ex * cr - ey * sr
        Y = pos[:, 1:] + ex * sr + ey * cr
        col = np.asarray(c.petals, _f) * (0.75 + 0.25 * self.p_depth)[:, None]
        self.splat(canvas, X.ravel().astype(_f), Y.ravel().astype(_f), np.repeat(col, m, 0),
                   np.full(n * m, 0.8 * fade, _f), np.full(n * m, 2.0, _f), gain=1.6)

    def _act_dissolve(self, t):
        c = self.cfg
        crisp = self.view(c.end, c.zoom)
        if c.sun is not None or c.petal_count:
            crisp = self._act_journey(t)
        keep = (self.d_map > t)[..., None]
        k = ease_io((t - c.t_dissolve) / (c.duration - c.t_dissolve - 0.3))
        small = cv2.resize(crisp, (c.width // 8, c.height // 8), interpolation=cv2.INTER_AREA)
        ghost = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3), (c.width, c.height))
        behind = ghost * 0.85 * (1 - k) ** 1.5 + self.bg * (1 - (1 - k) ** 1.5)   # blurred ghost fading to dark
        canvas = np.where(keep, crisp, behind)
        age = t - self.d_t0
        moving = age > 0
        if moving.any():
            ag = age[moving][:, None]
            wind = self.d_vel[moving] * ag + np.stack([self.d_curl[moving] * 30 * np.sin(3 * ag[:, 0]),
                                                       -12 * ag[:, 0] ** 2], 1) * (c.width / 1080)
            pos = self.d_pos[moving] + wind
            life = np.clip(1 - ag[:, 0] / 1.5, 0, 1)
            heat = np.clip(1 - ag[:, 0] / 0.5, 0, 1)[:, None]
            col = np.minimum(self.d_col[moving] * 1.15 + 20, 255) * (1 - 0.4 * heat) + np.asarray(c.tint, _f) * 0.6 * heat
            self.splat(canvas, pos[:, 0], pos[:, 1], col, (0.7 * life ** 1.4).astype(_f), self.d_size[moving], gain=1.4)
        return canvas
