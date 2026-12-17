"""Fire-only colour system.

A pixel's colour is looked up from (material, intensity).  Materials run along
one axis: dust -> deep -> ring -> spoke -> petal -> blade -> flame -> glow -> core -> star.
Every key colour keeps R >= G >= B, so nothing can leave the saffron / gold / fire family.
"""
import numpy as np

MATS = 32
NAMES = ["dust", "deep", "ring", "spoke", "petal", "blade", "flame", "glow", "core", "star"]
KEYS = [0.00, 0.20, 0.40, 0.55, 0.66, 0.76, 0.85, 0.92, 0.97, 1.00]
M = dict(zip(NAMES, KEYS))          # material name -> position on the material axis

THEMES = {
    "saffron": dict(dust=(70, 34, 8), deep=(120, 40, 6), ring=(214, 92, 14), spoke=(240, 128, 24),
                    petal=(255, 160, 48), blade=(255, 184, 70), flame=(255, 96, 12), glow=(255, 150, 40),
                    core=(255, 232, 170), star=(255, 246, 225)),
    "gold":    dict(dust=(64, 48, 14), deep=(110, 74, 10), ring=(196, 140, 30), spoke=(226, 170, 44),
                    petal=(246, 198, 80), blade=(255, 214, 110), flame=(240, 150, 30), glow=(255, 196, 80),
                    core=(255, 240, 190), star=(255, 250, 232)),
    "ember":   dict(dust=(60, 14, 4), deep=(110, 20, 4), ring=(196, 48, 10), spoke=(226, 72, 14),
                    petal=(246, 104, 30), blade=(255, 130, 44), flame=(230, 40, 6), glow=(255, 96, 24),
                    core=(255, 206, 140), star=(255, 236, 210)),
    "solar":   dict(dust=(70, 50, 30), deep=(140, 90, 30), ring=(240, 150, 40), spoke=(255, 180, 70),
                    petal=(255, 205, 110), blade=(255, 222, 140), flame=(255, 120, 20), glow=(255, 180, 70),
                    core=(255, 246, 214), star=(255, 252, 244)),
}
THEME_ORDER = list(THEMES)


def build_lut(name):
    """Flat (MATS*256,) uint32 table, index = material*256 + intensity."""
    th = THEMES[name]
    keys = np.array([th[n] for n in NAMES], float)
    mpos = np.arange(MATS) / (MATS - 1)
    base = np.stack([np.interp(mpos, KEYS, keys[:, c]) for c in range(3)], 1)      # (MATS, 3)
    I = np.linspace(0, 1, 256)[None, :, None]
    col = base[:, None, :] * I ** 0.75 + 255 * 0.28 * I ** 5                      # hot spots go white-gold
    col = np.minimum(col, 255)
    table = np.zeros((MATS, 256, 4), np.uint8)
    table[..., :3] = col
    return table.reshape(-1, 4).copy().view(np.uint32).reshape(-1)


def lut_rgb(name):
    return build_lut(name).view(np.uint8).reshape(MATS, 256, 4)[..., :3]
