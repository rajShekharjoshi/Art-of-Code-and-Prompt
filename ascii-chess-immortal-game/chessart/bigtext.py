"""Big lettering made of characters: render text with a real font, then pick a character per cell
from how much of that cell the letters cover (so edges get lighter characters, like an engraving)."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


FONTS = Path(__file__).resolve().parents[1] / "fonts"


def banner(text, max_cols, rows, cw, ch, font="DejaVuSerif-Bold.ttf", fill_char=None):
    """-> (codes, coverage) arrays of shape (rows, cols) for the text, as large as fits."""
    H = rows * ch
    size = int(H * 1.15)
    while True:
        f = ImageFont.truetype(str(FONTS / font), size)
        bb = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), text, font=f)
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        if w <= max_cols * cw and h <= H or size < 8:
            break
        size = int(size * 0.94)
    cols = int(np.ceil(w / cw)) + 1
    img = Image.new("L", (cols * cw, H), 0)
    ImageDraw.Draw(img).text(((cols * cw - w) / 2 - bb[0], (H - h) / 2 - bb[1]), text, font=f, fill=255)
    a = np.asarray(img, np.float32) / 255.0
    cov = a.reshape(rows, ch, cols, cw).mean(axis=(1, 3))
    if fill_char is None:                                  # a clean three-level fill: solid, half, edge
        codes = np.where(cov > 0.55, ord("#"), np.where(cov > 0.3, ord("*"), np.where(cov > 0.12, ord("."), 32)))
    else:
        codes = np.where(cov > 0.35, ord(fill_char), 32)
    return codes, cov
