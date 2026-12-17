"""The ASCII camera: project every letter-point into a grid of character cells, keep the
nearest one per cell, then draw the grid with a real monospace font."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import world
from .flowers import codes

_f = np.float32
FONTS = Path(__file__).resolve().parents[1] / "fonts"


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


class Atlas:
    """Every printable ASCII glyph rendered once as a coverage mask of one cell."""

    def __init__(self, cw, ch):
        font = ImageFont.truetype(str(FONTS / "DejaVuSansMono-Bold.ttf"), int(ch * 0.78))
        self.masks = np.zeros((128, ch, cw), _f)
        for c in range(32, 127):
            im = Image.new("L", (cw, ch), 0)
            d = ImageDraw.Draw(im)
            l, t, r, b = d.textbbox((0, 0), chr(c), font=font)
            d.text(((cw - (r - l)) / 2 - l, (ch - (b - t)) / 2 - t if c not in b",._'`-~" else (ch - b) * 0.7 + 1),
                   chr(c), font=font, fill=255)
            self.masks[c] = np.asarray(im, _f) / 255.0


class Scene:
    def __init__(self, cfg):
        self.cfg = c = cfg
        rng = np.random.default_rng(c.seed)
        self.g = world.build_garden(rng, c)
        a = self.g.arrays()
        self.pos, self.char, self.col = a["pos"], a["char"], a["col"]
        self.rad, self.h, self.bloom = a["rad"], a["h"], a["bloom"]
        self.centre, self.plant = a["centre"], a["plant"]
        bases = np.array([p[0] for p in a["plants"]])
        self.p_base = bases
        # plants grow from the middle of the garden outwards (seen from the crane shot)
        d = np.hypot(bases[:, 0], bases[:, 2] + 2.0)
        self.p_delay = 1.3 + 2.0 * d / d.max() + rng.uniform(0, 0.4, len(bases))
        self.p_phase = rng.uniform(0, 2 * np.pi, len(bases))
        self.cols = c.width // c.cell_w
        self.rows = c.height // c.cell_h
        self.f_px = (c.width / 2) / np.tan(np.radians(c.fov) / 2)
        self.atlas = Atlas(c.cell_w, c.cell_h)
        self.fireflies = rng.uniform([-3.5, 0.15, -7], [3.5, 1.4, 7], (150, 3))
        self.ff_ph = rng.uniform(0, 2 * np.pi, (150, 3))
        self.counts = self.g.counts
        big = ImageFont.truetype(str(FONTS / "DejaVuSansMono-Bold.ttf"), int(c.width * 0.052))
        self.big = big

    # ------------------------------------------------------------- points
    def points(self, t):
        c = self.cfg
        pp = smooth((t - self.p_delay) / 1.7)[self.plant]               # growth of each point's plant
        vis = self.h <= pp * 1.15 + 1e-6
        pos = self.pos.copy()
        b = self.bloom
        open_ = smooth((pp[b] - 0.55) / 0.45)[:, None]                  # blooms open at the end of growth
        pos[b] = self.centre[b] + (pos[b] - self.centre[b]) * (0.15 + 0.85 * open_)
        base_y = self.p_base[self.plant, 1]
        pos[:, 1] = base_y + (pos[:, 1] - base_y) * np.minimum(1.0, 0.3 + 0.7 * pp)
        ph = self.p_phase[self.plant]
        sway = self.h ** 2 * (0.035 * np.sin(1.3 * t + ph + pos[:, 2] * 0.6) + 0.012 * np.sin(3.1 * t + ph))
        pos[:, 0] += sway
        pos[:, 2] += sway * 0.4
        # fireflies
        ff = self.fireflies + 0.25 * np.sin(t * np.array([0.5, 0.8, 0.4]) + self.ff_ph)
        on = np.clip(np.sin(t * 2.0 + self.ff_ph[:, 0] * 3), 0, 1) * smooth((t - 4) / 2)
        allp = np.vstack([pos[vis], ff])
        ch = np.concatenate([self.char[vis], np.where(on > 0.6, codes("*")[0], codes("+")[0]).astype(np.uint8)])
        col = np.vstack([self.col[vis], np.outer(0.35 + 0.65 * on, [230, 255, 120])])
        rad = np.concatenate([self.rad[vis], np.full(len(ff), 0.012)])
        glow = np.concatenate([np.zeros(int(vis.sum())), on])
        return allp, ch, col, rad, glow

    # -------------------------------------------------------------- frame
    def grid(self, t):
        c = self.cfg
        cam = world.camera(t)
        chars, col, depth = world.background(c, self.cols, self.rows, self.f_px, cam, t)
        start = 1.0 if c.command else 0.0
        if t < start:                                                   # terminal intro: no garden yet
            return chars * 0 + 32, col * 0, depth
        k_world = smooth((t - start) / 0.8)
        chars_b, col_b = chars, col * k_world

        P, ch, pc, rad, glow = self.points(t)
        pos, yaw, pitch = cam
        p = P - pos
        cy_, sy_ = np.cos(yaw), np.sin(yaw)
        x1 = p[:, 0] * cy_ - p[:, 2] * sy_
        z1 = p[:, 0] * sy_ + p[:, 2] * cy_
        cp, sp = np.cos(pitch), np.sin(pitch)
        y2 = p[:, 1] * cp - z1 * sp
        z2 = p[:, 1] * sp + z1 * cp
        ok = z2 > 0.06
        x1, y2, z2, ch, pc, rad, glow = x1[ok], y2[ok], z2[ok], ch[ok], pc[ok], rad[ok], glow[ok]
        px = c.width / 2 + self.f_px * x1 / z2
        py = c.height / 2 - self.f_px * y2 / z2
        col_i = np.floor(px / c.cell_w).astype(int)
        row_i = np.floor(py / c.cell_h).astype(int)
        # near points cover several cells
        rp = rad * self.f_px / z2
        kx = np.clip(np.round(rp / c.cell_w - 0.35), 0, 3).astype(int)
        ky = np.clip(np.round(rp / c.cell_h - 0.35), 0, 2).astype(int)
        R, C, D, CH, COL, GL = [], [], [], [], [], []
        for ax in range(4):
            for ay in range(3):
                m = (kx == ax) & (ky == ay)
                if not m.any():
                    continue
                for ox in range(-ax, ax + 1):
                    for oy in range(-ay, ay + 1):
                        R.append(row_i[m] + oy); C.append(col_i[m] + ox); D.append(z2[m])
                        CH.append(ch[m]); COL.append(pc[m]); GL.append(glow[m])
        R, C, D = np.concatenate(R), np.concatenate(C), np.concatenate(D)
        CH, COL, GL = np.concatenate(CH), np.concatenate(COL), np.concatenate(GL)
        inside = (R >= 0) & (R < self.rows) & (C >= 0) & (C < self.cols)
        R, C, D, CH, COL, GL = R[inside], C[inside], D[inside], CH[inside], COL[inside], GL[inside]
        cell = R * self.cols + C
        order = np.lexsort((D, cell))                                   # by cell, nearest first
        cell_s = cell[order]
        first = np.ones(len(cell_s), bool)
        first[1:] = cell_s[1:] != cell_s[:-1]
        sel = order[first]
        cells = cell[sel]
        d = D[sel]
        front = d < depth.ravel()[cells]
        cells, sel, d = cells[front], sel[front], d[front]
        fog = np.exp(-d / 14.0)[:, None]
        shade = np.clip(1.25 - 0.05 * d, 0.6, 1.2)[:, None]
        out_c = chars_b.ravel().copy(); out_col = col_b.reshape(-1, 3).copy()
        out_c[cells] = CH[sel]
        out_col[cells] = COL[sel] * fog * shade + GL[sel][:, None] * 40
        return out_c.reshape(self.rows, self.cols), out_col.reshape(self.rows, self.cols, 3), depth

    def frame(self, t):
        c = self.cfg
        chars, col, _ = self.grid(t)
        m = self.atlas.masks[chars]                                     # (rows, cols, ch, cw)
        img = (m[..., None] * (col[:, :, None, None, :] / 255.0)).transpose(0, 2, 1, 3, 4)
        img = img.reshape(self.rows * c.cell_h, self.cols * c.cell_w, 3) * 255.0
        canvas = np.zeros((c.height, c.width, 3), _f)
        oy = (c.height - img.shape[0]) // 2
        ox = (c.width - img.shape[1]) // 2
        canvas[oy:oy + img.shape[0], ox:ox + img.shape[1]] = img
        # glow
        small = cv2.resize(canvas, (c.width // 4, c.height // 4), interpolation=cv2.INTER_AREA)
        g = cv2.GaussianBlur(small, (0, 0), 5) + 0.5 * cv2.GaussianBlur(small, (0, 0), 14)
        canvas += cv2.resize(g, (c.width, c.height)) * c.glow
        self._overlay(canvas, t)
        return np.clip(canvas, 0, 255).astype(np.uint8)

    # ----------------------------------------------------------- overlays
    def _overlay(self, canvas, t):
        c = self.cfg
        lines = []
        # terminal intro: the command is typed, then the garden starts planting
        if c.command and t < 3.6:
            a = 1.0 - smooth((t - 2.8) / 0.8)
            typed = c.command[: int(np.clip((t - 0.15) / 0.045, 0, len(c.command)))]
            cursor = "_" if (int(t * 3) % 2 == 0 or t < 0.9) else " "
            lines.append((typed + (cursor if len(typed) < len(c.command) or t < 1.0 else ""), (120, 255, 150), a, 0.10))
            if t > 0.95:
                n = sum(v for k, v in self.counts.items() if k != "grass")
                s = f"{c.status}  {min(n, int(n * smooth((t - 1.0) / 1.6))):,} grown"
                lines.append((s, (120, 255, 150), a * 0.8, 0.14))
        # closing quote, typed
        if c.quote.strip() and t > c.duration - 4.2:
            q = c.quote.split("|")
            total = sum(len(l) for l in q)
            k = int(np.clip((t - (c.duration - 4.2)) / 0.07, 0, total))
            for i, l in enumerate(q):
                shown = l[: max(0, min(len(l), k))]
                k -= len(l)
                lines.append((shown, (255, 250, 235), 1.0, 0.40 + i * 0.045))
        if not lines:
            return
        im = Image.new("RGBA", (c.width, c.height), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for text, color, a, y in lines:
            if not text:
                continue
            x = int(c.width * 0.07)
            if y > 0.3:                                                 # centre the quote
                w = d.textlength(text, font=self.big)
                x = int((c.width - w) / 2)
            yy = int(c.height * y)
            w = d.textlength(text, font=self.big)
            d.rectangle([x - 14, yy - 8, x + w + 14, yy + int(c.width * 0.06)], fill=(0, 0, 0, int(150 * a)))
            d.text((x, yy), text, font=self.big, fill=color + (int(255 * a),))
        o = np.asarray(im, _f)
        al = o[..., 3:] / 255.0
        canvas += (o[..., :3] - canvas) * al
