"""Colour system for the Trishul.

A pixel's colour is looked up from (material, intensity).  Materials run along one axis:

  cloth -> wood -> hide -> ash -> deep -> shaft -> metal -> edge -> glow -> bolt -> core -> star

The weapon is metal (gold by default), the cloth and ribbons are red, the damaru and the
rudraksha beads are wood with hide drum heads, and the energy (glow, bolt, core) is Shiva's
blue-white lightning.  Warm materials sit at one end of the axis and the lightning at the other,
so metal and lightning never blend through red or brown.
"""
import numpy as np

MATS = 64
NAMES = ["cloth", "wood", "hide", "ash", "deep", "shaft", "metal", "edge", "glow", "bolt", "core", "star"]
KEYS = [0.00, 0.07, 0.14, 0.21, 0.28, 0.37, 0.47, 0.58, 0.71, 0.83, 0.92, 1.00]
M = dict(zip(NAMES, KEYS))          # material name -> position on the material axis

THEMES = {
    # gold trishul, red cloth, wooden damaru, blue lightning (like the classic picture)
    "swarna":  dict(cloth=(235, 40, 22), wood=(172, 88, 38), hide=(244, 206, 146), ash=(96, 84, 66),
                    deep=(96, 60, 16), shaft=(200, 134, 34), metal=(246, 180, 52), edge=(255, 224, 120),
                    glow=(80, 150, 255), bolt=(160, 210, 255), core=(228, 242, 255), star=(250, 250, 255)),
    # silver steel, red cloth, electric blue lightning
    "kailash": dict(cloth=(215, 40, 30), wood=(118, 64, 34), hide=(220, 196, 160), ash=(96, 108, 136),
                    deep=(30, 46, 86), shaft=(124, 138, 166), metal=(176, 192, 220), edge=(220, 232, 252),
                    glow=(70, 140, 255), bolt=(150, 205, 255), core=(220, 240, 255), star=(244, 250, 255)),
    # deep indigo / violet, Neelkanth
    "neel":    dict(cloth=(255, 120, 60), wood=(110, 60, 60), hide=(210, 180, 200), ash=(70, 60, 110),
                    deep=(40, 24, 90), shaft=(100, 92, 176), metal=(146, 134, 226), edge=(200, 190, 255),
                    glow=(130, 80, 255), bolt=(190, 160, 255), core=(236, 226, 255), star=(248, 244, 255)),
    # fire version, a sibling of the Sudarshan Chakra
    "agni":    dict(cloth=(200, 20, 10), wood=(110, 50, 20), hide=(240, 190, 120), ash=(90, 50, 24),
                    deep=(110, 36, 8), shaft=(196, 92, 24), metal=(244, 144, 40), edge=(255, 204, 104),
                    glow=(255, 100, 20), bolt=(255, 170, 60), core=(255, 236, 180), star=(255, 248, 230)),
}
THEME_ORDER = list(THEMES)


def build_lut(name):
    """Flat (MATS*256,) uint32 table, index = material*256 + intensity."""
    th = THEMES[name]
    keys = np.array([th[n] for n in NAMES], float)
    mpos = np.arange(MATS) / (MATS - 1)
    base = np.stack([np.interp(mpos, KEYS, keys[:, c]) for c in range(3)], 1)      # (MATS, 3)
    I = np.linspace(0, 1, 256)[None, :, None]
    col = base[:, None, :] * I ** 0.75 + 255 * 0.26 * I ** 5                      # hot spots go white
    col = np.minimum(col, 255)
    table = np.zeros((MATS, 256, 4), np.uint8)
    table[..., :3] = col
    return table.reshape(-1, 4).copy().view(np.uint32).reshape(-1)


def lut_rgb(name):
    return build_lut(name).view(np.uint8).reshape(MATS, 256, 4)[..., :3]
