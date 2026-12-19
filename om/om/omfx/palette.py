"""Colour system for the Om medallion.

A pixel's colour is looked up from (material, intensity).  Materials run along one axis:

  cloth -> wood -> hide -> ash -> deep -> shaft -> metal -> edge -> glow -> bolt -> core -> star

The Om and the sun ring are metal (gold by default); the energy (glow, bolt, core) is the sun's
fire, from saffron flame to white heat.  cloth / wood / hide are kept for themes and accents.
"""
import numpy as np

MATS = 64
NAMES = ["cloth", "wood", "hide", "ash", "deep", "shaft", "metal", "edge", "glow", "bolt", "core", "star"]
KEYS = [0.00, 0.07, 0.14, 0.21, 0.28, 0.37, 0.47, 0.58, 0.71, 0.83, 0.92, 1.00]
M = dict(zip(NAMES, KEYS))          # material name -> position on the material axis

THEMES = {
    # gold Om, saffron fire (the sun Om)
    "surya":   dict(cloth=(225, 50, 24), wood=(150, 70, 26), hide=(244, 206, 146), ash=(96, 80, 60),
                    deep=(110, 60, 14), shaft=(205, 136, 34), metal=(248, 184, 54), edge=(255, 226, 124),
                    glow=(255, 112, 24), bolt=(255, 178, 64), core=(255, 242, 206), star=(255, 250, 236)),
    # silver Om, moonlit blue energy
    "chandra": dict(cloth=(215, 40, 30), wood=(118, 64, 34), hide=(220, 196, 160), ash=(96, 108, 136),
                    deep=(30, 46, 86), shaft=(124, 138, 166), metal=(180, 196, 224), edge=(222, 234, 252),
                    glow=(70, 140, 255), bolt=(150, 205, 255), core=(222, 240, 255), star=(244, 250, 255)),
    # deep indigo / violet
    "neel":    dict(cloth=(255, 120, 60), wood=(110, 60, 60), hide=(210, 180, 200), ash=(70, 60, 110),
                    deep=(40, 24, 90), shaft=(100, 92, 176), metal=(146, 134, 226), edge=(200, 190, 255),
                    glow=(150, 80, 255), bolt=(200, 160, 255), core=(238, 228, 255), star=(248, 244, 255)),
    # red-hot fire, a sibling of the Sudarshan Chakra
    "agni":    dict(cloth=(200, 20, 10), wood=(110, 50, 20), hide=(240, 190, 120), ash=(90, 50, 24),
                    deep=(120, 30, 6), shaft=(200, 80, 20), metal=(246, 130, 34), edge=(255, 196, 96),
                    glow=(255, 70, 10), bolt=(255, 150, 40), core=(255, 232, 170), star=(255, 248, 230)),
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
