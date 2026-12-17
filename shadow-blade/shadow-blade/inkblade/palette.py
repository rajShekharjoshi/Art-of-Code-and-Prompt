"""Colours sampled from the mood of a misty ink-wash forest: paper white, charcoal greys, maple orange."""
import numpy as np

PAPER_TOP = (238, 238, 236)       # bright mist at the top
PAPER_LOW = (206, 207, 206)       # heavier grey near the edges and ground
FOG = (244, 244, 242)

INK = (24, 25, 28)                # deepest charcoal
CLOTH_DARK = (40, 42, 46)         # coat
CLOTH_MID = (78, 80, 84)          # sleeves, lit side
CLOTH_LIGHT = (128, 130, 134)     # highlights
STEEL = (150, 160, 166)           # blade
STEEL_EDGE = (226, 232, 236)
SKIN = (176, 158, 146)

SCARF = (170, 62, 34)             # rust red scarf (the one warm thing he wears)
MAPLE = [(222, 104, 38), (196, 70, 32), (236, 138, 56), (168, 52, 30), (214, 88, 42)]
EMBER = (240, 120, 44)

TREE_DARK = (58, 60, 62)
TREE_MID = (104, 106, 108)
TREE_FAR = (176, 178, 178)


def arr(c):
    return np.asarray(c, np.float32)
