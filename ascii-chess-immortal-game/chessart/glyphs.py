"""Characters: the glyph atlas, the brightness ramp, and turning a grid of (char, colour) into pixels."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parents[1] / "fonts"
# dark -> bright, 69 steps (a classic density ramp)
RAMP = " .'`^\",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"
RAMP_CODES = np.array([ord(c) for c in RAMP], np.int32)

THEMES = {
    "color": None,                                    # full colour
    "phosphor": np.array([90, 255, 120], float),      # green terminal
    "amber": np.array([255, 176, 60], float),         # amber CRT
}


class Atlas:
    """Every printable ASCII glyph rendered once as a coverage mask of one cell."""

    def __init__(self, cw, ch):
        font = ImageFont.truetype(str(FONTS / "DejaVuSansMono-Bold.ttf"), max(6, int(ch * 0.86)))
        self.cw, self.ch = cw, ch
        self.masks = np.zeros((128, ch, cw), np.float32)
        for c in range(32, 127):
            im = Image.new("L", (cw, ch), 0)
            d = ImageDraw.Draw(im)
            l, t, r, b = d.textbbox((0, 0), chr(c), font=font)
            y = (ch - (b - t)) / 2 - t if c not in b",._'`-~" else (ch - b) * 0.7 + 1
            d.text(((cw - (r - l)) / 2 - l, y), chr(c), font=font, fill=255)
            self.masks[c] = np.asarray(im, np.float32) / 255.0


def ramp_codes(b):
    """Brightness 0..1 -> character codes from the ramp."""
    i = np.clip((np.clip(b, 0, 1) ** 0.8) * (len(RAMP) - 1) + 0.5, 0, len(RAMP) - 1).astype(np.int32)
    return RAMP_CODES[i]


class Grid:
    """A rows x cols board of characters with colours. Text can be written onto it."""

    def __init__(self, rows, cols):
        self.rows, self.cols = rows, cols
        self.code = np.full((rows, cols), 32, np.int32)
        self.rgb = np.zeros((rows, cols, 3), np.float32)

    def write(self, row, col, text, rgb, align="left"):
        if align == "center":
            col = (self.cols - len(text)) // 2
        elif align == "right":
            col = self.cols - len(text) - col
        if not 0 <= row < self.rows:
            return
        for i, ch in enumerate(text):
            c = col + i
            if 0 <= c < self.cols and ch != "\0":
                self.code[row, c] = ord(ch)
                self.rgb[row, c] = rgb

    def box(self, r0, c0, r1, c1, rgb):
        self.write(r0, c0, "+" + "-" * (c1 - c0 - 1) + "+", rgb)
        self.write(r1, c0, "+" + "-" * (c1 - c0 - 1) + "+", rgb)
        for r in range(r0 + 1, r1):
            self.write(r, c0, "|", rgb)
            self.write(r, c1, "|", rgb)
            self.code[r, c0 + 1:c1] = 32

    def to_image(self, atlas, theme="color", glow=0.5):
        rows, cols, ch, cw = self.rows, self.cols, atlas.ch, atlas.cw
        cov = atlas.masks[np.clip(self.code, 0, 127)]                       # (rows, cols, ch, cw)
        rgb = self.rgb
        tint = THEMES.get(theme)
        if tint is not None:
            lum = rgb @ np.array([0.3, 0.55, 0.15], np.float32)
            rgb = (lum[..., None] / 255.0) * tint[None, None, :]
        img = cov[..., None] * rgb[:, :, None, None, :]
        img = img.transpose(0, 2, 1, 3, 4).reshape(rows * ch, cols * cw, 3)
        if glow > 0:
            small = cv2.resize(img, (cols * cw // 4, rows * ch // 4), interpolation=cv2.INTER_AREA)
            small = cv2.GaussianBlur(small, (0, 0), 3.0)
            img = img + glow * cv2.resize(small, (cols * cw, rows * ch), interpolation=cv2.INTER_LINEAR)
        return np.clip(img, 0, 255).astype(np.uint8)
