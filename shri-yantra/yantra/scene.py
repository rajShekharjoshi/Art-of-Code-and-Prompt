"""The film: draw the yantra from the bindu outward, then let it breathe.

  0.0 - 2.0   the bindu appears and pulses
  2.0 - 7.1   the nine triangles are drawn by a pen of light, smallest (innermost) first
  7.0 - 9.6   the 43 chambers fill with colour in a wave from the bindu
  9.4 - 13.9  the circle, the 8-petal lotus, a ring of beads, the 16-petal lotus and its circle
 13.6 - 15.2  the three circles (trivritta) sweep round
 14.6 - 17.0  the bhupura is drawn from its four gates outward
 17.0 - end   alive: waves of light from the bindu, marma points twinkle, the lotus rings turn
              slowly in opposite directions, the title appears
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import art
from . import geometry as G
from .palette import THEMES
from .render import Renderer

FONTS = Path(__file__).resolve().parents[1] / "fonts"
T_ALIVE = 17.0
WAVE_EVERY = 2.6


def _smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


class Scene:
    def __init__(self, cfg):
        self.cfg = cfg
        self.theme = THEMES[cfg.theme]
        self.dots, self.marma, self.b0 = art.build(self.theme)
        self.renderer = Renderer(cfg.width, cfg.height, self.theme, cfg.glow)
        self.layer = self.dots["layer"]
        self.r_b = np.hypot(*(self.dots["p"] - self.b0).T)                 # distance from the bindu
        self.t = 0.0
        self._title = self._make_title()

    def set_theme(self, name):
        self.cfg.theme = name
        self.theme = THEMES[name]
        self.dots, self.marma, self.b0 = art.build(self.theme)
        self.renderer.set_theme(self.theme)
        self._title = self._make_title()

    def step(self, dt):
        self.t += dt * self.cfg.time_scale

    # ------------------------------------------------------------------ camera: flat and square, only a slow zoom
    def project(self, P, t):
        """The yantra always faces the viewer square-on (no tilt, no perspective), centred exactly."""
        W, H = self.cfg.width, self.cfg.height
        scale = W * 0.455 / 55.5 * (0.94 + 0.06 * _smooth((t - 1.0) / 16.0) + 0.03 * _smooth((t - T_ALIVE) / 8.0))
        cy = H * 0.5 + H * 0.02
        return np.stack([W / 2 + P[:, 0] * scale, cy - P[:, 1] * scale], 1)

    def _make_title(self):
        """The title as an RGBA image: श्री यन्त्र in Devanagari, SHRI YANTRA below."""
        W = self.cfg.width
        img = Image.new("RGBA", (W, int(W * 0.28)), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        dev = ImageFont.truetype(str(FONTS / "NotoSansDevanagari-700.ttf"), int(W * 0.085))
        lat = ImageFont.truetype(str(FONTS / "DejaVuSans-Bold.ttf"), int(W * 0.026))
        col = tuple(int(c) for c in self.theme["lines"])
        for text, font, y, spacing in (("श्री यन्त्र", dev, W * 0.02, 0), ("S H R I   Y A N T R A", lat, W * 0.175, 0)):
            bb = d.textbbox((0, 0), text, font=font)
            d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y), text, font=font, fill=col + (255,))
        return np.asarray(img, np.float32)

    # ------------------------------------------------------------------ frame
    def render(self):
        t, D, L = self.t, self.dots, self.layer
        P = D["p"].copy()
        # the lotus rings turn slowly once everything is drawn (8 petals one way, 16 the other)
        turn = 0.035 * max(0.0, t - T_ALIVE) * _smooth((t - T_ALIVE) / 2.0)
        for layer, sgn in (("lotus8", 1), ("lotus16", -1)):
            m = L == art.LAYERS.index(layer)
            c, s = np.cos(sgn * turn), np.sin(sgn * turn)
            P[m] = np.stack([P[m, 0] * c - P[m, 1] * s, P[m, 0] * s + P[m, 1] * c], 1)

        age = t - D["t"]
        vis = _smooth(age / 0.35)
        rgb = D["c"].copy()
        size = D["s"].copy()
        alpha = vis * 0.95
        pen = (age > 0) & (age < 0.3) & (D["kind"] == 0)                       # the pen's hot tip
        rgb[pen] = rgb[pen] + (255 - rgb[pen]) * (1 - age[pen] / 0.3)[:, None]
        size[pen] = 1.6
        alpha = np.where(pen, 1.4, alpha)

        # waves of light from the bindu
        boost = np.zeros(len(P))
        if t > T_ALIVE - 1.5:
            k = np.floor((t - (T_ALIVE - 1.5)) / WAVE_EVERY)
            for j in (k, k - 1):
                t0 = (T_ALIVE - 1.5) + j * WAVE_EVERY
                if t0 < 0:
                    continue
                wr = (t - t0) * 26.0
                boost += 0.9 * np.exp(-((self.r_b - wr) / 2.4) ** 2) * np.exp(-(t - t0) * 0.35)
        rgb = rgb + (255 - rgb) * np.clip(boost * 0.45, 0, 0.8)[:, None]
        alpha = alpha * (1 + 0.6 * boost)

        # the bindu pulses
        bm = L == art.LAYERS.index("bindu")
        alpha[bm] *= 1.0 + 0.35 * np.sin(t * 2.4) ** 2

        xy = self.project(P, t)
        layers = [(xy, rgb, alpha, size)]

        # marma points: tiny four-pointed stars that twinkle once the yantra is alive
        if t > T_ALIVE - 0.5 and len(self.marma):
            n = len(self.marma)
            tw = np.clip(np.sin(t * 2.2 + np.arange(n) * 2.17), 0, 1) ** 4 * _smooth((t - T_ALIVE + 0.5) / 1.5)
            arms = []
            for dx, dy in ((0, 0), (0.28, 0), (-0.28, 0), (0, 0.28), (0, -0.28), (0.52, 0), (-0.52, 0), (0, 0.52), (0, -0.52)):
                arms.append(self.marma + np.array([dx, dy]))
            A = np.vstack(arms)
            w = np.repeat(np.array([1.6, 0.9, 0.9, 0.9, 0.9, 0.45, 0.45, 0.45, 0.45]), n) * np.tile(tw, 9)
            layers.append((self.project(A, t), np.broadcast_to(np.array(self.theme["marma"], float), (len(A), 3)), w, np.full(len(A), 1.0)))

        xy = np.vstack([l[0] for l in layers]); rgb = np.vstack([l[1] for l in layers])
        alpha = np.concatenate([l[2] for l in layers]); size = np.concatenate([l[3] for l in layers])
        keep = alpha > 0.01
        flash = 0.25 * np.exp(-((t - T_ALIVE + 1.5) % WAVE_EVERY) * 2.0) if t > T_ALIVE - 1.5 else 0.0
        img = self.renderer.render(xy[keep], rgb[keep], alpha[keep], size[keep], flash)

        if self.cfg.title and t > T_ALIVE - 0.5:                                  # the title fades in at the top
            a = _smooth((t - T_ALIVE + 0.5) / 1.8)
            tt = self._title
            y0 = int(self.cfg.height * 0.075)
            h = min(tt.shape[0], img.shape[0] - y0)
            region = img[y0:y0 + h].astype(np.float32)
            al = tt[:h, :, 3:4] / 255.0 * a
            img[y0:y0 + h] = np.clip(region * (1 - al) + tt[:h, :, :3] * al + 18 * al, 0, 255).astype(np.uint8)
        return img
