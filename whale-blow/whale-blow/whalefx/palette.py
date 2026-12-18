"""Ocean colour system.

A dot's colour comes from (material, intensity).  Materials run along one axis:
deep -> water -> body -> light -> glow -> foam -> white.
Every key colour keeps B >= R (the sea stays blue, foam goes white, never warm).
"""
import numpy as np

MATS = 32
NAMES = ["deep", "water", "body", "light", "glow", "foam", "white"]
KEYS = [0.00, 0.20, 0.40, 0.58, 0.74, 0.88, 1.00]
M = dict(zip(NAMES, KEYS))

THEMES = {
    "ocean":  dict(deep=(4, 22, 60), water=(10, 70, 140), body=(30, 120, 200), light=(70, 175, 235),
                   glow=(120, 215, 255), foam=(200, 240, 255), white=(250, 253, 255)),
    "arctic": dict(deep=(20, 30, 60), water=(60, 90, 140), body=(110, 150, 200), light=(160, 195, 230),
                   glow=(200, 225, 250), foam=(228, 240, 255), white=(252, 253, 255)),
    "biolum": dict(deep=(0, 30, 50), water=(0, 90, 110), body=(0, 160, 170), light=(40, 220, 210),
                   glow=(110, 255, 235), foam=(200, 255, 245), white=(245, 255, 252)),
    "violet": dict(deep=(20, 10, 60), water=(60, 40, 140), body=(100, 80, 210), light=(140, 130, 240),
                   glow=(180, 180, 255), foam=(225, 225, 255), white=(250, 250, 255)),
}
THEME_ORDER = list(THEMES)

# background colours per theme: (sky top, sky at horizon, water at surface, abyss)
BACKDROPS = {
    "ocean":  ((2, 4, 14), (10, 22, 48), (6, 44, 78), (1, 4, 12)),
    "arctic": ((6, 8, 18), (26, 36, 62), (18, 46, 74), (3, 6, 14)),
    "biolum": ((1, 6, 12), (4, 26, 40), (0, 46, 56), (0, 4, 8)),
    "violet": ((6, 2, 18), (26, 14, 58), (20, 24, 80), (3, 2, 14)),
}


def build_lut(name):
    """Flat (MATS*256,) uint32 table, index = material*256 + intensity."""
    th = THEMES[name]
    keys = np.array([th[n] for n in NAMES], float)
    mpos = np.arange(MATS) / (MATS - 1)
    base = np.stack([np.interp(mpos, KEYS, keys[:, c]) for c in range(3)], 1)
    I = np.linspace(0, 1, 256)[None, :, None]
    col = base[:, None, :] * I ** 0.8 + 255 * 0.22 * I ** 5
    col = np.minimum(col, 255)
    table = np.zeros((MATS, 256, 4), np.uint8)
    table[..., :3] = col
    return table.reshape(-1, 4).copy().view(np.uint32).reshape(-1)


def lut_rgb(name):
    return build_lut(name).view(np.uint8).reshape(MATS, 256, 4)[..., :3]
