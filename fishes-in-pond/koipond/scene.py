"""The pond: floor, caustics, shadows, koi, refraction, surface - composited per frame."""
from dataclasses import dataclass

import cv2
import numpy as np

from .fish import Koi
from .textures import pond_floor
from .water import Water

_f = np.float32


@dataclass
class Config:
    width: int = 1080
    height: int = 1920
    fps: int = 30
    period: float = 20.0          # everything repeats exactly after this many seconds (seamless loop)
    seed: int = 4
    fish: int = 5
    pads: bool = True


SCHOOL = [  # kind, length, loop through these points (pixels at 1080x1920), start offset (0..1 of a lap), depth
    ("kohaku", 390, [(300, 420), (780, 360), (900, 800), (720, 1250), (820, 1640), (420, 1760), (200, 1300), (320, 860)], 0.00, 0.12),
    ("showa", 360, [(540, 260), (880, 560), (540, 960), (200, 1360), (540, 1700), (880, 1360), (540, 960), (200, 560)], 0.35, 0.30),
    ("ogon", 330, [(660, 720), (340, 660), (230, 1020), (400, 1420), (760, 1460), (890, 1060)], 0.60, 0.45),
    ("tancho", 350, [(820, 320), (300, 300), (170, 820), (300, 1500), (780, 1700), (910, 1100)], 0.15, 0.22),
    ("asagi", 300, [(560 + 300 * np.cos(a), 1040 + 470 * np.sin(a) + 40 * np.sin(3 * a)) for a in np.linspace(0, -2 * np.pi, 9)[:-1]], 0.80, 0.70),
]


class Pond:
    def __init__(self, cfg):
        self.cfg = cfg
        rng = np.random.default_rng(cfg.seed)
        k = cfg.width / 1080
        self.floor = pond_floor(rng, cfg.width, cfg.height)
        self.water = Water(cfg, rng)
        self.water_col = np.array((38, 74, 66), _f)
        self.koi = []
        sy = cfg.height / 1920
        for kind, L, pts, off, d in SCHOOL[: cfg.fish]:
            self.koi.append(Koi(rng, kind, L * k, [(x * k, y * sy) for x, y in pts], off, d, cfg.period))
        self.koi.sort(key=lambda q: -q.depth)                            # deepest drawn first
        self.shadow_off = np.array([42, 58], _f) * k
        yy, xx = np.mgrid[0:cfg.height, 0:cfg.width].astype(_f)
        r = np.hypot((xx - cfg.width / 2) / cfg.width, (yy - cfg.height / 2) / cfg.height)
        self.vignette = (1 - 0.55 * np.clip(r - 0.25, 0, 1) ** 1.5)[..., None]

    def frame(self, t):
        cfg = self.cfg
        W, H = cfg.width, cfg.height
        c = self.water.caustics(t)
        img = self.floor * (0.62 + 0.75 * c[..., None])                  # sunlight net on the pebbles
        shadow = np.zeros((H, W), _f)
        drawn = []
        for q in self.koi:
            r = q.render((W, H), shadow, c, t, self.water_col, self.shadow_off)
            if r is not None:
                drawn.append(r)
        shadow = cv2.GaussianBlur(shadow, (0, 0), 9 * W / 1080)
        img *= (1 - 0.55 * shadow)[..., None]
        img = img * 0.82 + self.water_col * 0.18                         # the water itself
        for x0, y0, layer, alpha in drawn:
            h, w = alpha.shape
            img[y0:y0 + h, x0:x0 + w] = img[y0:y0 + h, x0:x0 + w] * (1 - alpha[..., None]) + layer * alpha[..., None]
        if cfg.pads:
            shade = np.zeros((H, W), _f)
            self.water.pad_shadows(shade, t, self.shadow_off * 1.6)
            self.water.petal_shadows(shade, t, self.shadow_off * 1.6)
            shade = cv2.GaussianBlur(shade, (0, 0), 14 * W / 1080)
            img *= (1 - shade)[..., None]
        img = self.water.refract(img, t)
        if cfg.pads:
            img = self.water.surface(img, t)
        img = img * self.vignette
        return np.clip(img, 0, 255).astype(np.uint8)
