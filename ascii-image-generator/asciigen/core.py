"""Image -> coloured ASCII art PNG.

Every character cell takes the colour of the picture under it, and how much ink the character has
is chosen by how far that part of the picture is from the background. Background cells stay empty,
so the output keeps the exact background colour (or transparency) of the input.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parents[1] / "fonts"

CHARSETS = {
    "standard": " .:-=+*#%@",
    "detailed": " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$",
    "blocks": " ░▒▓█",
    "binary": " 01",
    "dots": " ·•●",
    "minimal": " .:*#",
    "letters": " ilcoaeszxkbdhgpqmwXEKNMWB",
}


@dataclass
class Options:
    cols: int = 150                 # characters across
    charset: str = "detailed"       # a CHARSETS name, or any string of characters
    text: str | None = None         # fill the shape with this text instead (word mode)
    color: str = "color"            # color | mono | gray
    fg: str | None = None           # character colour for mono (default: auto contrast)
    bg: str = "auto"                # auto | transparent | #rrggbb
    mode: str = "auto"              # auto | subject (plain background kept) | photo (ink from brightness)
    fill: float = 0.3               # subject mode: least ink in a cell that belongs to the subject
    under: float = 0.0              # show the picture dimmed under the characters (0 = off, 0.2 = subtle)
    edges: bool = False             # draw outlines with / \ | - _
    gamma: float = 0.8              # < 1 = more ink in faint areas
    contrast: float = 1.0           # scales how strongly the subject stands out from the background
    boost: float = 1.15             # colour saturation/brightness boost (characters only cover part of a cell)
    threshold: float = 0.06         # cells closer to the background than this stay empty
    bold: bool = True
    scale: float = 0.0              # output size / input size (0 = auto: at least 7 px per character)
    min_cell: int = 7
    _bg_rgb: tuple = field(default=(0, 0, 0), repr=False)
    _mode: str = field(default="", repr=False)
    _bg_lum: float = field(default=0.0, repr=False)


# ------------------------------------------------------------------ helpers
def parse_hex(s: str) -> tuple[int, int, int]:
    s = s.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        raise ValueError(f"not a colour: #{s}")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def detect_background(rgb: np.ndarray, with_share: bool = False):
    """Most common colour round the border (works even when the subject touches an edge).
    With with_share, also return the share of border pixels close to it (1.0 = a perfectly plain background)."""
    h, w = rgb.shape[:2]
    b = max(2, int(min(h, w) * 0.02))
    band = np.concatenate([rgb[:b].reshape(-1, 3), rgb[-b:].reshape(-1, 3),
                           rgb[:, :b].reshape(-1, 3), rgb[:, -b:].reshape(-1, 3)]).astype(np.int32)
    q = band // 16
    keys = q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2]
    top = np.bincount(keys).argmax()
    bg = np.median(band[keys == top], axis=0)
    if with_share:
        share = float((np.abs(band - bg).max(axis=1) < 24).mean())
        return tuple(int(v) for v in bg), share
    return tuple(int(v) for v in bg)


class Atlas:
    """Anti-aliased masks of each character at one cell size."""

    def __init__(self, chars: str, font_px: int, bold: bool = True):
        font = ImageFont.truetype(str(FONTS / ("DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf")), font_px)
        asc, desc = font.getmetrics()
        self.cw = max(1, round(font.getlength("M")))
        self.ch = asc + desc
        self.chars = list(dict.fromkeys(chars))          # unique, order kept
        masks = []
        for c in self.chars:
            im = Image.new("L", (self.cw, self.ch), 0)
            ImageDraw.Draw(im).text((0, 0), c, font=font, fill=255)
            masks.append(np.asarray(im, np.float32) / 255.0)
        self.masks = np.stack(masks)
        self.coverage = self.masks.mean(axis=(1, 2))
        self.index = {c: i for i, c in enumerate(self.chars)}


# ------------------------------------------------------------------ main
def convert(image: Image.Image, opt: Options) -> tuple[Image.Image, list[str]]:
    """Return (PNG-ready image, lines of text)."""
    img = image.convert("RGBA")
    arr = np.asarray(img).astype(np.float32)
    rgb, alpha = arr[..., :3], arr[..., 3] / 255.0
    H, W = alpha.shape

    transparent = opt.bg == "transparent" or (opt.bg == "auto" and _has_transparent_border(alpha))
    mode = opt.mode
    if transparent:
        bg, mode = (0, 0, 0), "subject"
    else:
        found, share = detect_background(rgb.astype(np.uint8), with_share=True)
        if mode == "auto":
            mode = "subject" if share > 0.55 else "photo"
        if opt.bg != "auto":
            bg = parse_hex(opt.bg)
        elif mode == "subject":
            bg = found
        else:                                             # photo: dark canvas, the brightness becomes ink
            bg = (0, 0, 0)
    opt._bg_rgb, opt._mode = bg, mode
    opt._bg_lum = (0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]) / 255.0

    # ---- cell size and output size
    cols = max(8, int(opt.cols))
    scale = opt.scale or max(1.0, opt.min_cell * cols / W)
    out_w, out_h = round(W * scale), round(H * scale)
    cw_target = max(2, out_w // cols)                     # whole pixels per character, exactly `cols` across
    font_px = _font_for_width(cw_target, opt.bold)
    ramp = opt.text if opt.text else CHARSETS.get(opt.charset, opt.charset)
    if " " not in ramp:
        ramp = " " + ramp
    atlas = Atlas(ramp + "/\\|-_", font_px, opt.bold)
    atlas.cw = cw_target
    atlas = _fit(atlas, cw_target)
    cw, ch = atlas.cw, atlas.ch
    cols = min(cols, out_w // cw)
    rows = max(1, out_h // ch)

    # ---- how "subject-like" each pixel is: distance from the background colour (or alpha)
    if transparent:
        weight = alpha
    elif mode == "photo":
        lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32) / 255.0
        bg_lum = (0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]) / 255.0
        lo, hi = np.percentile(lum, [1, 99.5])
        lum = np.clip((lum - lo) / max(hi - lo, 1e-3), 0, 1)              # auto levels
        weight = (1.0 - lum if bg_lum > 0.5 else lum) * alpha           # light canvas: dark = ink
        weight = np.clip(weight * opt.contrast, 0, 1)
    else:
        d = np.linalg.norm(rgb - np.array(bg, np.float32), axis=2) / 441.7
        weight = np.clip(d * opt.contrast, 0, 1) * alpha
    # cell averages (area resampling = exact mean over each cell's pixels)
    cell = lambda a: cv2.resize(a, (cols, rows), interpolation=cv2.INTER_AREA)
    w_cell = cell(weight)
    eps = 1e-4
    col_cell = cell(rgb * (weight[..., None] + eps)) / (cell(weight + eps)[..., None])

    # normalise strength so the strongest parts of the picture reach the densest characters
    top = np.percentile(w_cell, 99.5) if w_cell.max() > 0 else 1.0
    t = np.clip(w_cell / max(top, 1e-3), 0, 1) ** opt.gamma

    # ---- pick characters
    idx = np.zeros((rows, cols), np.int64)
    filled = t > opt.threshold
    if mode == "subject" and opt.fill > 0:                               # light-on-light parts still read as solid
        t = np.where(filled, opt.fill + (1 - opt.fill) * t, t)
    if opt.text:
        seq = [atlas.index[c] for c in opt.text if c in atlas.index] or [0]
        k = np.cumsum(filled.ravel()) - 1
        idx.ravel()[filled.ravel()] = np.array(seq)[k[filled.ravel()] % len(seq)]
    else:
        ramp_ids = np.array([atlas.index[c] for c in dict.fromkeys(ramp)])
        cov = atlas.coverage[ramp_ids]
        order = np.argsort(cov)
        ramp_ids, cov = ramp_ids[order], cov[order] / max(cov.max(), 1e-6)
        pos = np.searchsorted((cov[1:] + cov[:-1]) / 2, t)              # nearest coverage
        pos = np.maximum(pos, 1)                                          # filled cells never get a space
        idx = np.where(filled, ramp_ids[pos], atlas.index[" "])
    if opt.edges:
        _apply_edges(idx, t, filled, atlas)

    # ---- colours
    if opt.color == "mono":
        fg = parse_hex(opt.fg) if opt.fg else _contrast_colour(bg, transparent)
        colors = np.broadcast_to(np.array(fg, np.float32), (rows, cols, 3))
    elif opt.color == "gray":
        g = col_cell @ np.array([0.299, 0.587, 0.114], np.float32)
        colors = np.repeat(g[..., None], 3, axis=2)
    else:
        colors = col_cell
        if mode == "photo" and opt._bg_lum < 0.5:          # ink carries brightness, so give each character
            peak = colors.max(axis=2, keepdims=True)        # its colour at full strength (hue kept)
            vivid = colors * (255.0 / np.maximum(peak, 40.0))
            colors = 0.35 * colors + 0.65 * np.minimum(vivid, 255.0)
        colors = _boost(colors, opt.boost * (1.25 if mode == "photo" else 1.0))
    if opt.text and opt.color != "mono":                 # word mode: fainter parts are drawn fainter
        base = 0.0 if transparent else np.array(bg, np.float32)
        colors = base + (colors - base) * (0.35 + 0.65 * t[..., None])

    # ---- render
    masks = atlas.masks[idx]                                              # rows, cols, ch, cw
    mask_img = masks.transpose(0, 2, 1, 3).reshape(rows * ch, cols * cw)
    col_img = np.repeat(np.repeat(colors, ch, axis=0), cw, axis=1)
    ox, oy = (out_w - cols * cw) // 2, (out_h - rows * ch) // 2
    if transparent:
        canvas = np.zeros((out_h, out_w, 4), np.float32)
        canvas[oy:oy + rows * ch, ox:ox + cols * cw, :3] = col_img
        canvas[oy:oy + rows * ch, ox:ox + cols * cw, 3] = mask_img * 255
        out = Image.fromarray(np.clip(canvas + 0.5, 0, 255).astype(np.uint8), "RGBA")
    else:
        bgv = np.array(bg, np.float32)
        canvas = np.empty((out_h, out_w, 3), np.float32)
        canvas[:] = bgv
        if opt.under > 0:
            pic = cv2.resize(rgb, (out_w, out_h), interpolation=cv2.INTER_AREA)
            canvas = bgv + (pic - bgv) * opt.under
        region = canvas[oy:oy + rows * ch, ox:ox + cols * cw]
        canvas[oy:oy + rows * ch, ox:ox + cols * cw] = region + (col_img - region) * mask_img[..., None]
        out = Image.fromarray(np.clip(canvas + 0.5, 0, 255).astype(np.uint8), "RGB")

    lines = ["".join(atlas.chars[i] for i in row).rstrip() for row in idx]
    return out, lines


def _font_for_width(cw: int, bold: bool) -> int:
    font = str(FONTS / ("DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf"))
    best = 4
    for px in range(4, 200):
        if ImageFont.truetype(font, px).getlength("M") <= cw + 0.25:
            best = px
        else:
            break
    return best


def _fit(atlas: "Atlas", cw: int) -> "Atlas":
    """Pad or trim every mask to exactly cw pixels wide (glyphs stay left-aligned like a terminal)."""
    m = atlas.masks
    if m.shape[2] < cw:
        m = np.pad(m, ((0, 0), (0, 0), (0, cw - m.shape[2])))
    atlas.masks = np.ascontiguousarray(m[:, :, :cw])
    atlas.coverage = atlas.masks.mean(axis=(1, 2))
    return atlas


def _has_transparent_border(alpha: np.ndarray) -> bool:
    b = max(1, int(min(alpha.shape) * 0.02))
    border = np.concatenate([alpha[:b].ravel(), alpha[-b:].ravel(), alpha[:, :b].ravel(), alpha[:, -b:].ravel()])
    return border.mean() < 0.5


def _contrast_colour(bg, transparent):
    if transparent:
        return (235, 235, 235)
    lum = 0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]
    return (20, 20, 20) if lum > 128 else (235, 235, 235)


def _boost(c: np.ndarray, k: float) -> np.ndarray:
    if k == 1.0:
        return c
    hsv = cv2.cvtColor(np.clip(c, 0, 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * k, 0, 255)
    hsv[..., 2] = np.clip(hsv[..., 2] * (1 + (k - 1) * 0.6), 0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)


def _apply_edges(idx, t, filled, atlas):
    gx = cv2.Sobel(t.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(t.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
    mag = np.hypot(gx, gy)
    strong = (mag > max(0.6, np.percentile(mag, 90))) & filled
    ang = (np.degrees(np.arctan2(gy, gx)) + 90.0) % 180.0                 # edge direction
    pick = np.select([(ang < 22.5) | (ang >= 157.5), ang < 67.5, ang < 112.5],
                     [atlas.index["-"], atlas.index["\\"], atlas.index["|"]], atlas.index["/"])
    idx[strong] = pick[strong]
